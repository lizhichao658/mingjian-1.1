"""Separate stable signals from compression-dependent signals. Never certify authenticity."""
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

def compressed(img,quality):
    buf=io.BytesIO()
    img.save(buf,'JPEG',quality=quality)
    with Image.open(buf) as variant:
        return predict(variant)

def refine(img,a,b):
    result=decide(a,b)
    result.update(level='stable' if result['matched'] else 'unknown',strategy='conditional65')
    if 'unavailable' in (a,b):
        result['level']='unavailable'
    elif a=='unknown' and b!='unknown':
        try:third=compressed(img,65)
        except Exception:third='unavailable'
        result['passes'].append(None if third=='unavailable' else third!='unknown')
        if third==b:
            result.update(level='compression',state='仅 JPEG 75 与 65 出现相同生成特征，原样未命中。压缩可能引入伪影，请索取原文件核对。')
        elif third=='unavailable':
            result['state']='追加检测未完成，原样与 JPEG 75 结果不一致。'
        else:
            result['state']='三个版本未形成一致线索，无法判断。'
    return result

def channel(img):
    result=runtime().classify_source(img,weights_path=MODEL)
    if result.reason=='feature_unavailable':return 'unavailable',None
    return result.label,bool(result.synthetic_detected)

def inspect_versions(img,enable_binary=False):
    buf=io.BytesIO()
    img.save(buf,'JPEG',quality=75)
    a,x=channel(img)
    with Image.open(buf) as variant:
        b,y=channel(variant)
    row=refine(img,a,b)
    row.update(sourceMatched=row['matched'],binaryPasses=[x,y],binaryEnabled=enable_binary)
    if enable_binary and x and y and not row['matched']:
        row.update(level='binary',matched=True,state='原样及 JPEG 75 均出现合成特征，未确认一致的来源类型。请核对原始文件和生成声明。')
    return row

def cross_review(main,peer):
    # Keep the source classifier and standalone PE alerts unchanged.
    if not main or not peer or main.get('level')=='unavailable':return
    main['crossReview']=False
    main['weakReview']=False
    if main['matched'] or peer['high'] or main.get('binaryPasses')!=[True,True]:return
    if all(.80<=v<=1 for v in (peer['raw'],peer['jpeg'])):
        main['crossReview']=True
        main['state']=main['state'].rstrip('。')+'。联合复查提示：分析副本与 JPEG 75 均出现合成特征，PE Tiny 两次分值均达到 0.80。请核对原文件和来源，不能据此断定为生成图。'

    elif all(.50<=v<=1 for v in (peer['raw'],peer['jpeg'])):
        main['weakReview']=True
        main['state']+=' 两版合成通道均有响应，PE Tiny 两次分值均达到 0.50，至少一次低于 0.80。仅作弱线索，建议核对发布记录，不能据此认定为生成图。'

def detect(img,boxes):
    if min(img.size)<256:
        return dict(model='RAIW v12',state='短边不足 256 像素，跳过检测，请提供更清晰的图片',matched=False,passes=[None,None],level='unavailable',strategy='conditional65')
    # Validation showed one extra false positive. Keep this channel observational.
    return inspect_versions(img,enable_binary=False)

if __name__=='__main__':
    import urllib.request as u,sys
    if '--install' in sys.argv and not MODEL.exists():
        url='https://huggingface.co/wiltodelta/raiw-source-classify/resolve/2816077edfdd26f201e3d9c41b349c7e1da85f67/'+MODEL.name
        data=u.urlopen(url,timeout=240).read()
        if hashlib.sha256(data).hexdigest()!=DIGEST:raise ValueError('wrong weights')
        MODEL.parent.mkdir(exist_ok=True,parents=True)
        MODEL.write_bytes(data)
    print(runtime().MODEL_FILE)

