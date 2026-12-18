"""Run on local, hash-checked public evaluation images. Does not transmit images."""
import sys,io,csv,hashlib,time,json,statistics
from pathlib import Path
from PIL import Image
ROOT=Path(__file__).resolve().parents[1]/'studio'
sys.path.insert(0,str(ROOT))
from detector import resnet_score,tiny_score
from source_screen import detect

def image_score(img,fn):
    buf=io.BytesIO()
    img.save(buf,'JPEG',quality=75)
    with Image.open(buf) as jpeg:return min(fn(img),fn(jpeg))

def read(path):
    with path.open(encoding='utf-8-sig') as f:return list(csv.DictReader(f))

def run(folder,output,fresh=False):
    old=sum((read(ROOT/(s+'.csv')) for s in ('openfake60','openfake_holdout60','openfake_blind60')),[])
    rows=read(folder/'fresh180.csv') if fresh else old
    seen={r['sha256'] for r in old} if fresh else set()
    if len(rows)!=(60 if fresh else 180):raise ValueError('incomplete')
    with output.open('x',encoding='utf8') as out:
        for n,r in enumerate(rows):
            data=(folder/(r['index']+'.img')).read_bytes()
            sha=hashlib.sha256(data).hexdigest()
            if sha!=r['sha256'] or sha in seen:raise ValueError('duplicate or corrupt '+r['index'])
            seen.add(sha)
            img=Image.open(io.BytesIO(data)).convert('RGB')
            img.thumbnail((1800,1800))
            row=dict(index=r['index'],label=r['label'],sha256=sha)
            for key,fn in [('resnet',resnet_score),('tiny',tiny_score),('raiw',None)]:
                t=time.perf_counter()
                row[key]=None if min(img.size)<256 else (image_score(img,fn) if fn else detect(img,[])['level'])
                row[key+'_ms']=round(1000*(time.perf_counter()-t),2)
            print(json.dumps(row),file=out,flush=True)
            if (n+1)%20==0:print(n+1,flush=True)
if __name__=='__main__':run(Path(sys.argv[1]),Path(sys.argv[2]),'--fresh' in sys.argv)
