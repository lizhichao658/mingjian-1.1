"""Offline report. Only stored, escaped material enters the document."""
from html import escape
from datetime import datetime
from hashlib import sha256
import json,re

def e(value):
    return escape(str(value or ''))

def link(title,url):
    return f'<a href="{e(url)}">{e(title)} ↗</a>' if re.match(r'^https?://',url or '') else e(title)

def figure(src,caption):
    if not src.startswith('data:image/jpeg;base64,'):return ''
    return f'<figure><img src="{e(src)}"><figcaption>{e(caption)}</figcaption></figure>'

def markup(items):
    digest=sha256(json.dumps(items,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
    code='MJ-'+digest[:12].upper()
    latest=next((d for d in reversed(items) if d['kind']!='追问'),items[-1])
    inv=latest.get('investigation',{})
    claims=inv.get('claims',[])
    headline=latest.get('photo',{}).get('joint',{}).get('headline') or latest['answer'].split('\n')[0]
    critical=[c for c in claims if c['status'] in ('范围不足','有差异','待补充')]
    if critical:headline='「'+critical[0]['quote'][:75]+'」'+critical[0]['status']+'，请优先复核。'
    content=['''<!DOCTYPE html><html lang="zh-CN"><meta charset="UTF-8"><title>明鉴 AI 研判报告</title><style>
    @page{size:A4;margin:19mm 16mm 21mm}
    *{box-sizing:border-box}body{font:10pt/1.65 'Microsoft YaHei',sans-serif;color:#22334c;margin:0;overflow-wrap:anywhere}
    header{border-top:5px solid #3153d8;padding:15px 0 8px}header b,h2,a{color:#294fc6}header small{float:right}
    h1{font-size:24pt;line-height:1.35;margin:12px 0}h2{font-size:15pt;margin:20px 0 8px;border-bottom:1px solid #cfd9ee;padding-bottom:6px}
    h3{margin:14px 0 6px;font-size:11pt}h2,h3,summary{break-after:avoid}p{margin:6px 0;white-space:pre-wrap}
    small,figcaption{color:#61718e;font-size:8.5pt}aside{padding:14px 17px;background:#edf3ff;border-left:4px solid #4864dc;margin:10px 0}
    .grid{display:flex;gap:14px;flex-wrap:wrap}figure{break-inside:avoid;max-width:47%;margin:5px 0}
    img{display:block;max-width:100%;max-height:58mm;margin-bottom:5px}
    table{width:100%;border-collapse:collapse;table-layout:fixed}th,td{text-align:left;vertical-align:top;padding:7px;border:1px solid #dbe3f2;font-size:9pt}th{background:#f1f5ff}
    tr,.card{break-inside:avoid}.card{border:1px solid #dae3f6;padding:9px 12px;margin:8px 0;border-radius:6px}
    .round{break-before:page}code{font:8pt Consolas,monospace;color:#45618c}a{text-decoration:none}
    .round{font-size:9pt;line-height:1.45}.round header{padding:9px 0 0}.round h2{margin:10px 0 6px;font-size:13pt}
    .round p{margin:4px 0}.round h3{margin:8px 0 4px}.round aside{padding:6px 10px}
    .round figure{margin:0}.round img{max-height:42mm}.round small{font-size:8pt}
    .material{display:flex;align-items:center;justify-content:space-between;gap:14px;break-inside:avoid}.material>p{flex:1}
    .material .grid{width:49%}.material figure:only-child{max-width:100%}
    body>header:first-child{border:0;background:linear-gradient(115deg,#11284c,#24468e 75%,#15697d);color:white;border-radius:12px;padding:19px 22px;font-size:9pt}
    body>header:first-child :is(b,small){color:#cbe6ff;letter-spacing:1px}
    h1{letter-spacing:2px}aside{border-radius:0 9px 9px 0}body>aside{border-color:#169887;background:#eff9f7}
    th{background:#e6effc;color:#193f74}tbody tr:nth-child(2n){background:#f6f9fe}
    *{-webkit-print-color-adjust:exact;print-color-adjust:exact}
    </style><body>''',
    f'<header><b>明鉴 AI　 /　 证据核验</b><small>{code}</small><h1>信息核验报告</h1>{datetime.now().astimezone():%Y-%m-%d %H:%M %z}　·　{len(items)} 轮记录　·　{e(latest["mode"])}</header>',
    f'<aside><b>最近一次研判</b><p>{e(headline)}</p>{e(latest.get("question"))}</aside>']
    if claims:
        content.append('<h2>主张与证据对照</h2><table><thead><tr><th style="width:32%">原文</th><th style="width:18%">本地检查</th><th>依据与缺口</th></tr></thead><tbody>')
        for c in claims:
            evidence='<br>'.join('第 '+str(v['round']+1)+' 轮 · '+e(v['label'])+'　'+e(v['detail']) for v in c['links'])
            content.append('<tr><td>'+e(c['quote'])+'</td><td>'+e(c['status'])+'</td><td>'+(evidence or '缺少直接证据')+'</td></tr>')
        content.append('</tbody></table><small>列出 '+str(len(claims))+' / '+str(inv['total'])+' 项候选内容。联网结论按查询原句另列，未自动覆盖本地检查。</small>')
    content.append('<h2>阅读说明</h2><p>请核验材料原件及来源。未命中不代表真实。图像差异与模型信号不能单独判定篡改或生成。相关资料仅供核查。</p><h3>本次会话快照 · SHA-256</h3><code>'+digest+'</code><p>指纹用于识别本次导出的记录版本，不构成签名或来源证明。</p>')
    for i,d in enumerate(items,1):
        content.append(f'<div class="round"><header><b>第 {i:02} 轮　 /　 {e(d["kind"])}</b><small>{code}</small></header><h2>{e(d["mode"])} · 输入与识别</h2><div class="material"><p>{e(d["raw"])}</p>')
        if d.get('proofUpdate'):
            u=d['proofUpdate']
            content.append('<p>原疑点 '+e(d['proofTarget'])+' · '+e(u['previous'])+' → '+e(u['state'])+' · '+e(u['reason'])+'</p>')
        if d.get('proofTarget'):
            content.append('<p>补证关联 · 第'+str(d['origin']+1)+'轮 '+e(d['proofTarget'])+' · 已收件，待核验</p>')
        p=d.get('photo',{})
        if d.get('image'):
            content.append('<div class="grid">'+figure(d['image'],'本轮待核图 · 预览')+figure(p.get('pair',{}).get('image',''),'参考图 · 预览')+'</div>')
        content.append('</div>')
        if p:
            content.append('<h3>图像核验</h3><p>'+e(d.get('photoSummary'))+'</p><code>'+e(p['info']['sha'])+'</code>')
            if p.get('pair',{}).get('textureChecks') and p['pair'].get('heat'):
                content.append(figure(p['pair']['heat'],'版本差异热图 · 亮色表示版本间差异较大。纹理框按下列顺序定位。'))
                boxes=p.get('copies') or p['similar']['regions']
                for i,(x,y,w,h) in enumerate(boxes):
                    content.append(f'<p>{chr(65+i)} 框中心 · 距左 {(x+w/2)*100:.1f}%　距顶 {(y+h/2)*100:.1f}%</p>')
            if pair:=p.get('similar'):
                content.append(figure(pair['heat'],'近似纹理匹配 · 亮区为对齐后灰度接近的区域，暗灰背景未比较，不能判定篡改。'))
            if peer:=p.get('peer'):
                content.append('<p>PE Tiny 中心裁剪 · '+e(str(peer['raw']))+'　JPEG 75 · '+e(str(peer['jpeg']))+'　双版本实验阈值 0.95</p>')
            detector=p.get('detector') or {}
            if detector.get('passes'):
                labels=['历史预览' if p['info'].get('previewOnly') else '分析副本','JPEG 75','JPEG 65']
                marks=[label+' · '+('不可用' if v is None else '出现线索' if v else '未命中') for label,v in zip(labels,detector['passes'])]
                content.append('<aside>生成特征筛查 · '+e(detector.get('model'))+'<p>'+e('　'.join(marks))+'</p>'+e(detector.get('state'))+'<p>同一模型重复检查，不能单独判断真伪。</p></aside>')
            if p.get('joint'):
                content.append('<aside>'+e(p['joint']['headline'])+'</aside>')
                for tag,msg in p['joint']['facts']:
                    if tag=='模型' and detector.get('passes'):continue
                    content.append('<p>'+e(tag)+'　'+e(msg)+'</p>')
            if p.get('scene'):
                content.append('<h3>图文标注核对</h3>')
                for r in p['scene']:
                    content.append('<p>'+e(r['name'])+' · '+e(r['status'])+'　文字 '+e(r['text'])+' / 图中 '+e(r['ocr'] or '未识别到同项')+'<br>'+e(r['tip'])+'</p>')
            if p.get('joint',{}).get('basis'):
                content.append('<h3>证据类型与局限</h3>')
                for r in p['joint']['basis']:
                    content.append('<p>'+e(r['level'])+' · '+e(r['source'])+'　'+e(r['limit'])+'</p>')
            if p.get('joint',{}).get('timeline'):
                content.append('<h3>图片时间线</h3><p>上传时间按 UTC 记录。上传记录不能单独证明拍摄时间或首次发布。</p>')
                for event in p['joint']['timeline']:
                    content.append('<p>'+e(event['day'])+' '+e(event.get('utc'))+' · '+e(event['kind'])+' · '+link(event['title'],event.get('url'))+'</p>')
            for log in p.get('web',[]):
                if log['provider']=='versions':
                    content.append('<p>Commons 版本追踪 · '+e(log['checked'])+(' · 仅查最近 50 条' if log.get('truncated') else '')+'</p>')
                    for r in log['rows']:
                        content.append('<p>'+link(r['title'],r['url'])+' · '+e(r['at'])+' · '+e(r['kind'])+' · SHA-1 '+e(r.get('sha1'))+'</p>')
                    continue
                content.append('<h3>'+e(log['provider'])+'　'+e(log['checked'])+'</h3>')
                for r in log['rows']:content.append('<p>'+link(r['title'],r['url'])+'　'+e(r['kind'])+'　'+e(r.get('at'))+(' · 用户选取文件 '+e(r['verification']['label'])+' · SHA-256 '+e(r['verification']['sha256']) if r.get('verification') else '')+'</p>')
        content.append('<h2>研判记录</h2><p>'+e(d['answer'].split('补证摘录｜')[0].strip()).replace('\n\n','\n')+'</p>')
        if d.get('reviews'):
            content.append('<h3>逐项复核与参考出处</h3>')
            for row in d['reviews']:
                source=row['source']
                state=(row.get('signal') or {}).get('state','已驳回')
                content.append('<div class="card"><b>'+e(source['id'])+' · '+e(source['signal'])+' · '+e(state)+'</b><p>'+e(source['quote'])+'</p>')
                for msg in row.get('issues',[]):content.append('<p>校验提示　'+e(msg)+'</p>')
                if row.get('critic'):content.append('<p>补证建议　'+e(row['critic']['request'])+'</p>')
                if row.get('judge'):content.append('<p>复核意见　'+e(row['judge']['assessment'])+'</p>')
                if not row.get('signal') and (row.get('judge') or {}).get('basis'):
                    content.append('<p>撤回依据摘录　“'+e(row['judge']['basis'])+'”</p>')
                refs=[r for r in row['cards'] if r.get('used')]
                for r in refs:
                    content.append('<p>类比参考　'+link(r['title'],r['url'])+'　'+e(r['id'])+'　'+e(r.get('version'))+'</p>')
                if not refs:content.append('<small>没有引用同项资料。</small>')
                content.append('</div>')
            content.append('<small>类比资料用于核对背景，不能直接证明本案事实。</small>')
        if d.get('diff'):
            content.append('<h3>整改复检 · 对照第 '+str(d['diff']['source']+1)+' 轮</h3>')
            for note in d['diff'].get('scope',[]):content.append('<p>'+e(note)+'</p>')
            for change in d['diff'].get('changes',[]):
                content.append('<div class="card"><p>修改前　'+e(change['before'] or '（新增）')+'</p><p>修改后　'+e(change['after'] or '（移除）')+'</p></div>')
            for k,label in [('removed','不再命中'),('kept','仍然命中'),('added','新增')]:
                content.append('<p>'+label+'　'+e('、'.join(d['diff'][k]) or '无')+'</p>')
        for log in d.get('lookups',[]):
            content.append('<h3>'+('原句与澄清核查' if log.get('counter') else '联网核查')+' · '+e(log['query'])+'</h3><p>'+e(log['summary'])+'　'+e(log.get('note'))+'　'+e(log['at'])+'</p>')
            if plan:=log.get('plan'):
                content.append('<aside>原状态 · '+e(plan['before'])+'　→　'+e(plan['now'])+'<p>'+e(plan['step'])+'</p></aside>')
                if overview:=plan.get('overview'):
                    from evidence_summary import describe
                    content.append('<aside>同一查询累计 · '+e(overview['verdict'])+'<p>'+e(overview['summary'])+'</p><p>'+e('；'.join(map(describe,overview['groups'])))+'</p>'+e(overview['caveat'])+'</aside>')
            if op:=log.get('opinion'):
                for role,label in [('critic','DeepSeek 质疑'),('judge','千问复判')]:
                    content.append('<p>'+label+' · 引文 '+e(str(op[role]['ids']))+'　'+e(op[role]['text'])+'</p>')
            for number,r in enumerate(log['rows'],1):
                content.append('<div class="card">['+str(number)+'] '+link(r['title'],r['url'])+'　'+e(r['state'])+'<p>'+e(r['quote'] or '仅摘要，未验证引文')+'</p>'+e(r['reason'])+'</div>')
        content.append('<h3>知识库检索线索</h3>')
        for c in d['cards']:content.append('<div>'+e(c['id'])+'　'+link(c['title'],c['url'])+'</div>')
        content.append('<h3>执行记录</h3><small>'+e(d.get('route',{}).get('reason',''))+'</small>')
        tasks=d.get('trace',[])
        if tasks and all('startMs' in t and 'endMs' in t for t in tasks):
            content.append('<table><thead><tr><th style="width:49%">本轮步骤</th><th>开始 / ms</th><th>结束 / ms</th><th>状态</th></tr></thead><tbody>')
            for t in sorted(tasks,key=lambda x:x['startMs']):
                content.append('<tr><td>'+e(t['name'])+'</td><td>'+str(int(t['startMs']))+'</td><td>'+str(int(t['endMs']))+'</td><td>'+('完成' if t['ok'] else '未完成')+'</td></tr>')
            content.append('</tbody></table><small>相对本轮开始计时，重叠区间按并行处理展示。后续联网查询另记。</small>')
        else:
            content.append('<p>'+e(' / '.join(t['name']+' '+(str(t['ms'])+' ms' if t['ok'] else '未完成') for t in tasks))+'</p>')
        content.append('<p>'+e('；'.join(d['notes']))+'</p></div>')
    return ''.join(content)+'</body></html>',code

def render(browser,html,code):
    page=browser.new_page(java_script_enabled=False,offline=True)
    try:
        page.set_content(html)
        return page.pdf(format='A4',print_background=True,display_header_footer=True,
            header_template='<span></span>',footer_template='<div style="font:9px Arial;color:#667799;margin:0 16mm;width:100%">'+code+'　 /　 <span class="pageNumber"></span> · <span class="totalPages"></span></div>')
    finally:page.close()

def pdf(items):
    import sys,base64
    from local_worker import pdf_worker
    html,code=markup(items)
    result=pdf_worker.request(sys.executable,html=html,code=code)
    data=base64.b64decode(result['pdf'],validate=True)
    if not data.startswith(b'%PDF-'):raise ValueError('invalid PDF')
    return data,code
