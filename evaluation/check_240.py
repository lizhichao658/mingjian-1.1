"""Frozen cross-review rule, OpenFake core test rows 240–299."""
import csv,sys,io,hashlib,os
from pathlib import Path
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='2'
from concurrent.futures import ProcessPoolExecutor
from PIL import Image
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'studio'))
from source_screen import detect,cross_review
from peer import probe

def run(pair):
    folder,row=pair
    data=(folder/(row['index']+'.img')).read_bytes()
    if hashlib.sha256(data).hexdigest()!=row['sha256']:raise ValueError('digest')
    img=Image.open(io.BytesIO(data)).convert('RGB')
    img.thumbnail((1800,1800))
    main=detect(img,[])
    peer=probe(img)
    cross_review(main,peer)
    return dict(**row,skipped=not peer,baseline=bool(main['matched'] or (peer and peer['high'])),
        extra=main.get('crossReview',False),level=main['level'],binary=main.get('binaryPasses')==[True,True],
        tiny=min(peer['raw'],peer['jpeg']) if peer else None)

if __name__=='__main__':
    folder=Path(sys.argv[1])
    def read(p):
        with p.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))
    rows=read(ROOT/'openfake_240_299.csv')
    old=read(ROOT/'image_predictions.csv')
    if [int(r['index']) for r in rows]!=list(range(240,300)) or len({r['sha256'] for r in old+rows})!=300:raise ValueError('duplicate or missing')
    if any(r['label'] not in ('real','fake') for r in rows):raise ValueError('label')
    with Path(sys.argv[2]).open('x',newline='') as f,ProcessPoolExecutor(2) as pool:
        for i,r in enumerate(pool.map(run,[(folder,r) for r in rows])):
            if not i:
                w=csv.DictWriter(f,fieldnames=list(r))
                w.writeheader()
            w.writerow(r)
            f.flush()
