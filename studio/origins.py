"""Explicit web lookups and local, per-device reverse image search."""
import json,os,re,urllib.request as http
from datetime import datetime,timezone
from urllib.parse import urlsplit,quote,unquote
import cv2,numpy as np
from version_history import timeline
from scene import basis
from council import NoRedirect,credential
from provenance import category

def phash(image):
    gray=cv2.resize(np.asarray(image.convert('L')),(32,32),interpolation=cv2.INTER_AREA)
    freq=cv2.dct(gray.astype(np.float32))[:8,:8].flatten()[1:]
    mid=np.median(freq)
    return '%016x'%sum(int(v>mid)<<i for i,v in enumerate(freq))

def historical(db,item,until):
    info=item['photo']['info']
    rows=db.execute("""select seq,created,json_extract(payload,'$.photo.info.sha'),json_extract(payload,'$.photo.info.hash')
        from rounds where json_extract(payload,'$.photo.info.sha') is not null and seq<? order by seq""",(until,))
    matches=[]
    for seq,at,sha,h in rows:
        exact=info['sha']==sha
        if not exact and (not h or not info.get('hash') or int(h,16)==0): continue
        dist=0 if exact else (int(info['hash'],16)^int(h,16)).bit_count()
        if dist<=6: matches.append(dict(seq=seq,time=at+'Z',exact=exact,distance=dist))
    found=sorted(matches,key=lambda r:(not r['exact'],r['distance'],r['time']))[:4]
    for match in found:
        match['image']=db.execute("select json_extract(payload,'$.image') from rounds where seq=?",(match['seq'],)).fetchone()[0]
    if len(found)<4 and item.get('image'):
        from photo import read as decode
        from registration import match
        # Bound CPU and memory. Old previews need no schema migration.
        recent=db.execute('''select seq,created,json_extract(payload,'$.image')
            from rounds where seq<? and json_extract(payload,'$.photo.info.sha') is not null
            order by seq desc limit 8''',(until,))
        target=None
        for seq,at,src in recent:
            if not src or any(m['seq']==seq for m in found):continue
            try:
                if target is None:target=decode(item['image'])[0]
                fit=match(target,decode(src)[0])
            except (OSError,ValueError,IndexError,cv2.error):
                continue
            if fit and fit[1]['spread']>=.10 and fit[1]['error']<=1.2:
                found.append(dict(seq=seq,time=at+'Z',exact=False,distance=None,
                                  geometry=fit[1],image=src))
                if len(found)==4:break
    return found

def read(req):
    with http.build_opener(NoRedirect()).open(req,timeout=20) as r:return json.load(r)

def image_hits(response):
    # Text messages may invent URLs even when the image tool explicitly returned [].
    rows=[]
    seen=set()
    completed=False
    for part in response.get('output',[]):
        if part.get('type')!='image_search_call' or part.get('status')!='completed':continue
        raw=part.get('output')
        hits=json.loads(raw) if isinstance(raw,str) else raw
        if not isinstance(hits,list):continue
        completed=True
        for hit in hits:
            if not isinstance(hit,dict):continue
            url=hit.get('url')
            if not isinstance(url,str) or not category(url) or url in seen:continue
            seen.add(url)
            title=str(hit.get('title') or urlsplit(url).hostname)[:150]
            row=dict(title=title,url=url,at='',kind='视觉相似候选')
            u=urlsplit(url)
            if u.hostname in ('upload.wikimedia.org','thumb.wikimedia.org'):
                path=re.match(r'^/wikipedia/commons/(?:thumb/)?[0-9a-f]/[0-9a-f]{2}/([^/]+)',u.path)
                if path:
                    row['filePage']='https://commons.wikimedia.org/wiki/File:'+quote(unquote(path[1]),safe='()_-.,')
            rows.append(row)
    if not completed:raise ValueError('no completed search')
    return rows[:10]

def search_bailian(image):
    from PIL import Image
    from photo import preview
    import base64,io
    img=Image.open(io.BytesIO(base64.b64decode(image.split(',',1)[1])))
    img.thumbnail((720,720))
    parts=[dict(type='input_text',text='调用一次图搜图查找相同的图片，结束后只回答完成。'),
           dict(type='input_image',image_url=preview(img.convert('RGB')))]
    payload=dict(model='qwen3.6-plus',input=[dict(role='user',content=parts)],
        tools=[dict(type='image_search')],max_output_tokens=400,enable_thinking=False)
    req=http.Request('https://dashscope.aliyuncs.com/compatible-mode/v1/responses',json.dumps(payload).encode(),
        {'Authorization':'Bearer '+credential('DASHSCOPE_API_KEY'),'Content-Type':'application/json'})
    with http.build_opener(NoRedirect()).open(req,timeout=45) as response:
        return image_hits(json.load(response))

