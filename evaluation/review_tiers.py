"""Offline, retrospective replay only. No new predictions or independent holdout."""
import csv,sys,json
from collections import Counter,defaultdict
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'studio'))
from source_screen import cross_review

def replay():
    counts=defaultdict(Counter)
    seen=set()
    for name in ['image_predictions.csv','checked_240.csv']:
        with (ROOT/name).open(encoding='utf-8-sig') as f:
            for r in csv.DictReader(f):
                if r['sha256'] in seen:raise ValueError('duplicate')
                seen.add(r['sha256'])
                group=counts[r.get('split','240-299')+' '+r['label']]
                group['n']+=1
                if not r['tiny']:
                    group['skipped']+=1
                    continue
                baseline=r.get('current',r.get('baseline'))=='True'
                v=float(r['tiny'])
                main=dict(matched=baseline,state='',binaryPasses=[r['binary']=='True']*2)
                cross_review(main,dict(high=v>=.95,raw=v,jpeg=v))
                group['existing']+=int(baseline or main['crossReview'])
                group['weak_only']+=int(main['weakReview'])
    return counts

if __name__=='__main__':
    print(json.dumps(replay(),indent=2))
