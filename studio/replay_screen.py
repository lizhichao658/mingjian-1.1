"""Recheck disagreement samples. Reuse stored raw and JPEG75 predictions elsewhere."""
import csv,hashlib,sys
from pathlib import Path
from PIL import Image
from source_screen import refine,detect

def rows(name):
    with Path(__file__).with_name(name+'.csv').open() as f:return list(csv.DictReader(f))

def replay(folder):
    predictions=rows('source120')+rows('source_blind60')
    samples=rows('openfake60')+rows('openfake_holdout60')+rows('openfake_blind60')
    results=[]
    for s,r in zip(samples,predictions,strict=True):
        path=folder/(s['index']+'.img')
        if (s['index'],s['label'])!=(r['index'],r['label']) or hashlib.sha256(path.read_bytes()).hexdigest()!=s['sha256']:
            raise ValueError(path)
        with Image.open(path) as im:
            img=im.convert('RGB')
            img.thumbnail((1800,1800))
            retry=r['raw']!=r['jpeg75'] or min(img.size)<256
            out=detect(img,[]) if retry else refine(img,r['raw'],r['jpeg75'])
        if out['matched']!=(r['stable']=='True'):raise ValueError('Baseline changed')
        results.append([s['index'],s['label'],out['level'],'replayed' if retry else 'cached'])
    with (folder/'screen-regression.csv').open('w',newline='') as f:
        writer=csv.writer(f)
        writer.writerow(['index','label','level','mode'])
        writer.writerows(results)
    from collections import Counter
    print(Counter((r[1],r[2]) for r in results))

if __name__=='__main__':replay(Path(sys.argv[1]))
