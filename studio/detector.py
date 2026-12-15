"""Deckard618/imdet PE Tiny. Only local, pinned ONNX weights."""
import os,hashlib,io
from functools import lru_cache
from pathlib import Path
from PIL import Image
import numpy as np

REV='17e493fd263f9195999d01dde1eee78ea8956638'
DIGEST='87cf796d2ca7cd20039e17c4be40ff4559f58d16d29410e38e3fb8234e60c10e'
MODEL=Path(os.getenv('MJ_HOME','D:/MingJianAI'))/'models'/'pe_tiny.onnx'

@lru_cache(maxsize=1)
def session():
    import onnxruntime as ort
    data=MODEL.read_bytes()
    if hashlib.sha256(data).hexdigest()!=DIGEST: raise ValueError('wrong weights')
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=4
    return ort.InferenceSession(data,opts,providers=['CPUExecutionProvider'])

def tiny_score(img):
    w,h=img.size
    size=256
    side=min(w,h)
    # Avoid materializing a huge resized panorama.
    x,y=(w-side)//2,(h-side)//2
    crop=img.crop((x,y,x+side,y+side)).convert('RGB').resize((size,size),Image.Resampling.BILINEAR)
    tensor=np.asarray(crop,dtype=np.float32).transpose(2,0,1)[None]/255
    logits=session().run(['logits'],{'image':tensor})[0][0]
    probs=np.exp(logits-logits.max())
    value=float(probs[0]/probs.sum())
    if not np.isfinite(value):raise ValueError()
    return round(value,5)

LARGE=MODEL.with_name('resnet50-6ch.onnx')
LARGE_DIGEST='e86ac861d776997c61d0560cfe857a9d4b061cddc34905c9e37d93d2fdd445b0'

@lru_cache(maxsize=1)
def large_session():
    import onnxruntime as ort
    data=LARGE.read_bytes()
    if hashlib.sha256(data).hexdigest()!=LARGE_DIGEST:raise ValueError()
    opts=ort.SessionOptions()
    opts.intra_op_num_threads=4
    return ort.InferenceSession(data,opts,providers=['CPUExecutionProvider'])

def resnet_score(img):
    import cv2
    rgb=np.asarray(img.convert('RGB').resize((224,224),Image.Resampling.BICUBIC))
    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY).astype(np.float32)/255
    sat=cv2.cvtColor(rgb,cv2.COLOR_RGB2HSV)[:,:,1].astype(np.float32)/255
    kernel=np.full((5,5),-1,np.float32)
    kernel[1:4,1:4]=2
    kernel[2,2]=8
    noise=np.clip(cv2.filter2D(gray,-1,kernel/16,borderType=cv2.BORDER_CONSTANT)+.5,0,1)
    mag=np.log1p(np.abs(np.fft.fftshift(np.fft.fft2(gray))))
    freq=(mag-mag.min())/(np.ptp(mag)+1e-8)
    x=np.dstack((rgb/255,sat,noise,freq)).astype(np.float32).transpose(2,0,1)[None]
    logits=large_session().run(['output'],{'input':x})[0][0]
    e=np.exp(logits-logits.max())
    value=float(e[0]/e.sum())
    if not np.isfinite(value):raise ValueError()
    return round(value,5)

score=tiny_score

def detect(img,boxes):
    first=score(img)
    buf=io.BytesIO()
    img.save(buf,'JPEG',quality=75)
    second=score(Image.open(buf))
    if min(img.size)<128 or len(boxes)>=4:
        state='文字密集或分辨率偏低，暂不判读'
    elif abs(first-second)>.25 or (first>=.5)!=(second>=.5):
        state='对重压缩敏感，暂不判读'
    elif min(first,second)>=.8:state='生成特征较强，需核对来源'
    elif max(first,second)<=.2:state='生成特征较弱，无法排除生成'
    else:state='模型信号不明确'
    return dict(model='PE Tiny',raw=first,jpeg=second,state=state,revision=REV)

if __name__=='__main__':
    import sys,urllib.request as u
    if '--install' in sys.argv and not MODEL.exists():
        data=u.urlopen('https://huggingface.co/Deckard618/imdet/resolve/'+REV+'/pe_tiny/model.onnx',timeout=90).read()
        if hashlib.sha256(data).hexdigest()!=DIGEST:raise ValueError('wrong weights')
        MODEL.parent.mkdir(parents=True,exist_ok=True)
        MODEL.write_bytes(data)
    if '--benchmark' in sys.argv and not LARGE.exists():
        import urllib.request as u
        data=u.urlopen('https://huggingface.co/Deckard618/imdet/resolve/'+REV+'/resnet50-6ch/model.onnx',timeout=180).read()
        if hashlib.sha256(data).hexdigest()!=LARGE_DIGEST:raise ValueError()
        LARGE.write_bytes(data)
    print(session().get_providers())
