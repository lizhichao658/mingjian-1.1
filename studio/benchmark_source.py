"""Evaluate a fixed two-pass screen. Unknown is abstention, never a real-image verdict."""
import csv,sys,io,hashlib,os
from pathlib import Path
from PIL import Image
from source_screen import predict,decide
folder=Path(sys.argv[1])
rows=[]
blind='--blind' in sys.argv
for name in (['blind-input'] if blind else ['openfake60','openfake_holdout60']):
    source=Path(__file__).with_name('openfake_blind60.csv') if blind else Path(__file__).with_name(name+'.csv')
    with source.open() as f:
        for row in csv.DictReader(f):
            file=folder/(row['index']+'.img')
            if hashlib.sha256(file.read_bytes()).hexdigest()!=row['sha256']:raise ValueError(file)
            img=Image.open(file).convert('RGB')
            img.thumbnail((1800,1800))
            buf=io.BytesIO()
            img.save(buf,'JPEG',quality=75)
            first,second=predict(img),predict(Image.open(buf))
            rows.append([row['index'],row['label'],first,second,decide(first,second)['matched']])
            if len(rows)%20==0:print(len(rows),flush=True)
    for label in ('real','fake'):
        group=[r for r in rows[-60:] if r[1]==label]
        missing=sum('unavailable' in r[2:4] for r in group)
        print(name,label,'total',len(group),'unavailable',missing,'eligible',len(group)-missing,'flagged',sum(r[4] for r in group),flush=True)
with (folder/('source-blind.csv' if blind else 'source.csv')).open('w',newline='') as f:
    w=csv.writer(f);w.writerow(['index','label','raw','jpeg75','stable']);w.writerows(rows)
