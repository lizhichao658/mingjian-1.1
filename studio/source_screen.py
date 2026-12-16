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
    if result.reason=='feature_unavailable':return 'unavailable'
    return result.label

def decide(a,b):
    if 'unavailable' in (a,b):return dict(model='RAIW v12',state='图像特征提取不完整，无法判断',matched=False,passes=[None if v=='unavailable' else v!='unknown' for v in (a,b)])
    matched=a==b and a!='unknown'
    if matched:state='两轮均出现相同生成特征，建议核对原始文件'
    elif a!=b:state='重压缩前后结果不一致，无法判断'
    else:state='未获得稳定生成线索，无法判断'
    return dict(model='RAIW v12',state=state,matched=matched,passes=[a!='unknown',b!='unknown'])

def detect(img,boxes):
    if min(img.size)<256:
        return dict(model='RAIW v12',state='短边不足 256 像素，跳过双检，请提供更清晰的图片',matched=False,passes=[None,None])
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

