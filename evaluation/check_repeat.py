import sys,csv,hashlib,io,time,statistics,json
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'studio'))
from PIL import Image
from repeated import locate

def test(img,n):
    edited=img.copy()
    w,h=img.size
    x,y=(w-80)//2,(h-80)//2
    x1,y1=w-n-7,h-n-9
    edited.paste(img.crop((x,y,x+80,y+80)).resize((n,n)),(x1,y1))
    buf=io.BytesIO()
    edited.save(buf,'JPEG',quality=85)
    result=locate(Image.open(buf).convert('RGB'))
    if not result:return 'miss'
    centers=[((a+c/2)*w,(b+d/2)*h) for a,b,c,d in result['regions']]
    for (a,b),(c,d) in (centers,centers[::-1]):
        if x<=a<x+80 and y<=b<y+80 and abs(c-x1-(a-x)*n/80)<5 and abs(d-y1-(b-y)*n/80)<5:return 'hit'
    return 'other'

if __name__=='__main__':
    rows=[]
    for r in csv.DictReader((ROOT/'checked_240.csv').open()):
        data=(Path(sys.argv[1])/(r['index']+'.img')).read_bytes()
        if hashlib.sha256(data).hexdigest()!=r['sha256']:raise ValueError()
        img=Image.open(io.BytesIO(data)).convert('RGB')
        img.thumbnail((1800,1800))
        t=time.perf_counter()
        original=locate(img)
        row=dict(index=r['index'],original=bool(original),ms=round(1000*(time.perf_counter()-t)))
        if min(img.size)>=256:
            for n in (80,100):row[str(n)]=test(img,n)
        rows.append(row)
    Path(sys.argv[2]).write_text(json.dumps(rows,indent=2))
    from collections import Counter
    print('original',sum(r['original'] for r in rows),'median ms',statistics.median(r['ms'] for r in rows))
    for n in ('80','100'):print(n,Counter(r.get(n) for r in rows))
