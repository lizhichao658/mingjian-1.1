import hashlib,sys,base64,io,csv,time,statistics
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parent/'studio'))
from PIL import Image
import photo,numpy as np
times=[];original=[];hits=[];diff=[]
for r in csv.DictReader((ROOT/'checked_240.csv').open()):
 data=(Path(sys.argv[1])/(r['index']+'.img')).read_bytes()
 if hashlib.sha256(data).hexdigest()!=r["sha256"]:raise ValueError("digest")
 img=Image.open(io.BytesIO(data)).convert('RGB')
 img.thumbnail((1800,1800))
 app,_=photo.read('data:image/jpeg;base64,'+base64.b64encode(data).decode())
 if app.tobytes()!=img.tobytes():diff.append(r['index'])
 t=time.perf_counter()
 if photo.duplicates(app):original.append(r['index'])
 times.append((time.perf_counter()-t)*1000)
 if min(app.size)>=256:
  a=np.asarray(app).copy()
  x0,y0=(app.width-80)//2,(app.height-80)//2
  if 'center' not in sys.argv:x0,y0=17,13
  x1,y1=(app.width-93,app.height-97) if 'center' in sys.argv else (153,137)
  a[y1:y1+80,x1:x1+80]=a[y0:y0+80,x0:x0+80].copy()
  boxes=photo.duplicates(Image.fromarray(a))
  points={(round(x*app.width),round(y*app.height)) for x,y,_,_ in boxes}
  hits.append(any((x+x1-x0,y+y1-y0) in points and x0<=x<=x0+16 and y0<=y<=y0+16 for x,y in points))
print('pixel differences',diff,'original repeats',original,'injected',sum(hits),len(hits),'median',statistics.median(times))
