"""Frozen before the 60-image check. Skips count as non-alerts, not evidence of authenticity."""
import sys,json,statistics,math
from pathlib import Path
def scores(r):
    tiny=r['tiny'] or 0
    net=r['resnet'] or 0
    stable=r['raiw']=='stable'
    base=stable or tiny>=.95
    return {'binary':r['binary'],'binary_union':base or r['binary'],'RAIW':stable,'Tiny95':tiny>=.95,'ResNet95':net>=.95,
            'current':base,'Tiny94_union':stable or tiny>=.94,
            'ResNet95_union':base or net>=.95,'compression_review':r['raiw']=='compression' and not base}

def summary(rows):
    out={}
    for label in ('fake','real'):
        cases=[r for r in rows if r['label']==label]
        out[label]=dict(n=len(cases),skipped=sum(r['tiny'] is None for r in cases),
            **{k:sum(scores(r)[k] for r in cases) for k in scores(rows[0])})
    for model in ('tiny','resnet','raiw'):
        times=sorted(r[model+'_ms'] for r in rows[1:] if r[model]!=None)
        out[model+'_ms']={'median':round(statistics.median(times),1),'p95':times[math.ceil(.95*len(times))-1]}
    return out

if __name__=='__main__':
    report={}
    seen=set()
    fusion=[json.loads(s) for s in Path(sys.argv[4]).read_text().splitlines()]
    if len(fusion)!=240:raise ValueError('incomplete binary check')
    by_hash={r['sha256']:r for r in fusion}
    for path,n in zip(sys.argv[1:3],[180,60],strict=True):
        rows=[json.loads(s) for s in Path(path).read_text().splitlines()]
        if len(rows)!=n:raise ValueError('missing predictions')
        for row in rows:
            if row['sha256'] in seen or row['label'] not in ('real','fake'):raise ValueError('bad data')
            result=by_hash[row['sha256']]
            if (row['label'],row['index'])!=(result['label'],result['index']):raise ValueError('metadata drift')
            row['binary']=result['binary']
            seen.add(row['sha256'])
        report[str(n)]=summary(rows)
    report['weights_MB']=dict(raiw=64.3,tiny=12.5,resnet=98.45)
    report['eligible']=[k for k in ('binary_union','ResNet95_union','Tiny94_union')
        if report['60']['fake'][k]>report['60']['fake']['current']
        and all(report[n]['real'][k]==report[n]['real']['current'] for n in ('180','60'))]
    print(json.dumps(report,indent=2))
    Path(sys.argv[3]).write_text(json.dumps(report,indent=2),encoding='utf8')
