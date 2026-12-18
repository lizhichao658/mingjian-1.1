"""Persist predictions and timings only, never image bytes or signed dataset URLs."""
import csv,sys,json
from pathlib import Path
from compare_models import scores
def export(first,second,other,output):
    def read(path):
        return [json.loads(line) for line in Path(path).read_text().splitlines()]
    models=read(first)+read(second)
    binary=read(other)
    if len(models)!=240 or len(binary)!=240:raise ValueError('missing samples')
    rows=[]
    for i,(r,b) in enumerate(zip(models,binary,strict=True)):
        if r['index']!=str(i) or any(r[k]!=b[k] for k in ('index','label','sha256')):raise ValueError('mismatch')
        r['binary']=b['binary']
        row={'split':'dev' if i<180 else 'check',**r,**scores(r)}
        row={('source_level' if k=='raiw' else k):v for k,v in row.items()}
        rows.append(row)
    with Path(output).open('x',encoding='utf8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
if __name__=='__main__':export(*sys.argv[1:])
