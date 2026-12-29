translations = {
    '未匹配':'Unmatched','已匹配':'Matched','重复':'Duplicate','需复核':'Review','未核验':'Unchecked',
    '同名但内容不同':'Same filename, different bytes','当前索引未找到相同内容':'No identical checksum in this index',
    '日期相差超过一天，勿重复上传':'Date differs by over a day. Do not upload again.',
    '内容校验值相同':'Checksum match','源包中已有相同内容':'Repeated source content',
    '格式暂不支持':'Unsupported format',
    'ZIP 加密条目，无法核验':'Encrypted ZIP entry; cannot verify',
    'ZIP 符号链接条目，未跟随或核验':'ZIP symlink entry; not followed or verified',
    '空文件（0 bytes），未进行内容匹配':'Empty file (0 bytes); not content-matched','扫描完成':'Scan complete','已复制到 ':'Copied to ',
    '读取目标图库…':'Reading library…','处理中…':'Working…','已检查':'Checked','项':'items',
    '已取消选择':'Cancelled','模拟完成':'Simulation complete','日期未核验':'Date not checked',
    '同名日志提示':'Log hint for this filename: ','忽略格式':'ignored format','疑似重复':'possible duplicate',
    '发生错误':'error','已跳过':'skipped','操作中止':'Stopped','请选择 ZIP 所在目录':'Choose a ZIP folder',
    '目标索引为空，请检查路径或权限':'Empty index. Check path and permissions',
    '目录内未发现 ZIP 文件':'No ZIP files found','请选择目标图库目录':'Choose a destination library',
    '检测到 ZIP 分卷编号缺口，请补齐再核对':'ZIP sequence gap. Supply all parts.',
    '检查服务器地址和只读密钥':'Check server and read-only key','远程连接请使用 HTTPS，或通过本机隧道连接':'Use HTTPS or a local tunnel',
    '请将补传目录放在目标库之外':'Select an output folder outside your library',
    '请检查接口权限和版本':'Check API permissions and version',
}
def english(state):
    view=state.copy()
    text=view.get('msg','')
    for k in sorted(translations,key=len,reverse=True):
        text=text.replace(k,translations[k])
    view['msg']=text
    if 'data' in view:
        def row(r):
            note=r['note']
            for k,v in translations.items(): note=note.replace(k,v)
            return dict(r,status=translations[r['status']],note=note)
        view['data']=dict(view['data'],rows=[row(r) for r in view['data']['rows']])
    return view
