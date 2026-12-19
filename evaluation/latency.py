import os,sys,time,tempfile,json,base64,threading,http.client
from pathlib import Path
if len(sys.argv)<2 or Path(sys.argv[1]).exists():raise SystemExit('Specify a new output file')
clock=time.perf_counter
sys.path.insert(0,str(Path('studio').resolve()))
with tempfile.TemporaryDirectory() as tmp:
 os.environ.update(MJ_DATA=tmp,MJ_PORT='18789')
 t=clock()
 import server as s
 s.Handler.log_message=lambda *a:None
 httpd=s.ThreadingHTTPServer(('127.0.0.1',s.port),s.Handler)
 threading.Thread(target=httpd.serve_forever,daemon=True).start()
 def call(**p):
  c=http.client.HTTPConnection(s.host,timeout=120)
  c.request('POST','/api',json.dumps(p).encode(),{'X-MJ':'1'})
  r=c.getresponse()
  data=r.read()
  assert r.status==200,(r.status,data[:130])
  c.close()
  return json.loads(data) if p['action']!='pdf' else len(data)
 def image(name):return 'data:image/png;base64,'+base64.b64encode(Path('studio/web/'+name+'.png').read_bytes()).decode()
 results={}
 def bench(name,count,**args):
  records=results[name]=[]
  for i in range(count):
   t=clock()
   v=call(**args)
   elapsed=round(clock()-t,3)
   steps=v['items'][-1]['trace'] if args['action']=='send' else []
   records.append(dict(seconds=elapsed,steps=steps))
   assert all(a['ok'] for a in steps)
  print(name,[r['seconds'] for r in records],[(a['name'],a['ms']) for a in sorted(steps,key=lambda x:-x['ms'])[:5]],flush=True)
  return v
 try:
  call(action='list')
  results['service_ready']=round(clock()-t,3)
  print('service ready',results['service_ready'],flush=True)
  if '--warm' in sys.argv:
   from engine import warm_images
   warm_images()
  results['ready_for_benchmark']=round(clock()-t,3)
  print('ready for benchmark',results['ready_for_benchmark'],flush=True)
  text=dict(action='send',version=0,kind='分析',mode='营销自检',text='青岚茶社连续三年全国销量第一，限时特价129元。',cloud=False)
  v=bench('text',6,**text)
  bench('follow',1,**dict(text,kind='追问',text='还缺什么？',chat=v['chat'],version=1))
  bench('search',5,action='search',text='销量排名')
  poster=bench('poster',4,**text,image=image('tea'))
  pair=bench('pair',3,**text,image=image('price169'),reference=image('price129'))
  bench('repeat',1,**dict(text,chat=poster['chat'],version=1,image=image('tea'),text='本店特价139元'))
  import hashlib
  for a in (poster,pair):
   d=a['items'][0]
   digest=hashlib.sha256(json.dumps([d[k] for k in ('boxes','photo','flags','rules','answer')],sort_keys=True).encode()).hexdigest()
   results['poster_digest' if a is poster else 'pair_digest']=digest
   print('digest',digest,flush=True)
 finally:
  with Path(sys.argv[1]).open('x',encoding='utf8') as out:json.dump(results,out,ensure_ascii=False,indent=2)
  httpd.shutdown()
  s.db.close()
