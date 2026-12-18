"""Public file revisions. Never request a user-supplied URL or transmit the local image."""
from datetime import datetime,timezone
import re
from urllib.parse import quote,unquote,urlsplit
from urllib.request import Request

def filename(value):
    if not isinstance(value,str) or len(value)>1400:raise ValueError()
    name=value.strip()
    if name.startswith('https://'):
        url=urlsplit(name)
        if url.netloc!='commons.wikimedia.org' or not url.path.startswith('/wiki/File:'):raise ValueError()
        name=unquote(url.path[11:],errors='strict')
    else:name=name.removeprefix('File:')
    name=name.strip().replace(' ','_')
    if not name or len(name.encode())>255 or re.search(r'[\x00-\x1f|:/\\#?<>\[\]{}]',name):raise ValueError()
    if not re.search(r'\.(?:jpe?g|png|gif|webp|bmp|tiff?|svg|avif)$',name,re.I):raise ValueError()
    return name

def dayof(value):
    if not isinstance(value,str) or not re.fullmatch(r'\d{4}-\d{2}-\d{2}(?:T\d{2}:\d{2}:\d{2}(?:\.\d+)?(?:Z|[+-]\d{2}:\d{2}))?',value):return
    try:
        t=datetime.fromisoformat(value.replace('Z','+00:00'))
        return (t.astimezone(timezone.utc) if t.tzinfo else t).date()
    except (ValueError,OverflowError):return

def versions(item,value,read):
    name=filename(value)
    path='File:'+quote(name,safe='()_-.,')
    url='https://commons.wikimedia.org/w/api.php?action=query&titles='+path+'&prop=imageinfo&iilimit=50&iiprop=timestamp%7Csha1&format=json'
    data=read(Request(url,headers={'User-Agent':'MingJianStudio/0.1 (educational image provenance; Python urllib)'}))
    pages=list(data['query']['pages'].values())
    if len(pages)!=1 or pages[0].get('ns')!=6:raise ValueError()
    page=pages[0]
    if 'missing' in page or not page.get('imageinfo'):raise LookupError()
    digest=item['photo']['info'].get('sha1')
    rows=[]
    for entry in page['imageinfo'][:50]:
        at=entry.get('timestamp')
        if not dayof(at):continue
        sha=entry.get('sha1','')
        valid=isinstance(sha,str) and re.fullmatch('[a-f0-9]{40}',sha)
        kind=('文件指纹匹配' if valid and sha==digest else
              '同名版本 · 指纹不同' if valid and digest else '同名版本 · 待核指纹')
        rows.append(dict(kind=kind,title=page['title'],url='https://commons.wikimedia.org/wiki/'+path+'#filehistory',
                         at=at,sha1=sha if valid else ''))
    if not rows:raise ValueError()
    return dict(provider='versions',rows=rows,truncated='continue' in data,checked=datetime.now(timezone.utc).isoformat(timespec='seconds'))

def timeline(item,claimed):
    p=item['photo']
    events={}
    def add(day,kind,title,url='',hashcode='',utc=''):
        if not day:return
        key=(str(day),kind,title,url,hashcode,utc)
        events[key]=dict(day=str(day),kind=kind,title=title,url=url,sha1=hashcode,utc=utc)
    add(claimed,'文字主张','所述拍摄日期')
    add(dayof(p['info'].get('date','')[:10].replace(':','-')),'文件自述','EXIF 拍摄日期，标签可修改')
    for log in p.get('web',[]):
        for r in log['rows']:
            exact=r['kind'] in ('同文件','文件指纹匹配')
            if not exact and log.get('provider')!='versions':continue
            day=dayof(r.get('at'))
            if day and day<=datetime.now(timezone.utc).date():
                utc=datetime.fromisoformat(r['at'].replace('Z','+00:00')).astimezone(timezone.utc).strftime('%H:%M:%S') if 'T' in r['at'] else ''
                add(day,'同指纹上传' if exact else r['kind'],r['title'],r.get('url',''),r.get('sha1',''),utc)
    return sorted(events.values(),key=lambda e:(e['day'],e['utc']))
