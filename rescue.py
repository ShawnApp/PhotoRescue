from language import english
import os, json, zipfile, hashlib, base64, tempfile, shutil, threading, subprocess, webbrowser, secrets, sys, time, re, zlib
from pathlib import Path
from urllib import request,parse
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from datetime import datetime,timezone
from collections import Counter

def digest(f,out=None):
    h=hashlib.sha1()
    while True:
        b=f.read(1048576)
        if not b: break
        h.update(b)
        if out: out.write(b)
    return h.hexdigest()

class NoRedirect(request.HTTPRedirectHandler):
    def redirect_request(self,*args): raise ValueError('禁止重定向，请使用最终服务器地址')

def remote(url,key):
    url=url.rstrip('/')
    p=parse.urlsplit(url)
    if not p.hostname or p.username or p.query or p.fragment or not key: raise ValueError('检查服务器地址和只读密钥')
    if p.scheme!='https' and not(p.scheme=='http' and p.hostname in ('localhost','127.0.0.1','::1')):
        raise ValueError('远程连接请使用 HTTPS，或通过本机隧道连接')
    endpoint=url+('' if url.endswith('/api') else '/api')+'/search/metadata'
    client=request.build_opener(request.ProxyHandler({}),NoRedirect)
    body=dict(size=500,withStacked=True)
    seen=set()
    while True:
        req=request.Request(endpoint,json.dumps(body).encode(),{'Content-Type':'application/json','x-api-key':key})
        with client.open(req,timeout=45) as r: a=json.load(r)['assets']
        if a['count']!=len(a['items']): raise ValueError('分页不完整')
        for x in a['items']:
            if x.get('isTrashed') or x.get('isOffline'): continue
            h=base64.b64decode(x['checksum'],validate=True)
            if len(h)!=20: raise ValueError('校验值异常')
            yield h.hex(),x['originalFileName'],x.get('fileCreatedAt','')
        cur=a['nextCursor']
        if not cur and not a['nextPage']: break
        mark=cur or str(a['nextPage'])
        if mark in seen: raise ValueError('分页异常')
        seen.add(mark)
        if cur: body['cursor']=cur
        else:
            body.pop('cursor',None)
            body['page']=int(mark)

def local(folder):
    def fail(err): raise err
    for directory,_,files in os.walk(folder,onerror=fail):
      for name in files:
        f=Path(directory)/name
        if f.is_file() and not f.is_symlink() and f.suffix.lower() not in ('.json','.csv'):
            with f.open('rb') as src: yield digest(src),f.name,''

def demo():
    import struct,zlib
    def png(i):
        def chunk(k,b): return struct.pack('>I',len(b))+k+b+struct.pack('>I',zlib.crc32(k+b))
        return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>2I5B',64,64,8,2,0,0,0))+chunk(b'IDAT',zlib.compress((b'\0'+bytes([20*i,140,180])*64)*64))+chunk(b'IEND',b'')
    folder=Path(tempfile.mkdtemp(prefix='PhotoRescue-'))
    target=folder/'图库'
    target.mkdir()
    for n,items in enumerate([[(1,'海岸'),(2,'日落'),(3,'车站'),(4,'山谷')],[(1,'海岸'),(5,'山谷'),(6,'旅途')]],1):
        with zipfile.ZipFile(folder/f'takeout-{n:03}.zip','w') as z:
            for i,name in items:
                z.writestr('相册/'+name+'.png',png(i))
                if i in (1,2,4,6): (target/(name+'.png')).write_bytes(png(i))
            if n==2: z.writestr('相册/现场.heic',b'demo')
    return folder,target

