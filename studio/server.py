from reassess import prepare,deliberate
from origins import verify_candidate,assessment,historical,reverse
import json,os,sqlite3,threading,uuid,webbrowser,sys
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from provenance import trace
from auto_source import enrich
from engine import ROOT,run,search
from pathlib import Path
folder=Path(os.getenv('MJ_DATA',ROOT/'runtime'))
folder.mkdir(exist_ok=True,parents=True)
db=sqlite3.connect(folder/'sessions.db',check_same_thread=False)
db.execute('create table if not exists rounds(seq integer primary key,chat text,payload text,created text default current_timestamp)')
lock=threading.Lock()
port=int(os.getenv('MJ_PORT','18766'))
host='127.0.0.1:'+str(port)

running={}
progress_lock=threading.Lock()

def track(p,items):
    job=p.get('job')
    if not job:return run(p,items)
    if not isinstance(job,str) or len(job)>64:raise ValueError()
    with progress_lock:running[job]=(p.get('chat') or '',{})
    def record(name,state):
        with progress_lock:running[job][1][name]=state
    try:return run(p,items,record)
    finally:
        with progress_lock:running.pop(job,None)

def api(p):
    action=p['action']
    chat=p.get('chat') or uuid.uuid4().hex
    if action=='health':
        from health import checks
        return checks()
    if action=='list':
        return db.execute("select chat,substr(json_extract(payload,'$.raw'),1,40),last from rounds join (select min(seq) first,max(seq) last from rounds group by chat) on seq=first order by last desc").fetchall()
    if action=='delete':
        with db: db.execute('delete from rounds where chat=?',(chat,))
        return {}
    if action=='search':
        return [dict(id=i,status=s,title=t,body=b,url=u) for _,i,s,t,b,u,_ in search(p['text'][:500],browse=True)]
    items=[json.loads(r[0]) for r in db.execute('select payload from rounds where chat=? order by seq',(chat,))]
    if action=='repair':
        from repair import propose
        idx=p['index']
        if type(idx)!=int or not 0<=idx<len(items) or p['version']!=len(items):raise ValueError()
        base=items[idx]
        if base['kind']!='分析' or base['mode']!='营销自检':raise ValueError()
        plan=propose(base)
        text=p.get('text',plan['draft'])
        if not isinstance(text,str):raise ValueError()
        if not 1<=len(text.strip())<=3000 or len(text)>3000:return dict(plan=plan)
        trial=run(dict(kind='分析',mode=base['mode'],revision=idx,text=text),items)
        return dict(plan=plan,diff=trial['diff'],flags=trial['flags'],rules=trial['rules'],notes=trial['notes'])
    if action=='reassess':
        idx,pos=p['index'],p['pos']
        if type(idx)!=int or not 0<=idx<len(items) or p['version']!=len(items):raise ValueError()
        item=items[idx]
        logs=item.get('lookups',[])
        if type(pos)!=int or not 0<=pos<len(logs):raise ValueError()
        log=logs[pos]
        plan=prepare(item,log)
        if log.get('opinion'):return dict(plan=plan,opinion=log['opinion'])
        if p.get('confirmed') is not True:return dict(plan=plan)
        if p.get('key')!=plan['key'] or not plan['payload']['引文']:raise ValueError()
        try:opinion=deliberate(plan)
        except Exception:return {'error':'云端复核未完成或引用校验失败。保留本地比对，未自动重试。'}
        log.update(plan=plan,opinion=opinion)
        with db:
            db.execute('update rounds set payload=? where seq=(select seq from rounds where chat=? order by seq limit 1 offset ?)',(json.dumps(item,ensure_ascii=False),chat,idx))
        return dict(plan=plan,opinion=opinion)
    if action=='origin':
        idx=p['index']
        if type(idx) is not int or not 0<=idx<len(items) or p['version']!=len(items):raise ValueError()
        item=items[idx]
        if p['provider']=='verify':
            phot=item['photo']
            log,row=p['log'],p['row']
            if any(type(i)!=int or i<0 for i in (log,row)):raise ValueError()
            entry=phot['web'][log]['rows'][row]
            if entry['url']!=p['url']:raise ValueError()
            entry['verification']=verify_candidate(item,p['file'])
            phot['joint']=assessment(item)
            with db:
                db.execute('update rounds set payload=? where seq=(select seq from rounds where chat=? order by seq limit 1 offset ?)',(json.dumps(item,ensure_ascii=False),chat,idx))
            return dict(verification=entry['verification'],joint=phot['joint'])
        if p['provider']=='history':
            seq=db.execute('select seq from rounds where chat=? order by seq limit 1 offset ?',(chat,idx)).fetchone()[0]
            return dict(matches=historical(db,item,seq),vision=bool(os.getenv('GOOGLE_CLOUD_VISION_API_KEY')))
        if p.get('confirmed') is not True:raise ValueError()
        if p['provider']=='versions':
            from version_history import versions,filename
            from origins import read
            try:name=filename(p.get('filename'))
            except ValueError:return {'error':'请输入 Commons 文件页链接或公开图片文件名。'}
            try:result=versions(item,name,read)
            except LookupError:return {'error':'未查到公开文件版本，请检查文件名或跳转后的文件页。'}
            except Exception:return {'error':'未取得有效的文件历史记录，请稍后重试。'}
        else:
            try:
                result=reverse(item,p['provider'])
            except TimeoutError:
                return {'error':'查询超时，本次未得到可核验的结果。'}
            except LookupError as err:
                if isinstance(err,(KeyError,IndexError)):return {'error':'未收到有效匹配响应，请重试。'}
                return {'error':'需要配置 GOOGLE_CLOUD_VISION_API_KEY 并启用 Web Detection。你仍可使用公共图库指纹查询。'}
            except Exception:
                if p['provider']=='bailian':return {'error':'百炼未完成图搜图，请检查北京地域的密钥、模型权限及网络。本次没有采信模型自述。'}
                return {'error':'图片来源服务暂不可用，请检查网络和接口配置。'}
        phot=item['photo']
        phot.setdefault('web',[]).append(result)
        phot['joint']=assessment(item)
        with db:
            db.execute('update rounds set payload=? where seq=(select seq from rounds where chat=? order by seq limit 1 offset ?)',(json.dumps(item,ensure_ascii=False),chat,idx))
        return dict(result=result,joint=phot['joint'])
    if action=='lookup':
        idx=p['index']
        if type(idx) is not int or not 0<=idx<len(items) or p['version']!=len(items):raise ValueError()
        item=items[idx]
        logs=item.setdefault('lookups',[])
        if len(logs)!=p['count']:raise ValueError()
        claim=p.get('claim')
        if claim is not None:
            prefix=p.get('subject','')
            if not isinstance(prefix,str) or len(prefix)>48 or not isinstance(claim,str):raise ValueError()
            if claim not in [c['quote'].strip() for c in item.get('investigation',{}).get('claims',[])]:raise ValueError()
            if not claim or p['query']!=' '.join(filter(None,[prefix.strip(),claim])):raise ValueError()
            if any(log['query']==p['query'] and bool(log.get('official'))==(p.get('official') is True)
                   for turn in items[item.get('origin',idx):idx+1] for log in turn.get('lookups',[])):
                return {'error':'相同条件已有记录，已跳过。请刷新后查看。'}
        try: result=trace(p['query'],p.get('official') is True,p.get('counter') is True,p.get('adaptive') is True)
        except Exception:
            return {'error':'联网检索未完成，请检查 DeepSeek 密钥、额度及网络。原研判已保留。'}
        if claim is not None:result['claim']=claim
        result['plan']=prepare(item,result)
        logs.append(result)
        with db:
            db.execute('update rounds set payload=? where seq=(select seq from rounds where chat=? order by seq limit 1 offset ?)',(json.dumps(item,ensure_ascii=False),chat,idx))
        return dict(result=result)
    if action=='send':
        if len(items)!=p['version'] or len(p['text'])>3000 or p['kind'] not in ('分析','追问','补证') or not (p['text'].strip() or p.get('image')):raise ValueError()
        item=track(p,items)
        enrich(p,item,items)
        if item.get('photo'):item['photo']['joint']=assessment(item)
        with db: db.execute('insert into rounds(chat,payload) values (?,?)',(chat,json.dumps(item,ensure_ascii=False)))
        items.append(item)
    return dict(chat=chat,items=items)

