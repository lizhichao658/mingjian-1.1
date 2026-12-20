"""Replay synthetic cases 7/8. Offline unless --live-log explicitly provided."""
import argparse,io,json,sys,time
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path('studio').resolve()))
import engine,council

def replay(row,log):
    original=council.call
    models=row['models']
    attempts=[]
    def request(role,prompt,data,images=()):
        if role in ('拆解','质疑'):
            return dict(models[role])
        if role!='复核' or images or attempts or data['原文'].strip()!=row['text']:
            raise ValueError('outside fixed evaluation')
        attempts.append(role)
        if not log:
            def respond(req,timeout):
                body=json.loads(req.data)
                assert body['model']==council.ROUTES['复核'][1] and body['enable_thinking'] is False
                assert body['response_format']=={'type':'json_object'}
                review=dict(id='Q1',quote=models['拆解']['quote'],decision='需要核查',
                            assessment='模拟复核',question='请提供对照资料',refs=[])
                content=json.dumps(dict(reviews=[review]),ensure_ascii=False)
                message=dict(choices=[dict(message=dict(content=content),finish_reason='stop')])
                return io.BytesIO(json.dumps(message).encode())
            with patch.object(council,'credential',return_value='offline'),patch.object(council.http,'build_opener') as opener:
                opener.return_value.open.side_effect=respond
                return original(role,prompt,data)
        print(json.dumps(dict(case=row['case'],attempt=role),ensure_ascii=False),file=log,flush=True)
        return original(role,prompt,data)
    t=time.monotonic()
    with patch.object(council,'call',request):
        d=engine.run(dict(kind='分析',mode='综合研判',cloud=True,text=row['text']),[])
    r=d['reviews'][0]
    out=dict(case=row['case'],live=bool(log),elapsed=round(time.monotonic()-t,2),
             judge=r.get('judge'),issues=r['issues'],notes=d['notes'],state=(r.get('signal') or {}).get('state'))
    print(out,flush=True)
    if log:print(json.dumps(out,ensure_ascii=False),file=log,flush=True)
    assert attempts==['复核']
    if not log:assert out['judge']['decision']=='保留' and not out['issues'] and not out['notes']

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--live-log',type=Path)
    parser.add_argument('--case',type=int,choices=[7,8])
    args=parser.parse_args()
    rows=[json.loads(line) for line in Path(__file__).with_name('smart-live-01.jsonl').read_text('utf8').splitlines()]
    rows=[r for r in rows if r['case'] in (7,8) and 'models' in r]
    assert [r['case'] for r in rows]==[7,8]
    log=args.live_log.open('x',encoding='utf8') if args.live_log else None
    for row in rows:
        if not args.case or row['case']==args.case:replay(row,log)
    if log:log.close()