def scan(d,progress=lambda s:None):
    mode=d['mode']
    if mode=='demo':
        if not d.get('src'): src,target=demo()
        else: src,target=Path(d['src']),Path(d['target'])
    else:
        if not d['src']: raise ValueError('请选择 ZIP 所在目录')
        src=Path(d['src']).expanduser()
        target=Path(d['target']).expanduser() if d['target'] else None
        if mode=='local' and (not target or not target.is_dir()): raise ValueError('请选择目标图库目录')
    progress('读取目标图库…')
    idx={}; names=set()
    for h,n,t in (remote(d['url'],d['key']) if mode=='api' else local(target)):
        idx[h]=t
        names.add(n.casefold())
    if not idx: raise ValueError('目标索引为空，请检查路径或权限')
    files=sorted(p for p in src.iterdir() if p.suffix.lower()=='.zip' and p.is_file())
    if any(p.is_symlink() for p in files): raise ValueError('Remove ZIP symlinks')
    if not files: raise ValueError('目录内未发现 ZIP 文件')
    series={}
    for file in files:
        m=re.match(r'^(takeout.*)-(\d{3,5})\.zip$',file.name,re.I)
        if m: series.setdefault(m[1],set()).add(int(m[2]))
    for nums in series.values():
        if min(nums)!=1 or len(nums)!=max(nums): raise ValueError('检测到 ZIP 分卷编号缺口，请补齐再核对')
    log={}
    if d.get('log'):
        with open(Path(d['log']).expanduser(),errors='replace') as f:
            for line in f:
                m=re.search(r'file=(?:"([^"]+)"|(\S+))',line)
                if m:
                    name=(m[1] or m[2]).split(':')[-1].split('/')[-1]
                    for word,label in [('useless','忽略格式'),('duplicate','疑似重复'),('error','发生错误'),('skip','已跳过')]:
                        if word in line.lower(): log[name]=label; break
    rows=[]; seen=set()
    for file in files:
        with zipfile.ZipFile(file) as z:
            # Reject duplicate paths: ZipInfo lookup and sidecar association would
            # otherwise be ambiguous. Validate each readable member while scanning
            # it, avoiding a second full decompression pass over multi-GB archives.
            members=z.infolist()
            member_names=[m.filename for m in members if not m.is_dir()]
            duplicates=[name for name,count in Counter(member_names).items() if count>1]
            if duplicates:
                raise ValueError(f'ZIP 存在重复条目路径，无法无歧义核验：{file.name} · {duplicates[0]}')
            for i,m in enumerate(members):
                if m.is_dir(): continue
                is_json=m.filename.lower().endswith('.json')
                if i%10==0: progress(f'{file.name} · 已检查 {len(rows)} 项')
                p=Path(m.filename); name=p.name
                status='未核验'; note=f'格式暂不支持（{p.suffix.lower() or "无扩展名"}）'; h=''
                unix_mode=(m.external_attr >> 16) & 0o170000
                if is_json:
                    if not (m.flag_bits & 0x1) and unix_mode != 0o120000:
                        try:
                            with z.open(m) as stream:
                                while stream.read(1048576): pass
                        except (zipfile.BadZipFile, RuntimeError, EOFError, OSError, zlib.error) as exc:
                            raise ValueError(f'ZIP 完整性校验失败：{file.name} · {m.filename} · {str(exc)[:120]}')
                    continue
                if m.flag_bits & 0x1:
                    note='ZIP 加密条目，无法核验'
                elif unix_mode == 0o120000:
                    note='ZIP 符号链接条目，未跟随或核验'
                elif m.file_size == 0:
                    note='空文件（0 bytes），未进行内容匹配'
                elif p.suffix.lower() in ('.jpg','.jpeg','.jfif','.png','.mp4'):
                    try:
                        with z.open(m) as stream: h=digest(stream)
                    except (zipfile.BadZipFile, RuntimeError, EOFError, OSError, zlib.error) as exc:
                        raise ValueError(f'ZIP 完整性校验失败：{file.name} · {m.filename} · {str(exc)[:120]}')
                    if h in seen:
                        status,note='重复','源包中已有相同内容'
                    elif h in idx:
                        status,note='已匹配','内容校验值相同'
                        for suffix in ('.json','.supplemental-metadata.json'):
                            side=m.filename+suffix
                            if side in z.NameToInfo and idx[h]:
                                try:
                                    if z.getinfo(side).file_size>1048576: raise ValueError()
                                    ts=int(json.loads(z.read(side))['photoTakenTime']['timestamp'])
                                    if abs(datetime.fromisoformat(idx[h].replace('Z','+00:00')).timestamp()-ts)>86400:
                                        status,note='需复核','日期相差超过一天，勿重复上传'
                                except Exception: note+=' · 日期未核验'
                                break
                    else:
                        status='未匹配'
                        note='同名但内容不同' if name.casefold() in names else '当前索引未找到相同内容'
                        if name in log: note+=' · 同名日志提示'+log[name]
                    seen.add(h)
                else:
                    try:
                        with z.open(m) as stream:
                            while stream.read(1048576): pass
                    except (zipfile.BadZipFile, RuntimeError, EOFError, OSError, zlib.error) as exc:
                        raise ValueError(f'ZIP 完整性校验失败：{file.name} · {m.filename} · {str(exc)[:120]}')
                rows.append(dict(file=str(file),path=m.filename,i=i,h=h,status=status,note=note))
    if not rows: raise ValueError('没有媒体条目')
    return dict(session=secrets.token_hex(12),rows=rows,src=str(src),target=str(target or ''),mode=mode)