class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        if self.command in ('GET','HEAD'):
            self.send_header('Cache-Control','no-store')
        super().end_headers()

    def __init__(self,*a,**kw):super().__init__(*a,directory=ROOT/'web',**kw)
    def list_directory(self,path): self.send_error(403)
    def do_POST(self):
        if self.headers.get('Host')!=host or self.headers.get('X-MJ')!='1' or self.path!='/api':return self.send_error(403)
        try:
            size=int(self.headers['Content-Length'])
            if not 0<size<24000000:raise ValueError()
            p=json.loads(self.rfile.read(size))
            if p.get('action')=='pdf':
                from report import pdf
                with lock: records=api(dict(action='open',chat=p['chat']))['items']
                if not records or len(records)!=p.get('version'):raise ValueError()
                data,code=pdf(records)
                self.send_response(200)
                self.send_header('Content-Type','application/pdf')
                self.send_header('Content-Disposition','attachment; filename="'+code+'.pdf"')
                self.send_header('Cache-Control','no-store')
                self.send_header('Content-Length',str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                return
            if p.get('action')=='pdfpage':
                import base64,subprocess
                try:
                    payload=base64.b64decode(p['content'],validate=True)
                    if not 0<len(payload)<=12*1024*1024:raise ValueError()
                    cmd=[sys.executable,'-X','utf8',str(ROOT/'pdf_page.py'),str(int(p['number']))]
                    result=json.loads(subprocess.run(cmd,input=payload,capture_output=True,timeout=20,check=True).stdout)
                except Exception:
                    result={'error':'无法读取此页，请检查页码、文件完整性和加密状态。'}
            elif p.get('action')=='warmNews':
                from engine import news
                news(None,None)
                result={'ready':True}
            elif p.get('action')=='progress':
                with progress_lock:
                    owner,steps=running.get(p.get('job'),(None,{}))
                    result=dict(steps) if owner==(p.get('chat') or '') else {}
            else:
                with lock: result=api(p)
            status=200
        except Exception as exc:
            print(type(exc).__name__,flush=True)
            status=400
            result={'error':'处理失败，请检查图片、模型环境或重新打开当前会话。'}
        raw=json.dumps(result,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

if __name__=='__main__':
    # Windows permits competing listeners with SO_REUSEADDR.
    if os.name=='nt': ThreadingHTTPServer.allow_reuse_address=False
    try: server=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    except OSError:
        if '--open' in sys.argv:
            import urllib.request
            if b'MingJian Studio' in urllib.request.urlopen('http://'+host,timeout=2).read():
                webbrowser.open('http://'+host)
                sys.exit()
        raise
    if os.getenv('MJ_IMAGE_WARMUP','1')!='0':
        from engine import warm_images
        threading.Thread(target=warm_images,daemon=True).start()
    if '--open' in sys.argv:webbrowser.open('http://'+host)
    server.serve_forever()

