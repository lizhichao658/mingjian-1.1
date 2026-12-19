"""Recompute additional review counts from archived dual-version predictions."""
import csv,sys,hashlib,io,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'studio'))
from source_screen import cross_review,detect
from peer import probe
from PIL import Image

def replay(folder=None):
    seen=set()
    result={}
    verified=set()
    with Path(__file__).with_name('image_predictions.csv').open() as f:
        for r in csv.DictReader(f):
            if r['sha256'] in seen:raise ValueError('duplicate')
            seen.add(r['sha256'])
            split,label=r['split'],r['label']
            counts=result.setdefault(split,{}).setdefault(label,dict(n=0,baseline=0,additional=0,skipped=0))
            counts['n']+=1
            counts['baseline']+=r['current']=='True'
            if not r['tiny']:
                counts['skipped']+=1
                continue
            # The archived score is the smaller of the two PE outputs.
            v=float(r['tiny'])
            main=dict(matched=r['RAIW']=='True',binaryPasses=[r['binary']=='True']*2,state='')
            cross_review(main,dict(raw=v,jpeg=v,high=v>=.95))
            counts['additional']+=main['crossReview']
            key=(split,label,main['crossReview'])
            if folder and key not in verified and (main['crossReview'] or (label=='real' and r['binary']=='True')):
                data=(folder/(r['index']+'.img')).read_bytes()
                if hashlib.sha256(data).hexdigest()!=r['sha256']:raise ValueError('hash mismatch')
                img=Image.open(io.BytesIO(data)).convert('RGB')
                img.thumbnail((1800,1800))
                live=detect(img,[])
                cross_review(live,probe(img))
                if live['crossReview']!=main['crossReview']:raise ValueError('live mismatch')
                verified.add(key)
                print('verified',r['index'],key)
    if len(seen)!=240:raise ValueError('incomplete')
    return result

if __name__=='__main__':
    print(json.dumps(replay(Path(sys.argv[1]) if len(sys.argv)>1 else None),indent=2))