def export(result,ids,root):
    rows=result['rows']
    selected=[rows[i] for i in sorted(set(ids))]
    if not selected or any(r['status']!='未匹配' for r in selected): raise ValueError('请先勾选未匹配项')
    if result['mode']!='api':
        t=Path(result['target']).resolve()
        if t==root.resolve() or t in root.resolve().parents: raise ValueError('请将补传目录放在目标库之外')
    import contextlib
    with tempfile.TemporaryDirectory(prefix='.preparing-',dir=root) as tmp:
        path=Path(tmp)/('补传-'+secrets.token_hex(6))
        path.mkdir(mode=0o700)
        with contextlib.ExitStack() as stack:
            archives={}
            for n,r in enumerate(selected,1):
                if r['file'] not in archives:
                    archives[r['file']]=stack.enter_context(zipfile.ZipFile(r['file']))
                z=archives[r['file']]
                item=z.infolist()[r['i']]
                if item.filename!=r['path']: raise ValueError('源 ZIP 已变化')
                dest=path/(str(n).zfill(5)+'_'+Path(item.filename).name)
                with z.open(item) as f,dest.open('xb') as out:
                    if digest(f,out)!=r['h']: raise ValueError('原件已变化，请重新扫描')
                r['copy']=dest.name
        (path/'来源清单.json').write_text(json.dumps(selected,ensure_ascii=False,indent=2))
        path=path.rename(root/path.name)
    return str(path)

token=secrets.token_hex(24)
state={'msg':'','busy':False}
result={}
lock=threading.Lock()
demo_target=None
last_export=None
def run(d):
    global result,demo_target,last_export
    try:
        if d['action']=='scan':
            result={}
            last_export=None
            if d['mode']=='demo' and not d.get('src'):
                src,demo_target=demo()
                d.update(src=str(src),target=str(demo_target))
            result=scan(d,lambda msg:state.update(msg=msg))
            state.update(msg='扫描完成',data=result)
        elif d['action']=='simulate':
            if not last_export or not demo_target or result['mode']!='demo' or result['target']!=str(demo_target): raise ValueError('请先运行示例并复制')
            for f in Path(last_export).glob('*.png'):
                with f.open('rb') as inp,(demo_target/(secrets.token_hex(8)+'.png')).open('xb') as out: shutil.copyfileobj(inp,out)
            state.update(msg='模拟完成')
        elif d['action']=='pick':
            choice='file' if d['field']=='log' else 'folder'
            p=subprocess.check_output(['osascript','-e','POSIX path of (choose '+choice+')'],stderr=subprocess.DEVNULL)
            state.update(pick=p.decode().strip(),msg='')
        else:
            if d.get('session')!=result['session']: raise ValueError('结果过期，请重新核对')
            path=export(result,d['ids'],Path(d['out']).expanduser())
            last_export=path
            state.update(msg='已复制到 '+path,path=path)
    except subprocess.CalledProcessError: state.update(msg='已取消选择')
    except Exception as e:
        state.update(msg='操作中止 · '+('请检查接口权限和版本' if isinstance(e,(KeyError,UnicodeError)) else str(e)[:200]),error=True)
    finally: state.update(busy=False)

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*args): pass
    def send(self,b,mime):
        self.send_response(200)
        self.send_header('Content-Type',mime+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Frame-Options','DENY')
        self.send_header('Content-Security-Policy',"default-src 'self' 'unsafe-inline'; frame-ancestors 'none'")
        self.end_headers()
        self.wfile.write(b)
    def do_GET(self):
        if self.path not in ('/','/en') or self.headers.get('Host')!=host: return self.send_error(403)
        self.send(Path(__file__).with_name('english.html' if self.path=='/en' else 'index.html').read_bytes().replace(b'__TOKEN__',token.encode()),'text/html')
    def do_POST(self):
        if self.headers.get('Host')!=host or self.headers.get('X-Token')!=token or self.headers.get('Origin')!='http://'+host: return self.send_error(403)
        d=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
        with lock:
            if d['action']=='quit' and not state['busy']:
                self.send(b'{}','application/json')
                threading.Thread(target=self.server.shutdown).start()
                return
            if d['action']!='poll':
                if state['busy']: return self.send_error(409)
                state.clear()
                state.update(busy=True,msg='处理中…')
                threading.Thread(target=run,args=(d,),daemon=True).start()
                return self.send(b'{"busy":true}','application/json')
            self.send(json.dumps(english(state) if d.get("en") else state,ensure_ascii=False).encode(),'application/json')

if __name__=='__main__':
    server=ThreadingHTTPServer(('127.0.0.1',0),Handler)
    host='127.0.0.1:'+str(server.server_port)
    print('PhotoRescue  ·  http://'+host+'   按 Control+C 退出',flush=True)
    if '--headless' not in sys.argv: webbrowser.open('http://'+host)
    try: server.serve_forever()
    except KeyboardInterrupt: server.server_close()