def reverse(item,provider):
    if provider=='commons':
        digest=item['photo']['info']['sha1']
        if not re.fullmatch('[a-f0-9]{40}',digest):raise ValueError()
        url='https://commons.wikimedia.org/w/api.php?action=query&list=allimages&aiprop=timestamp%7Curl%7Csha1&format=json&aisha1='+digest
        req=http.Request(url,headers={'User-Agent':'MingJianStudio/0.1 (educational image provenance; Python urllib)'})
        rows=[dict(title=r['name'],url=r['descriptionurl'],at=r['timestamp'],kind='文件指纹匹配')
              for r in read(req)['query']['allimages'] if r.get('sha1')==digest and r.get('descriptionurl','').startswith('https://commons.wikimedia.org/')]
    elif provider=='bailian':
        rows=search_bailian(item['image'])
    elif provider=='vision':
        key=os.getenv('GOOGLE_CLOUD_VISION_API_KEY','')
        if not key:raise LookupError()
        body={'requests':[{'image':{'content':item['image'].split(',',1)[1]},'features':[{'type':'WEB_DETECTION','maxResults':10}]}]}
        req=http.Request('https://vision.googleapis.com/v1/images:annotate',json.dumps(body).encode(),
                         {'Content-Type':'application/json','X-Goog-Api-Key':key})
        response=read(req)['responses'][0]
        if 'error' in response:raise ValueError()
        rows=[]
        web=response.get('webDetection') or {}
        seen=set()
        for r in web.get('pagesWithMatchingImages',[])[:10]:
            if not isinstance(r,dict) or not isinstance(r.get('url'),str) or r['url'] in seen:continue
            seen.add(r['url'])
            if not category(r.get('url','')):continue
            kind='整图匹配' if r.get('fullMatchingImages') else ('局部匹配' if r.get('partialMatchingImages') else '相关页面')
            rows.append(dict(title=(r.get('pageTitle') or urlsplit(r['url']).hostname)[:150],url=r['url'],kind=kind,at=''))
        for field,kind in [('fullMatchingImages','整图候选文件'),('partialMatchingImages','局部候选文件'),('visuallySimilarImages','视觉相似候选')]:
            for hit in web.get(field,[]) or []:
                url=hit.get('url') if isinstance(hit,dict) else None
                if not isinstance(url,str) or url in seen or not category(url):continue
                seen.add(url)
                rows.append(dict(title=urlsplit(url).hostname,url=url,kind=kind,at=''))
                if len(rows)>=15:break
            if len(rows)>=15:break
    else:raise ValueError()
    return dict(provider=provider,rows=rows,checked=datetime.now(timezone.utc).isoformat(timespec='seconds'))

def verify_candidate(item,src):
    from photo import read as decode
    candidate,info=decode(src)
    def result(label):
        return dict(label=label,sha256=info['sha'],checked=datetime.now(timezone.utc).isoformat(timespec='seconds'))
    if info['sha']==item['photo']['info']['sha']:
        return result('与提交文件 SHA-256 相同')
    original,_=decode(item['image'])
    from registration import match
    fit=match(original,candidate)
    if not fit:return result('未找到稳定对应区域，不能排除同源')
    _,stats=fit
    count,total=stats['inliers'],stats['matches']
    return dict(result(f'发现局部几何对应（{count}/{total} 对特征点符合变换），可能含共用素材，需核对上下文'),geometry=stats)

