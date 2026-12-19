"""Compare explicit claims to labelled image text. No face or geolocation inference."""
import re
import unicodedata

LABELS={
    '活动地点':'活动地点|举办地点|举办地|活动地址|会议地点|比赛地点|会场|地点',
    '拍摄地点':'拍摄地点|拍摄地|取景地',
    '活动名称':'活动名称|会议名称|赛事名称|活动|赛事',
    '活动主题':'活动主题|会议主题',
    '主讲人':'主讲人|主讲嘉宾|主讲老师|主讲',
    '主持人':'主持人|主持',
    '嘉宾':'出席嘉宾|特邀嘉宾|嘉宾',
    '主办方':'主办单位|主办方|主办',
    '承办方':'承办单位|承办方|承办',
    '商户':'商家名称|商户名称|店铺名称|商家|商户|店名|门店名称',
}
TIPS={
    '活动地点':'比对主办方公告与场馆地址，活动地点不能证明实际拍摄地点。',
    '拍摄地点':'核对原始文件、拍摄记录和可见地标，图片标注可能被修改。',
    '活动名称':'核实活动全称、届次和官方日程，排除简称和往届素材。',
    '商户':'核对门店全称、分店地址和运营主体。'
}
def clean(s):
    return re.sub(r'\s+','',unicodedata.normalize('NFKC',s))

def tip(k):
    if k=='活动主题':return '请核对活动海报与主办方发布的正式主题。'
    if k in ('主办方','承办方'):return '核对公告落款与分工，承办和主办不能互换。'
    return TIPS.get(k,'仅核对文字署名。请查活动议程和出席记录，不能据此确认画面中的人。')

names={word:k for k,v in LABELS.items() for word in v.split('|')}
label='|'.join(sorted(names,key=len,reverse=True))
tag=re.compile(r'('+label+r')(?:[:]|(?:为|是)(?!否))')
denied=re.compile('并非|不是|未必|是否|不在|不确定|据说|疑似|可能|网传|[?？]|待定|取消|原定|变更|改为|更正|错误|假设|例如|否认')
vague=re.compile('^(?:这里|那里|现场|本市|当地|某地|不详|待公布|未知|谁|哪里|哪儿|无|暂无|未定|另行通知)$')

def extract(text):
    for sentence in re.split('[。；;！!\\n]',unicodedata.normalize('NFKC',text)):
        if denied.search(sentence):continue
        for part in re.split(r'[,|](?=(?:本次|此次|本场)?(?:'+label+r'|由|请|帮我))',clean(sentence)):
            part=clean(part)
            tags=list(tag.finditer(part))
            for j,m in enumerate(tags):
                value=part[m.end():tags[j+1].start() if j+1<len(tags) else None].strip('《》“”"「」:·.')
                if m.start() and j==0 and part[:m.start()] not in ('本次','本场','此次','图片中','图中','海报上','海报','本次活动','本场活动','本次会议','本次讲座'):continue
                if m.start() and part[m.start()-1] in '不非未无别':continue
                if names[m[1]] in ('主讲人','嘉宾','主持人') and re.search('[、,/和与]',value):
                    people=re.split('[、,/和与]',value)
                    if len(people)>1 and all(2<=len(a)<=8 for a in people):
                        for person in people:yield names[m[1]],person
                    continue
                if 2<=len(value)<=36 and not vague.fullmatch(value) and not re.search('[、,/或]|https?:|不详|待核实|并不|待确认|未知|尚未',value):
                    yield names[m[1]],value
            if tags:continue
            for kind,pattern in [
                ('活动地点',r'(?:本次|这场|此次|本场)?(?:活动|会议|论坛|赛事|比赛)(?:将)?(?:在|于)(.{2,22}?)(?:举办|举行|开幕|召开)$'),
                ('拍摄地点',r'(?:照片|图片|画面|现场)?(?:拍摄于|实拍于|摄于)(.{2,20})$'),
                ('拍摄地点',r'(?:这张|该)?(?:照片|图片|画面)(?:是)?在(.{2,20}?)(?:拍摄的|拍的|拍摄)$'),
                ('主讲人',r'(?:本次讲座|本场讲座|讲座)?由([\u4e00-\u9fff]{2,6})主讲$')]:
                m=re.fullmatch(pattern,part)
                if m and not vague.fullmatch(m[1]) and not re.search('[0-9年月日:/]',m[1]):yield kind,m[1]

def adjacent(left,right):
    if not left or not right:return False
    y=[b for a,b in left]
    z=[b for a,b in right]
    gap=min(a for a,b in right)-max(a for a,b in left)
    return -.01<=gap<=.07 and min(max(y),max(z))-max(min(y),min(z))>.55*max(max(y)-min(y),max(z)-min(z))

def fields(text,boxes):
    expected={}
    for k,v in extract(text):expected.setdefault(k,set()).add(v)
    if not expected:return []
    seen={}
    for i,(word,points) in enumerate(boxes):
        for k,v in extract(word):seen.setdefault(k,{}).setdefault(v,i)
        if i and clean(boxes[i-1][0]).rstrip(':') in names and adjacent(boxes[i-1][1],points):
            prev=clean(boxes[i-1][0]).rstrip(':')
            if not tag.search(clean(word)):
                for k,v in extract(prev+':'+word):seen.setdefault(k,{}).setdefault(v,i)
    rows=[]
    for k,values in expected.items():
        choices=seen.get(k,{})
        value=sorted(values)[0]
        idx=next(iter(choices.values()),None)
        other=next(iter(choices),'')
        if len(values)>1 or len(choices)>1:status='多项待核'
        elif not choices:status='缺少图证'
        elif value==other:status='署名一致' if k in ('主讲人','主持人','嘉宾') else '文字一致'
        elif value in other or other in value or (
            k in ('活动地点','拍摄地点') and re.sub('市|区|省','',value)==re.sub('市|区|省','',other)
        ):status='范围待核'
        else:status='文字差异'
        rows.append(dict(name=k,text='、'.join(sorted(values)[:3]),ocr='、'.join(list(choices)[:3]),
                         status=status,index=idx if len(choices)==1 else None,tip=tip(k)))
    return rows

def basis(item,events):
    p=item['photo']
    groups=[]
    def add(level,source,limit):
        groups.append(dict(level=level,source=source,limit=limit))
    if any(e['kind']=='同指纹上传' for e in events):
        add('可核记录','同指纹上传时间','能核对该文件存在的时间，无法确定首次发布或拍摄时间。')
    if p.get('pair',{}).get('regions'):
        add('可核记录','参考图像素差异','只能定位两个版本的变化，不能确定修改方向。')
    if p.get('similar') or p.get('copies'):
        add('局部线索','近似纹理' if p.get('similar') else '完全重复纹理','重复设计也可能命中。与版本差异来自同一图片，不能当作两份独立证据。')
    if p.get('fields') or any(r['ocr'] for r in p.get('scene',[])):
        add('识别线索','画面文字','识别可能有误，需对照原图及对应公告。')
    if p['info'].get('date') or p['info'].get('declarations'):
        add('文件自述','元数据与声明','标签可以编辑，需核对原文件。')
    if any(r['kind'] in ('视觉相似候选','整图匹配','局部匹配','相关页面') for log in p.get('web',[]) for r in log['rows']):
        add('候选线索','相似图片或页面','不能直接推断同源或首发时间。')
    if p.get('detector') or p.get('peer') or item.get('models',{}).get('读图'):
        add('模型观察','图像模型','只辅助复查，不能单独判定真伪、地点或身份。')
    return groups
