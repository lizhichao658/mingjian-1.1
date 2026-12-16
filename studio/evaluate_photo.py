"""Independent public benchmark subset. Only metrics and hashes are shareable here."""
import sys,io,json,time,hashlib,csv,urllib.request as u
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from PIL import Image
ROOT=Path(__file__).resolve().parent
cache=Path(sys.argv[1])
cache.mkdir(exist_ok=True,parents=True)
offset=120 if '--blind' in sys.argv else (60 if '--holdout' in sys.argv else 0)
manifest=cache/(f'rows{offset}.json' if offset else 'rows.json')
if not manifest.exists():
    manifest.write_bytes(u.urlopen('https://datasets-server.huggingface.co/rows?dataset=ComplexDataLab%2FOpenFake&config=core&split=test&offset='+str(offset)+'&length=60',timeout=45).read())
rows=json.loads(manifest.read_bytes())['rows']
def fetch(x):
    file=cache/(str(x['row_idx'])+'.img')
    for attempt in range(3):
        try:
            if not file.exists():
                data=u.urlopen(x['row']['image']['src'],timeout=25).read()
                Image.open(io.BytesIO(data)).verify()
                file.write_bytes(data)
            return file
        except Exception as e:
            if attempt==2:print(x['row_idx'],type(e).__name__,getattr(e,'code',''),flush=True)
with ThreadPoolExecutor(7) as pool:files=list(pool.map(fetch,rows))
print('downloaded',sum(bool(f) for f in files),flush=True)
if '--blind' in sys.argv:
    if not all(files):sys.exit('missing rows')
    with (cache/'blind-input.csv').open('w',newline='') as f:
        w=csv.writer(f);w.writerow(['index','label','sha256'])
        for x,file in zip(rows,files):w.writerow([x['row_idx'],x['row']['label'],hashlib.sha256(file.read_bytes()).hexdigest()])
    sys.exit()
if '--fetch' in sys.argv:sys.exit()
from detector import tiny_score,resnet_score
score=resnet_score if '--resnet' in sys.argv else tiny_score
out=[]
for x,file in zip(rows,files):
    if not file:continue
    img=Image.open(file).convert('RGB')
    img.thumbnail((1800,1800))
    s=score(img)
    buf=io.BytesIO()
    img.save(buf,'JPEG',quality=75)
    out.append([x['row_idx'],x['row']['label'],hashlib.sha256(file.read_bytes()).hexdigest(),s,score(Image.open(buf))])
with (cache/('resnet.csv' if '--resnet' in sys.argv else ('holdout.csv' if offset else 'pe.csv'))).open('w',newline='',encoding='utf8') as f:
    w=csv.writer(f);w.writerow(['index','label','sha256','raw','jpeg75']);w.writerows(out)
for k in (3,4):
    for label in ['fake','real']:
        group=[r[k] for r in out if r[1]==label]
        print(k,label,len(group),'high',sum(s>=.8 for s in group),'low',sum(s<=.2 for s in group),'positive',sum(s>=.5 for s in group))