def assessment(item):
    p=item['photo']
    info=p['info']
    facts=[]
    if p.get('pair'):facts.append(['像素',p['pair']['status']])
    for f in p['fields']:
        if f.get('changedArea'):
            facts.append(['交叉核对',f['name']+'的识别框内存在版本差异，可能来自文字或背景，请对照原件。'])
    checks=p.get('pair',{}).get('textureChecks',[])
    overlap=any(c['flagged'] for c in checks)
    if checks:
        stats='、'.join(chr(65+c['index'])+' 框'+('可比范围不足' if c['percent'] is None else f"差异像素 {c['percent']}%") for c in checks)
        facts.append(['纹理对照',stats+'。'+('请查看对应版本和原文件，不能确定修改方向。' if overlap else '未达到联合提示条件，不排除其他变化。')])
    if p.get('similar'):facts.append(['纹理','两处局部纹理相似，重复设计或自然结构也可能匹配。'])
    if p['copies']:facts.append(['纹理','存在完全重复区域，排版或复制均有可能。'])
    for f in p['fields']:
        facts.append(['图文',f['name']+' · 文字 '+f['text']+' / 图中 '+f['ocr']+('，一致' if f['same'] else '，数值不符，请复核 OCR')])
    if info['date']:facts.append(['时间','文件自述拍摄时间 '+info['date']+'，标签可修改。'])
    if info.get('declarations'):
        facts.insert(0,['声明','、'.join(info['declarations'])+'。文件标签可被修改，未验证签名。'])
    if p.get('peer',{}).get('high'):
        facts.append(['模型','PE Tiny 两个版本均达到实验阈值，需结合来源复查。'])
    if p.get('detector'):facts.append(['模型',p['detector'].get('state','未判读')+'。不可单独认定真伪。'])
    main,peer=p.get('detector') or {},p.get('peer') or {}
    if main.get('model')=='RAIW v12' and main.get('level')!='unavailable' and peer:
        if main.get('weakReview'):
            summary='有弱线索，未达到联合提示标准。请比对原文件与更早的发布记录，不能据此判断真伪。'
        elif main.get('crossReview'):
            summary='两模型组合触发补充复查，未达到各自独立提示条件，请核对原文件。'
        elif main.get('matched') and peer.get('high'):
            summary='两个模型均有线索，仍需检查生成声明和来源。'
        elif main.get('matched') or peer.get('high'):
            summary='只有一个模型达到稳定提示条件，另一模型未提供印证。'
        else:
            summary='两模型均无稳定提示，仍可能漏检生成图。'
        facts.append(['双模型',summary])
    text=re.sub(r'((?:19|20)\d{2})[-/.](\d{1,2})[-/.](\d{1,2})(?!\d)',r'\1年\2月\3日',item['text'])
    dates=re.findall(r'((?:19|20)\d\d)年(\d{1,2})月(\d{1,2})日',text)
    claimed=None
    tied=r'(?:(?:拍摄于|摄于|拍摄时间[为是：:]?|实拍于)\s*(?:19|20)\d\d年\d{1,2}月\d{1,2}日|(?:19|20)\d\d年\d{1,2}月\d{1,2}日\s*(?:拍摄|实拍|的现场照片))'
    if len(dates)==1 and re.search(tied,text) and not re.search('并非|不是|未必|疑问|是否|[?？]',text):
        try:claimed=datetime(*map(int,dates[0])).date()
        except ValueError:pass
    events=timeline(item,claimed)
    earlier=next((e['day'] for e in events if e['kind']=='同指纹上传' and claimed and
                  (claimed-datetime.fromisoformat(e['day']).date()).days>1),None)
    if claimed:
        facts.append(['日期','文字提及的拍摄日 '+str(claimed)])
    if claimed and info['date'] and info['date'][:10].replace(':','-')!=str(claimed):
        facts.append(['时间','文字日期与文件标签不一致，请核对原文件、时区及设备时间。'])
    for log in p.get('web',[]):
        if not log['rows']:facts.append(['来源','本次查询未命中，不能由此证明原创。'])
        if log.get('provider')=='versions':
            hits=sum(r['kind']=='文件指纹匹配' for r in log['rows'])
            facts.append(['版本',f"查到 {len(log['rows'])} 条上传记录，其中 {hits} 条与待核文件指纹相同。"+('仅查最近 50 条。' if log.get('truncated') else '')])
            continue
        for index,r in enumerate(log['rows']):
            exact=r['kind'] in ('同文件','文件指纹匹配')
            if index<4:
                facts.append(['来源',r['kind']+' · '+r['title']+(' · 文件版本日期 '+r['at'][:10] if exact and isinstance(r.get('at'),str) and r['at'] else '')])
            if r.get('verification'):
                facts.append(['比对','用户选取的文件 · '+r['verification']['label']+'。未验证文件与网页的关联。'])
    if earlier:facts.insert(0,['时间',f'已查到的同指纹版本最早为 {earlier}，早于所述拍摄日，需核实旧图新用。'])
    conflict=any(not f['same'] for f in p['fields'])
    if earlier:headline='发现更早的同文件记录，优先核对拍摄日期'
    elif claimed and info['date'] and info['date'][:10].replace(':','-')!=str(claimed):headline='拍摄日期有出入，需核对文件记录'
    elif any(not f['same'] and f.get('changedArea') for f in p['fields']):
        headline='图文数值不符，且识别框内存在版本差异，请优先核对原件'
    elif conflict:headline='文字与图片识别存在差异，优先核对原图'
    elif any(r['status']=='文字差异' for r in p.get('scene',[])):
        headline='图文标注存在差异，请核对'+ '、'.join(r['name'] for r in p['scene'] if r['status']=='文字差异')
    elif overlap:headline='重复纹理框内存在版本差异，请对照两个版本的原件'
    elif p.get('pair',{}).get('regions'):headline='两图存在局部差异，请核实各版本来源'
    elif any(e['kind']=='同指纹上传' for e in events):headline='找到同指纹上传记录，请核对发布背景与拍摄时间'
    elif p.get('web') and all(log.get('provider')=='versions' for log in p['web']):headline='同名版本未匹配待核指纹，无法确认图片出处'
    elif any(log['rows'] for log in p.get('web',[])):headline='找到候选来源，需核对是否同图及其发布上下文'
    elif p.get('similar') or p['copies']:headline='发现重复纹理，请核对原始设计或未压缩版本'
    else:headline='现有证据不足以判定真伪，建议追查来源'
    return dict(headline=headline,facts=facts,timeline=events,basis=basis(item,events))

