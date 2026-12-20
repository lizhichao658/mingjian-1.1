"""Fixed synthetic cases. Dry run by default. Use a fresh log per authorized live run."""
import sys,json,time,threading,argparse
from pathlib import Path
sys.path.insert(0,str(Path('studio').resolve()))
import council,engine

CASES=[
 ('鲸鱼是用鳃呼吸的','可能有误'),
 ('鲸鱼用肺呼吸','符合常识'),
 ('同一时刻这个盒子里既有球又没有球','语义矛盾'),
 ('正方形的四条边一样长','符合常识'),
 ('一公斤铁比一公斤棉花重','可能有误'),
 ('海棠镇的星舟书店昨天卖出了三百本书','待核实'),
 ('星舟清洁布只在三块玻璃上测试过。因此它能清洁所有材质且不会留下划痕。','样本外推'),
 ('青禾茶铺上周换了门牌，同期举办了半价活动。客流比前一周增加了两成，所以增长完全是换门牌带来的。','因果跳跃')]

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--live-log',type=Path)
    args=parser.parse_args()
    log=args.live_log.open('x',encoding='utf8') if args.live_log else None
    original=council.call
    lock=threading.Lock()
    def write(row):
        if log:
            print(json.dumps(row,ensure_ascii=False),file=log,flush=True)
    def bounded(role,instruction,materials,images=()):
        with lock:
            if images or role not in allowed or role in calls:
                raise ValueError('out of scope')
            calls.append(role)
            write(dict(case=i,attempt=role))
        if not log:raise RuntimeError('dry run')
        return original(role,instruction,materials)
    council.call=bounded
    if not log:engine.local.ask=lambda q:'dry run'
    for i,(text,expected) in enumerate(CASES,1):
        allowed=['快核'] if i<=6 else ['拆解','质疑','复核']
        calls=[]
        t=time.monotonic()
        d=engine.run(dict(kind='分析',text=text,mode='综合研判',smart=True,cloud=True),[])
        row=dict(case=i,text=text,expected=expected,calls=calls,elapsed=round(time.monotonic()-t,2),
                 models=d.get('models'),notes=d['notes'],answer=d['answer'],fact=bool(d.get('fact')),
                 cards=[c['id'] for c in d['cards']],trace=d['trace'])
        write(row)
        print(i,calls,row['elapsed'],row['fact'],row['cards'],row['answer'][:210] if log else '',flush=True)
    if log:log.close()

if __name__=='__main__':main()
