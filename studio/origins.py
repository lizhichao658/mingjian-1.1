"""Explicit web lookups and local, per-device reverse image search."""
import json,os,re,urllib.request as http
from datetime import datetime,timezone
from urllib.parse import urlsplit,quote,unquote
import cv2,numpy as np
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
        for r in response['webDetection'].get('pagesWithMatchingImages',[])[:10]:
            if not category(r.get('url','')):continue
            kind='整图匹配' if r.get('fullMatchingImages') else ('局部匹配' if r.get('partialMatchingImages') else '相关页面')
            rows.append(dict(title=(r.get('pageTitle') or urlsplit(r['url']).hostname)[:150],url=r['url'],kind=kind,at=''))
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
    def features(im):
        im.thumbnail((900,900))
        gray=np.asarray(im.convert('L'))
        keys,desc=cv2.SIFT_create(nfeatures=1200).detectAndCompute(gray,None)
        return np.float32([k.pt for k in keys]),desc,gray.size
    a,x,size_a=features(original)
    b,y,size_b=features(candidate)
    unknown=result('未找到稳定对应区域，不能排除同源')
    if min(len(a),len(b))<16:return unknown
    matcher=cv2.BFMatcher()
    def pairs(x,y):
        return {m.queryIdx:m.trainIdx for m,n in matcher.knnMatch(x,y,k=2) if m.distance<.72*n.distance}
    reverse_map=pairs(y,x)
    matches=[(i,j) for i,j in pairs(x,y).items() if reverse_map.get(j)==i]
    if len(matches)<16:return unknown
    i,j=np.array(matches).T
    u,v=a[i],b[j]
    matrix,mask=cv2.estimateAffinePartial2D(u,v,ransacReprojThreshold=3)
    if matrix is None:return unknown
    keep=mask.ravel().astype(bool)
    count=int(keep.sum())
    if count<16 or count<.6*len(matches):return unknown
    area=lambda pts:cv2.contourArea(cv2.convexHull(pts[keep]))
    if max(area(u)/size_a,area(v)/size_b)<.16:return unknown
    return result(f'发现局部几何对应（{count}/{len(matches)} 对特征点符合变换），可能含共用素材，需核对上下文')

def assessment(item):
    p=item['photo']
    info=p['info']
    facts=[]
    if p.get('pair'):facts.append(['像素',p['pair']['status']])
    if p['copies']:facts.append(['纹理','存在完全重复区域，排版或复制均有可能。'])
    for f in p['fields']:
        facts.append(['图文',f['name']+' · 文字 '+f['text']+' / 图中 '+f['ocr']+('，一致' if f['same'] else '，数值不符，请复核 OCR')])
    if info['date']:facts.append(['时间','文件自述拍摄时间 '+info['date']+'，标签可修改。'])
    if info.get('declarations'):
        facts.insert(0,['声明','、'.join(info['declarations'])+'。文件标签可被修改，未验证签名。'])
    if p.get('peer',{}).get('high'):
        facts.append(['模型','PE Tiny 两个版本均达到实验阈值，需结合来源复查。'])
    if p.get('detector'):facts.append(['模型',p['detector'].get('state','未判读')+'。不可单独认定真伪。'])
    dates=re.findall(r'((?:19|20)\d\d)年(\d{1,2})月(\d{1,2})日',item['text'])
    claimed=None
    tied=r'(?:(?:拍摄于|摄于|拍摄时间[为是：:]?|实拍于)\s*(?:19|20)\d\d年\d{1,2}月\d{1,2}日|(?:19|20)\d\d年\d{1,2}月\d{1,2}日\s*(?:拍摄|实拍|的现场照片))'
    if len(dates)==1 and re.search(tied,item['text']):
        try:claimed=datetime(*map(int,dates[0])).date()
        except ValueError:pass
    earlier=False
    if claimed:
        facts.append(['日期','文字提及的拍摄日 '+str(claimed)])
    if claimed and info['date'] and info['date'][:10].replace(':','-')!=str(claimed):
        facts.append(['时间','文字日期与文件标签不一致，请核对原文件、时区及设备时间。'])
    for log in p.get('web',[]):
        if not log['rows']:facts.append(['来源','本次查询未命中，不能由此证明原创。'])
        for index,r in enumerate(log['rows']):
            exact=r['kind'] in ('同文件','文件指纹匹配')
            if index<4:
                facts.append(['来源',r['kind']+' · '+r['title']+(' · 文件版本日期 '+r['at'][:10] if exact and isinstance(r.get('at'),str) and r['at'] else '')])
            if r.get('verification'):
                facts.append(['比对','用户选取的文件 · '+r['verification']['label']+'。未验证文件与网页的关联。'])
            if claimed and exact and r.get('at'):
                try:day=datetime.fromisoformat(r['at'].replace('Z','+00:00')).date()
                except (ValueError,TypeError,AttributeError):continue
                if (claimed-day).days>1 and (not earlier or day<earlier):earlier=day
    if earlier:facts.insert(0,['时间',f'已查到的同指纹版本最早为 {earlier}，早于所述拍摄日，需核实旧图新用。'])
    conflict=any(not f['same'] for f in p['fields'])
    if earlier:headline='发现更早的同文件记录，优先核对拍摄日期'
    elif claimed and info['date'] and info['date'][:10].replace(':','-')!=str(claimed):headline='拍摄日期有出入，需核对文件记录'
    elif conflict:headline='文字与图片识别存在差异，优先核对原图'
    elif p.get('pair',{}).get('regions'):headline='两图存在局部差异，请核实各版本来源'
    elif any(log['rows'] for log in p.get('web',[])):headline='找到候选来源，需核对是否同图及其发布上下文'
    else:headline='现有证据不足以判定真伪，建议追查来源'
    return dict(headline=headline,facts=facts)

