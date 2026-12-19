"""Two isolated fictional ads. No API access without explicit --paid. No retries."""
import argparse,json,sys,time,threading,copy
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'studio'))
import council,engine
CASES=[
    ('参加云帆公考面试培训，签约保过。两名学员成功上岸，所以所有学员都能考上。一位面试考官来听过课，因此本班由考试机构指定。',
     ['签约保过','所有学员','考试机构指定'],[]),
    ('青禾蜂蜜能防癌抗癌。五位顾客喝过都说睡得好，可见蜂蜜能改善所有人的睡眠。本批净含量为五百克，开封后请盖紧瓶盖。',
     ['防癌抗癌','所有人的睡眠'],['净含量','盖紧瓶盖'])]
ROLES=('拆解','质疑','复核')

def check(item,targets,controls):
    matches=[r['matchedText'] for r in item.get('rules',[])]
    def overlaps(term):
        return [m for m in matches if term in m or (len(m)>=2 and m in term)]
    rows=item.get('reviews',[])
    kept=[r for r in rows if r.get('signal') and r['signal']['state']=='待核实']
    return dict(rule_overlaps={t:overlaps(t) for t in targets+controls},
        count=len(rows),complete=sum(bool(r['critic'] and r['judge'] and r['judge'].get('decision')) for r in rows),
        targets={t:any(t in r['source']['quote'] for r in kept) for t in targets},
        controls=[t for t in controls if any(t in r['source']['quote'] for r in kept)],
        references=[[c['id'] for c in r['cards'] if c.get('used')] for r in rows])

def run(out,paid=False,replay=None):
    api=council.call
    used=set()
    lock=threading.Lock()
    report=dict(mode='live' if paid else 'replay' if replay else 'offline',calls=0,cases=[])
    with out.open('x',encoding='utf8') as f:
        def save():
            f.seek(0)
            json.dump(report,f,ensure_ascii=False,indent=2)
            f.truncate()
            f.flush()
        for i,(text,targets,controls) in enumerate(CASES):
            case=dict(text=text,responses={},attempts=[])
            report['cases'].append(case)
            def limited(role,prompt,data,images=()):
                if replay:
                    if replay['cases'][i]['text']!=text:raise ValueError()
                    return copy.deepcopy(replay['cases'][i]['responses'][role])
                with lock:
                    if not paid or images or role not in ROLES or (i,role) in used or len(used)>=6 or data['原文'].strip()!=text or data['补证']:
                        raise ValueError()
                    used.add((i,role))
                    case['attempts'].append(council.ROUTES[role][1])
                    report['calls']=len(used)
                    save()
                try:response=api(role,prompt,data,images)
                except Exception as err:
                    case.setdefault('errors',{})[role]=type(err).__name__
                    raise
                case['responses'][role]=copy.deepcopy(response)
                return response
            start=time.perf_counter()
            with patch.object(council,'call',limited):
                item=engine.run(dict(kind='分析',mode='营销自检',text=text,cloud=bool(paid or replay)),[])
            case.update(item=item,summary=check(item,targets,controls),elapsed=round(time.perf_counter()-start,3))
            save()
            print(i,case['summary'],case.get('errors'),case['elapsed'],flush=True)
            if paid and not case['responses']:break
    return report

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('output',type=Path)
    opt=parser.add_mutually_exclusive_group()
    opt.add_argument('--paid',action='store_true')
    opt.add_argument('--replay',type=Path)
    args=parser.parse_args()
    run(args.output,args.paid,json.loads(args.replay.read_text(encoding='utf8')) if args.replay else None)
