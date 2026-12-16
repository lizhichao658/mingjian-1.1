"""Selective local screening; only emit a clue for two consistent, accepted predictions."""
import hashlib,io,os
from functools import lru_cache
from pathlib import Path
from PIL import Image
from importlib.metadata import version

MODEL=Path(os.getenv('MJ_HOME','D:/MingJianAI'))/'models'/'multi-provider-source-v12.npz'
DIGEST='ea7cae972b4bd300653692a9a2ace5a88e6bd896a473c2424bf70cfdf2d53a77'

@lru_cache(maxsize=1)
def runtime():
    os.environ.setdefault('OMP_NUM_THREADS','4')
    from raiw_source_classify import source_classify as sc
    if version('raiw-source-classify')!='0.13.0' or hashlib.sha256(MODEL.read_bytes()).hexdigest()!=DIGEST:
        raise ValueError('Unexpected classification model or runtime')
    return sc

def predict(img):
    result=runtime().classify_source(img,weights_path=MODEL)
    if result.reason=='feature_unavailable':raise RuntimeError('missing features')
    return result.label

def decide(a,b):
    matched=a==b and a!='unknown'
    if matched:state='两轮均出现相同生成特征，建议核对原始文件'
    elif a!=b:state='重压缩前后结果不一致，无法判断'
    else:state='未获得稳定生成线索，无法判断'
    return dict(model='RAIW v12',state=state,matched=matched,passes=[a!='unknown',b!='unknown'])

def detect(img,boxes):
    buf=io.BytesIO()
    img.save(buf,'JPEG',quality=75)
    return decide(predict(img),predict(Image.open(buf)))

if __name__=='__main__':
    import urllib.request as u,sys
    if '--install' in sys.argv and not MODEL.exists():
        url='https://huggingface.co/wiltodelta/raiw-source-classify/resolve/2816077edfdd26f201e3d9c41b349c7e1da85f67/'+MODEL.name
        data=u.urlopen(url,timeout=240).read()
        if hashlib.sha256(data).hexdigest()!=DIGEST:raise ValueError('wrong weights')
        MODEL.parent.mkdir(exist_ok=True,parents=True)
        MODEL.write_bytes(data)
    print(runtime().MODEL_FILE)

