"""Offline by default. Live mode uses only the fixed public/synthetic prompts."""
import argparse,sys,time,json
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path('studio').resolve()))
import engine,auto_source,provenance,council

CASES=[
 ('深中通道于2024年6月30日正式通车试运营','支持'),
 ('杭州第19届亚运会于2023年9月25日开幕','冲突'),
 ('星澜镇青岚纸舟馆于2024年8月6日接待了七百名游客','不足'),
 ('深中通道于2023年6月30日首次通车试运营','冲突')]

def test_one(query,expected,log):
    started=time.monotonic()
    timings={}
    errors={}
    def emit(record):
        if log:print(json.dumps(record,ensure_ascii=False),file=log,flush=True)
    def invoke(stage,fn,*args):
        if stage in timings:raise ValueError('duplicate')
        ts=time.monotonic()
        timings[stage]=None
        emit(dict(attempt=stage,query=query))
        try:return fn(*args)
        except Exception as exc:
            errors[stage]=council.failure_reason(exc)
            raise
        finally:timings[stage]=round(time.monotonic()-ts,3)
    orig=council.call
    web=provenance.search_web
    def quick(role,prompt,data,images=()):
        if role!='快核' or images or data['原文']!=query:raise ValueError('outside scope')
        return invoke(role,orig if log else lambda *a:dict(status='待核实',reason='模拟'),role,prompt,data)
    def search(text):
        if text!=query:raise ValueError('unexpected query')
        return invoke('搜索',web if log else lambda q:[dict(url='https://example.org',content=q)],text)
    def compare(role,prompt,data):
        if role!='溯源' or data['待核实说法']!=query:raise ValueError('outside scope')
        return invoke(role,orig if log else lambda *a:dict(checks=[]),role,prompt,data)
    req=dict(kind='分析',mode='综合研判',text=query,smart=True,cloud=True,autoSource=True)
    with patch.object(council,'call',quick),patch.object(provenance,'search_web',search),patch.object(provenance,'call',compare):
        item=engine.run(req,[])
        auto_source.enrich(req,item,[])
    result=(item.get('lookups') or [{}])[0]
    rows=[{k:r.get(k) for k in ('host','state','url','date','quote','reason')} for r in result.get('rows',[])]
    summary=dict(query=query,expected=expected,quick=item.get('models',{}).get('快核'),elapsed=round(time.monotonic()-started,3),
                 timings=timings,errors=errors,hint=item.get('sourceHint'),notes=item['notes'],summary=result.get('summary'),note=result.get('note'),rows=rows)
    emit(summary)
    print(query,summary['quick'],summary['elapsed'],timings,errors,summary['hint'],summary['summary'],[(r['host'],r['state'],r['quote']) for r in rows],flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--live-log',type=Path)
    p.add_argument('--limit',type=int,choices=[2,4],default=4)
    a=p.parse_args()
    log=a.live_log.open('x',encoding='utf8') if a.live_log else None
    for case in CASES[:a.limit]:test_one(*case,log)
    if log:log.close()
