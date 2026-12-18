"""Offline by default. Cloud pilot is limited to three fixed fictional pairs."""
import argparse, hashlib, json, re, sys, time, threading, sqlite3
from pathlib import Path
from unittest.mock import patch
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT/'studio'))
import council,engine
from external_eval import CASES
DIGEST='f81a4ab4e7aecc58b292087ef55a72181fbc2f9543f486a879bfac6aaa61cb82'
PILOT={6,11,29}
def samples():
    raw=(HERE/'pairs.txt').read_text(encoding='utf8')
    if hashlib.sha256(raw.encode()).hexdigest()!=DIGEST:raise ValueError('样本内容有变动')
    rows={}
    for i,line in enumerate(raw.splitlines(),1):
        category,pos,neg=line.split('|')
        for text,label in [(pos,category),(neg,'无')]:
            k=hashlib.sha256(text.encode()).hexdigest()[:12]
            rows[k]=(i,text,label,category)
    if len(rows)!=100:raise ValueError('样本数异常')
    return rows

def audit(rows):
    norm=lambda s:re.sub(r'[\W_]','',s).lower()
    prev=[t for _,t in CASES]
    bench=ROOT.parent/'MingJian-Bench-v0.3'/'inputs'
    for f in ['text','public']:
        prev.extend(json.loads(l)['text'] for l in (bench/(f+'.jsonl')).read_text(encoding='utf8').splitlines())
    with sqlite3.connect((ROOT/'studio/resources/knowledge.db').as_uri()+'?mode=ro',uri=True) as db:
        prev.extend(x[0] for x in db.execute('select body from cards'))
    clean=[norm(r[1]) for r in rows.values()]
    if len(set(clean))!=100 or any(a in norm(b) for a in clean for b in prev):
        raise ValueError('发现重合文本')
    return len(prev)

class Budget:
    def __init__(self,api):
        self.api=api
        self.lock=threading.Lock()
        self.used=set()
    def bind(self,key):
        def limited(role,prompt,data,images=()):
            with self.lock:
                if images or role not in ('拆解','质疑','复核') or (key,role) in self.used or len(self.used)>=18:
                    raise ValueError('超过联测范围')
                self.used.add((key,role))
            return self.api(role,prompt,data,images)
        return limited

def measure(text,cloud):
    start=time.perf_counter()
    item=engine.run(dict(kind='分析',mode='营销自检',text=text,cloud=cloud),[])
    if not any(t['name']=='言合规则' and t['ok'] for t in item['trace']):raise RuntimeError('规则未执行')
    models=item.get('models',{})
    sem=item.get('semantic',{})
    local=bool(item['rules'] or item['flags'])
    pick=models.get('拆解',{}).get('signal')
    complete=bool(pick and '复核' in models and
        (pick=='无' or (models['复核'].get('decision') and '质疑' in models)))
    return dict(local=local,relations=[r['categoryName'] for r in item['rules'] if r['entryId'].startswith('MJ-REL-')],words=[r['matchedText'] for r in item['rules']],flags=item['flags'],
        seconds=round(time.perf_counter()-start,2),models=models,notes=item['notes'],
        state=sem.get('state'),signal=pick,complete=complete if cloud else None,
        combined=local or sem.get('state')=='待核实')

def score(details):
    def group(rows):
        return dict(positive=sum(r['label']!='无' for r in rows),negative=sum(r['label']=='无' for r in rows),
            hits=sum(r['label']!='无' and r['combined'] for r in rows),
            false_alarms=sum(r['label']=='无' and r['combined'] for r in rows),
            category_hits=sum(r['label']!='无' and (r['label'] in r.get('relations',[]) or (r['state']=='待核实' and r['label']==r['signal'])) for r in rows),
            local_hits=sum(r['label']!='无' and r['local'] for r in rows),
            local_false=sum(r['label']=='无' and r['local'] for r in rows))
    return {k:group([r for r in details if k=='全部' or r['group']==k]) for k in ['全部']+sorted({r['group'] for r in details})}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--paid-pilot',action='store_true')
    p.add_argument('output',type=Path)
    args=p.parse_args()
    cloud=args.paid_pilot
    rows=samples()
    old=audit(rows)
    budget=Budget(council.call)
    report=dict(sha256=DIGEST,compared=old,cloud=cloud,details=[])
    def blocked(*args):raise AssertionError('offline')
    with args.output.open('x',encoding='utf8') as f:
        for key,(i,text,label,category) in sorted(rows.items()):
            if cloud and i not in PILOT:continue
            with patch.object(council,'call',budget.bind(key) if cloud else blocked):
                result=measure(text,cloud)
            report['details'].append(dict(id=key,pair=i,text=text,label=label,group=category,**result))
            report.update(calls=len(budget.used),scores=score(report['details']))
            f.seek(0)
            json.dump(report,f,ensure_ascii=False,indent=2)
            f.truncate()
            f.flush()
            if cloud:print(i,label,result['signal'],result['state'],len(budget.used),flush=True)
            if cloud and not result['models']:break
    print(report['scores'])
if __name__=='__main__':main()
