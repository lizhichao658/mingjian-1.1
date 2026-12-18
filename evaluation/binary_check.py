"""Use native independent synthetic output plus source labels, with no extra forward pass."""
import os
os.environ['OPENBLAS_NUM_THREADS']='1'
os.environ['OMP_NUM_THREADS']='2'
from image_models import ROOT,read,Path,sys,Image,io,json,hashlib
from source_screen import runtime,MODEL
def evaluate(task):
    folder,r=task
    data=(folder/(r['index']+'.img')).read_bytes()
    if hashlib.sha256(data).hexdigest()!=r['sha256']:raise ValueError()
    img=Image.open(io.BytesIO(data)).convert('RGB')
    img.thumbnail((1800,1800))
    result=dict(index=r['index'],sha256=r['sha256'],label=r['label'],binary=False)
    if min(img.size)<256:return result
    buf=io.BytesIO()
    img.save(buf,'JPEG',quality=75)
    pair=[runtime().classify_source(im,weights_path=MODEL) for im in [img,Image.open(buf)]]
    result.update(binary=all(x.synthetic_detected and x.reason!='feature_unavailable' for x in pair),
                  raw=pair[0].synthetic_probability,jpeg=pair[1].synthetic_probability)
    return result

if __name__=='__main__':
    from concurrent.futures import ProcessPoolExecutor
    folder=Path(sys.argv[1])
    old=sum((read(ROOT/(s+'.csv')) for s in ('openfake60','openfake_holdout60','openfake_blind60')),[])
    with Path(sys.argv[2]).open('x') as f, ProcessPoolExecutor(max_workers=3) as pool:
        for i,row in enumerate(pool.map(evaluate,[(folder,r) for r in old+read(folder/'fresh180.csv')])):
            print(json.dumps(row),file=f,flush=True)
            if i%40==39:print(i+1,flush=True)
