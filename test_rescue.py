import unittest as u
from rescue import *
import rescue as app
from unittest.mock import patch

class Test(u.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.root=Path(self.tmp.name)
        self.lib=self.root/'lib'
        self.lib.mkdir()
        (self.lib/'a.jpg').write_bytes(b'original')
        self.z=self.root/'01.zip'
        with zipfile.ZipFile(self.z,'w') as z:
            z.writestr('a.jpg',b'other')
            z.writestr('same.png',b'original')
            z.writestr('nested/b.jfif',b'jfif')
            z.writestr('../../escape.jpg',b'escape')
            z.writestr('same.png.json',json.dumps({'photoTakenTime':{'timestamp':'123'}}))
        self.d=dict(mode='local',src=str(self.root),target=str(self.lib))
    def test_copy(self):
        a=scan(self.d)
        self.assertEqual(a['rows'][0]['note'],'同名但内容不同')
        self.assertEqual(a['rows'][1]['status'],'已匹配')
        with self.assertRaises(ValueError): export(a,[1],self.root)
        with self.assertRaises(ValueError): export(a,[0],self.lib)
        p=Path(export(a,[0,2,3],self.root))
        self.assertEqual((p/'00003_escape.jpg').read_bytes(),b'escape')
        for f in p.iterdir(): shutil.copy(f,self.lib)
        self.assertTrue(all(r['status']=='已匹配' for r in scan(self.d)['rows']))
    def test_broken(self):
        self.z.write_bytes(b'broken')
        with self.assertRaises(zipfile.BadZipFile): scan(self.d)
    def test_changed(self):
        a=scan(self.d)
        with zipfile.ZipFile(self.z,'w') as z:z.writestr('a.jpg',b'different')
        with self.assertRaises(ValueError):export(a,[0],self.root)
    def test_log(self):
        p=self.root/'run.log'
        p.write_text('WRN file=dir:b.jfif reason=useless file')
        self.assertIn('忽略格式',scan(dict(self.d,log=str(p)))['rows'][2]['note'])
    def test_demo(self):
        app.run(dict(action='scan',mode='demo'))
        a=app.result
        self.addCleanup(shutil.rmtree,a['src'])
        self.assertEqual(Counter(x['status'] for x in a['rows']),{'未匹配':2,'已匹配':4,'重复':1,'未核验':1})
        app.run(dict(action='copy',session=a['session'],ids=[2,5],out=a['src']))
        app.run(dict(action='simulate'))
        self.assertEqual(sum(x['status']=='已匹配' for x in scan(a)['rows']),6)
    def test_api(self):
        class Mock(BaseHTTPRequestHandler):
            def log_message(self,*a):pass
            def do_POST(self):
                if self.headers['x-api-key']!='valid':return self.send_error(403)
                self.send_response(200);self.end_headers()
                page=json.loads(self.rfile.read(int(self.headers['Content-Length']))).get('cursor')
                data=b'original' if page else b'jfif'
                x=dict(checksum=base64.b64encode(hashlib.sha1(data).digest()).decode(),originalFileName='old.jpg',fileCreatedAt='2026-01-01T00:00:00Z')
                self.wfile.write(json.dumps(dict(assets=dict(count=1,items=[x],nextCursor=None if page else 'abc',nextPage=None))).encode())
        s=ThreadingHTTPServer(('127.0.0.1',0),Mock)
        threading.Thread(target=s.serve_forever,daemon=True).start()
        self.addCleanup(s.server_close); self.addCleanup(s.shutdown)
        d=dict(self.d,mode='api',url='http://127.0.0.1:'+str(s.server_port),key='valid')
        a=scan(d)
        self.assertEqual([x['status'] for x in a['rows']],['未匹配','需复核','已匹配','未匹配'])
        with self.assertRaises(request.HTTPError): scan(dict(d,key='bad'))
        with self.assertRaises(ValueError): scan(dict(d,url='http://example.com'))
    def test_http(self):
        s=ThreadingHTTPServer(('127.0.0.1',0),Handler)
        app.host='127.0.0.1:'+str(s.server_port)
        threading.Thread(target=s.serve_forever,daemon=True).start()
        self.addCleanup(s.server_close); self.addCleanup(s.shutdown)
        url='http://'+app.host
        self.assertIn(app.token.encode(),request.urlopen(url).read())
        with self.assertRaises(request.HTTPError):request.urlopen(url,b'{}')
        def post(d):
            return json.load(request.urlopen(request.Request(url,json.dumps(d).encode(),{'Origin':url,'X-Token':app.token})))
        post(dict(self.d,action='scan'))
        for i in range(100):
            a=post(dict(action='poll'))
            if not a['busy']:break
            time.sleep(.01)
        self.assertEqual(len(a['data']['rows']),4)

    def test_unsupported_member_crc_is_still_checked(self):
        damaged=self.root/'unsupported-corrupt.zip'
        with zipfile.ZipFile(damaged,'w',compression=zipfile.ZIP_STORED) as z:
            z.writestr('animation.gif',b'GIF89a-payload')
        raw=bytearray(damaged.read_bytes())
        name_len=int.from_bytes(raw[26:28],'little')
        extra_len=int.from_bytes(raw[28:30],'little')
        raw[30+name_len+extra_len] ^= 0x01
        damaged.write_bytes(raw)
        with self.assertRaisesRegex(ValueError,'ZIP 完整性校验失败'):
            scan(self.d)

    def test_empty_and_unsupported_are_explicit(self):
        with zipfile.ZipFile(self.z,'a') as z:
            z.writestr('empty.jpg',b'')
            z.writestr('animation.gif',b'GIF89a')
        a=scan(self.d)
        empty=next(r for r in a['rows'] if r['path']=='empty.jpg')
        unsupported=next(r for r in a['rows'] if r['path']=='animation.gif')
        self.assertEqual(empty['status'],'未核验')
        self.assertIn('0 bytes',empty['note'])
        self.assertEqual(unsupported['status'],'未核验')
        self.assertIn('.gif',unsupported['note'])

    def test_duplicate_zip_member_paths_abort_scan(self):
        duplicate=self.root/'duplicate.zip'
        with zipfile.ZipFile(duplicate,'w') as z:
            z.writestr('same.jpg',b'first')
            z.writestr('same.jpg',b'second')
        with self.assertRaisesRegex(ValueError,'重复条目路径'):
            scan(self.d)

    def test_real_member_crc_corruption_aborts_scan(self):
        damaged=self.root/'damaged.zip'
        with zipfile.ZipFile(damaged,'w',compression=zipfile.ZIP_STORED) as z:
            z.writestr('image.jpg',b'original-image-bytes')
        raw=bytearray(damaged.read_bytes())
        name_len=int.from_bytes(raw[26:28],'little')
        extra_len=int.from_bytes(raw[28:30],'little')
        data_offset=30+name_len+extra_len
        raw[data_offset] ^= 0x01
        damaged.write_bytes(raw)
        with self.assertRaisesRegex(ValueError,'ZIP 完整性校验失败'):
            scan(self.d)

    def test_encrypted_entry_is_unchecked_without_blocking_readable_entries(self):
        locked=self.root/'locked.zip'
        with zipfile.ZipFile(locked,'w') as z:
            z.writestr('locked.jpg',b'private')
            z.writestr('readable.png',b'public')
        raw=bytearray(locked.read_bytes())
        local=raw.find(b'PK\x03\x04')
        central=raw.find(b'PK\x01\x02')
        flags=int.from_bytes(raw[local+6:local+8],'little') | 1
        raw[local+6:local+8]=flags.to_bytes(2,'little')
        flags=int.from_bytes(raw[central+8:central+10],'little') | 1
        raw[central+8:central+10]=flags.to_bytes(2,'little')
        locked.write_bytes(raw)
        a=scan(self.d)
        rows={r['path']:r for r in a['rows']}
        self.assertEqual(rows['locked.jpg']['status'],'未核验')
        self.assertIn('加密',rows['locked.jpg']['note'])

    def test_zip_symlink_is_not_treated_as_photo(self):
        link=self.root/'symlink.zip'
        info=zipfile.ZipInfo('linked.jpg')
        info.create_system=3
        info.external_attr=(0o120777 << 16)
        with zipfile.ZipFile(link,'w') as z:
            z.writestr(info,b'target.jpg')
        a=scan(self.d)
        row=next(r for r in a['rows'] if r['path']=='linked.jpg')
        self.assertEqual(row['status'],'未核验')
        self.assertIn('符号链接',row['note'])

    def test_middle_split_volume_gap_aborts_scan(self):
        first=self.root/'takeout-001.zip'
        third=self.root/'takeout-003.zip'
        self.z.rename(first)
        with zipfile.ZipFile(third,'w') as z:
            z.writestr('photo.jpg',b'photo')
        with self.assertRaisesRegex(ValueError,'分卷编号缺口'):
            scan(self.d)

    def test_gap(self):
        self.z.rename(self.root/'takeout-003.zip')
        with self.assertRaises(ValueError): scan(self.d)
