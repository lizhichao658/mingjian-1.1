"""Local benchmark, no uploads. Cached AI scores and live image alignment are reported separately."""
from pathlib import Path
import sys,csv,hashlib,json,io
from collections import Counter
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[1]/'studio'
sys.path.insert(0,str(ROOT))
from photo import compare

def read(file):
    with file.open(encoding='utf-8-sig') as f:return {r['index']:r for r in csv.DictReader(f)}

def measure(folder):
    screen=read(folder/'screen-regression.csv')
    peer=read(folder/'peer.csv')
    scores={}
    for name in ('openfake60','openfake_holdout60','openfake_blind60'):
        group=read(ROOT/(name+'.csv'))
        counts=Counter()
        for key,row in group.items():
            p=peer[key]
            s=screen[key]
            label=row['label']
            if p['label']!=label or s['label']!=label:raise ValueError(key)
            if hashlib.sha256((folder/(key+'.img')).read_bytes()).hexdigest()!=row['sha256']:raise ValueError(key)
            a=s['level']=='stable'
            b=p['high']=='True'
            counts[label]+=1
            for k,ok in [('RAIW',a),('PE',b),('both',a and b),('either',a or b),('compression',s['level']=='compression'),('PE_skipped',not p['high'])]:
                counts[label+'_'+k]+=int(ok)
        scores[name]=dict(counts)
    results=[]
    for i in range(120,140):
        with Image.open(folder/f'{i}.img') as src:
            ref=src.convert('RGB')
        ref.thumbnail((800,800))
        w,h=ref.size
        crop=ref.crop((w//10,h//20,w-w//16,h-h//12))
        def jpeg(im):
            buf=io.BytesIO()
            im.save(buf,'JPEG',quality=82)
            return Image.open(buf).convert('RGB')
        clean=compare(jpeg(crop),ref)
        x,y=crop.width//2,crop.height//2
        ImageDraw.Draw(crop).rectangle((x-crop.width//12,y-crop.height//14,x+crop.width//12,y+crop.height//14),fill=(234,26,132))
        case=compare(jpeg(crop),ref)
        located=any(a<.5<a+c and b<.5<b+d and c*d<.15 for a,b,c,d in case['regions'])
        results.append(dict(i=i,aligned='alignment' in clean,false_boxes=len(clean['regions']),located=located,boxes=len(case['regions']),status=case['status']))
    return dict(cached=scores,live=results)
if __name__=='__main__':
    report=measure(Path(sys.argv[1]))
    Path(sys.argv[2]).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf8')
    print(report['cached'])
    print({k:sum(bool(r[k]) for r in report['live']) for k in ('aligned','false_boxes','located')})
