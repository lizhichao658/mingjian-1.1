from pathlib import Path
import sys,hashlib,csv,io
from PIL import Image
from detector import tiny_score

def probe(img):
    if min(img.size)<256:return None
    raw=tiny_score(img)
    buf=io.BytesIO()
    img.save(buf,'JPEG',quality=75)
    with Image.open(buf) as other:jpeg=tiny_score(other)
    return dict(model='PE Tiny',raw=raw,jpeg=jpeg,high=min(raw,jpeg)>=.95)

def benchmark(folder):
    rows=[]
    for name in ('openfake60','openfake_holdout60','openfake_blind60'):
        with Path(__file__).with_name(name+'.csv').open() as f:
            for sample in csv.DictReader(f):
                path=folder/(sample['index']+'.img')
                if hashlib.sha256(path.read_bytes()).hexdigest()!=sample['sha256']:raise ValueError(path)
                with Image.open(path) as im:
                    img=im.convert('RGB')
                    img.thumbnail((1800,1800))
                    data=probe(img)
                rows.append(dict(index=sample['index'],label=sample['label'],**(data or {})))
    with (folder/'peer.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['index','label','model','raw','jpeg','high'])
        writer.writeheader();writer.writerows(rows)
    from collections import Counter
    print(Counter((r['label'],r.get('high')) for r in rows))

if __name__=='__main__':benchmark(Path(sys.argv[1]))
