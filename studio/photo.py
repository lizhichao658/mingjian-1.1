from declarations import declarations
from origins import phash
import scene
"""Local image evidence. No authenticity probability or vendor attribution."""
import base64
import hashlib
import io
import re
import cv2
import numpy as np
from PIL import Image,ImageOps

def read(src):
    raw=base64.b64decode(src.split(',',1)[1],validate=True)
    im=Image.open(io.BytesIO(raw))
    if im.width*im.height>20_000_000 or im.format not in ('JPEG','PNG','WEBP','BMP','GIF'):raise ValueError()
    info=dict(format=im.format,width=im.width,height=im.height,sha=hashlib.sha256(raw).hexdigest(),
              animated=bool(getattr(im,'is_animated',False)),date='',editor=False)
    try:
        tags=im.getexif()
        date=str(tags.get_ifd(34665).get(36867,''))
        if re.fullmatch(r'\d{4}:\d\d:\d\d \d\d:\d\d:\d\d',date):info['date']=date
        info['editor']=bool(tags.get(305))
    except Exception:
        pass
    info['declarations']=declarations(im)
    if im.format=='JPEG':im.draft('RGB',(1800,1800))
    im=ImageOps.exif_transpose(im).convert('RGBA')
    flat=Image.new('RGB',im.size,'white')
    flat.paste(im,mask=im.getchannel('A'))
    flat.thumbnail((1800,1800))
    info.update(sha1=hashlib.sha1(raw).hexdigest(),hash=phash(flat))
    return flat,info

def preview(img):
    clean=Image.fromarray(np.asarray(img))
    buf=io.BytesIO()
    clean.save(buf,'JPEG',quality=92)
    return 'data:image/jpeg;base64,'+base64.b64encode(buf.getvalue()).decode()

def residual(img):
    # Fixed gain intentionally avoids stretching tiny errors to a full scale alarm.
    rgb=np.asarray(img)
    recoded=cv2.imdecode(cv2.imencode('.jpg',cv2.cvtColor(rgb,cv2.COLOR_RGB2BGR),
        [cv2.IMWRITE_JPEG_QUALITY,90])[1],cv2.IMREAD_COLOR)
    err=cv2.absdiff(rgb,cv2.cvtColor(recoded,cv2.COLOR_BGR2RGB)).max(axis=2)
    err=cv2.GaussianBlur(err,(5,5),0)
    heat=cv2.applyColorMap(cv2.convertScaleAbs(err,alpha=9),cv2.COLORMAP_INFERNO)
    out=Image.fromarray(cv2.cvtColor(heat,cv2.COLOR_BGR2RGB))
    out.thumbnail((900,900))
    return preview(out)

def duplicates(img):
    # Fast path for grid-aligned repeats. Repeated design is common.
    rgb=np.asarray(img)
    h,w=rgb.shape[:2]
    n=32
    blocks={}
    shifts={}
    for y in range(0,h-n+1,n):
        for x in range(0,w-n+1,n):
            block=rgb[y:y+n,x:x+n]
            if block[:,:,1].std()<16:continue
            key=hashlib.blake2s(block.tobytes(),digest_size=16).digest()
            if key not in blocks:
                blocks[key]=(x,y)
                continue
            a,b=blocks[key]
            shifts.setdefault((x-a,y-b),set()).add((a,b))
    for (dx,dy),points in sorted(shifts.items(),key=lambda i:-len(i[1])):
        for x,y in sorted(points):
            if {(x+n,y),(x,y+n),(x+n,y+n)}<=points and max(abs(dx),abs(dy))>=2*n:
                return [[a/w,b/h,2*n/w,2*n/h] for a,b in [(x,y),(x+dx,y+dy)]]
    return shifted_duplicates(rgb)

def shifted_duplicates(rgb):
    """Use corners only to propose shifts. Verify every RGB pixel in a 64px square."""
    h,w=rgb.shape[:2]
    n=64
    if min(h,w)<n or max(h,w)<2*n:return []
    gray=cv2.cvtColor(rgb,cv2.COLOR_RGB2GRAY)
    corners=cv2.goodFeaturesToTrack(gray,maxCorners=10000,qualityLevel=.0002,minDistance=6)
    if corners is None:return []
    seen={}
    attempts=0
    for x,y in corners.reshape(-1,2).astype(int).tolist():
        if not (8<=x<=w-8 and 8<=y<=h-8):continue
        patch=rgb[y-8:y+8,x-8:x+8]
        key=hashlib.blake2s(patch.tobytes(),digest_size=16).digest()
        if key not in seen:
            seen[key]=(x,y)
            continue
        u,v=seen[key]
        dx,dy=x-u,y-v
        if max(abs(dx),abs(dy))<n:continue
        left,top=max(0,-dx,u-n+1),max(0,-dy,v-n+1)
        right,bottom=min(w,w-dx,u+n),min(h,h-dy,v+n)
        if right-left<n or bottom-top<n:continue
        attempts+=1
        if attempts>128:break
        a=rgb[top:bottom,left:right]
        b=rgb[top+dy:bottom+dy,left+dx:right+dx]
        same=np.all(a==b,axis=2).astype(np.uint8)
        sums=cv2.integral(same)
        counts=sums[n:,n:]-sums[:-n,n:]-sums[n:,:-n]+sums[:-n,:-n]
        if counts.max()!=n*n:continue
        j,i=np.unravel_index(counts.argmax(),counts.shape)
        i,j=int(i),int(j)
        texture=gray[top+j:top+j+n,left+i:left+i+n]
        if texture.std()<6 or np.count_nonzero(np.bincount(texture.ravel(),minlength=256)>=4)<16:continue
        return [[(left+i+ox)/w,(top+j+oy)/h,n/w,n/h] for ox,oy in ((0,0),(dx,dy))]
    return []

def compare(img,ref,boxes=(),textures=()):
    from registration import align
    w,h=img.size
    if min(w,h,*ref.size)<64:return dict(status='图片过小，无法可靠对照。',regions=[])
    a=np.asarray(img)
    blur=lambda m:cv2.GaussianBlur(m,(5,5),1.1)
    base=blur(a)
    delta=None
    extra={}
    valid=np.ones((h,w),bool)
    if abs((w/h)/(ref.width/ref.height)-1)<=.015:
        b=np.asarray(ref.resize(img.size,Image.Resampling.LANCZOS))
        if np.array_equal(a,b):return dict(status='分析尺寸下像素一致。',regions=[])
        delta=cv2.absdiff(base,blur(b)).max(axis=2)
    if delta is None or delta.mean()>2 or (delta>=38).mean()>.001:
        try:aligned=align(img,ref)
        except cv2.error:aligned=None
        if aligned:
            warped,overlap,stats=aligned
            change=cv2.absdiff(base,blur(warped)).max(axis=2)
            if delta is None or change[overlap].mean()<delta[overlap].mean()*.72:
                delta,valid,b=change,overlap,warped
                extra['alignment']=stats
    if delta is None:return dict(status='比例不同且未找到可靠重叠区域，暂不标框。',regions=[])
    mask=((delta>=38)&valid).astype('uint8')
    fraction=float(mask.sum()/valid.sum())
    if fraction>.12 or float(delta[valid].mean())>13:
        return dict(status='整体差异较大，无法可靠定位。请核对构图、缩放和光照。',regions=[])
    kernel=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(11,11))
    count,labels,stats,_=cv2.connectedComponentsWithStats(cv2.dilate(mask,kernel))
    pixels=np.bincount(labels[mask>0],minlength=count)
    regions=[]
    for i in np.argsort(-pixels):
        if not i or pixels[i]<max(12,w*h*.000025):continue
        x,y,r,t=map(int,stats[i,:4])
        regions.append([x/w,y/h,r/w,t/h])
    if len(regions)>18:return dict(status='差异分散，可能存在错位或压缩影响，暂不标框。',regions=[])
    # Require changed pixels inside the OCR box, not just bounding-box contact.
    affected=[]
    for i,(_,pts) in enumerate(boxes):
        if len(pts)<2:continue
        x,y=np.min(pts,axis=0)
        r,t=np.max(pts,axis=0)
        roi=mask[max(0,int(y*h)):int(t*h),max(0,int(x*w)):int(r*w)]
        if roi.size and roi.sum()>=max(8,.008*roi.size):affected.append(i)
    # Count actual delta pixels, never intersections of bounding rectangles.
    if textures:
        checks=extra['textureChecks']=[]
        for i,(x,y,r,t) in enumerate(textures):
            xs=slice(round(x*w),round((x+r)*w))
            ys=slice(round(y*h),round((y+t)*h))
            roi=mask[ys,xs]
            usable=int(valid[ys,xs].sum())
            enough=bool(roi.size and usable>=.9*roi.size)
            count=int(roi.sum())
            checks.append(dict(index=i,usable=usable,changed=count,
                percent=round(100*count/usable,1) if enough else None,
                flagged=enough and count>=max(24,.05*usable)))
    if 'alignment' in extra:
        b[~valid]=[95,103,114]
        extra['aligned']=preview(Image.fromarray(b))
    color=cv2.cvtColor(cv2.applyColorMap(cv2.convertScaleAbs(delta,alpha=3),cv2.COLORMAP_INFERNO),cv2.COLOR_BGR2RGB)
    heat=cv2.addWeighted(a,.35,color,.65,0)
    heat[~valid]=[95,103,114]
    out=Image.fromarray(heat)
    out.thumbnail((1000,1000))
    prefix=('自动对齐，覆盖待核图 '+str(extra['alignment']['overlap'])+'%。') if 'alignment' in extra else ''
    return dict(status=prefix+('检出 '+str(len(regions))+' 处局部差异。' if regions else '未发现超过阈值的集中差异。'),
                regions=regions,affected=affected,percent=round(fraction*100,3),heat=preview(out),**extra)

def semantics(text,boxes):
    patterns={'券后价':r'券后(?:价)?(?:为|是|[：:])?[¥￥]?(\d+(?:\.\d+)?)元','标价':r'标价(?:为|是|[：:])?[¥￥]?(\d+(?:\.\d+)?)元',
              '用券门槛':r'满(\d+(?:\.\d+)?)元','拍摄日':r'拍摄(?:日期|日|于)?(?:为|是|在|[：:])?(\d{1,2}月\d{1,2}日)'}
    found=[]
    clean=lambda s:re.sub(r'\s','',s)
    for name,rule in patterns.items():
        values=set(re.findall(rule,clean(text)))
        seen=[(i,v) for i,(word,_) in enumerate(boxes) for v in re.findall(rule,clean(word))]
        for i in range(1,len(boxes)):
            left,lp=boxes[i-1]
            right,rp=boxes[i]
            if not lp or not rp or not re.match(r'^\d',clean(right)):continue
            if not re.search(r'(券后价?|标价|满|拍摄日)[：:¥￥]?$',clean(left)):continue
            ly=[y for _,y in lp]
            ry=[y for _,y in rp]
            gap=min(x for x,_ in rp)-max(x for x,_ in lp)
            if -.015<=gap<=.08 and min(max(ly),max(ry))-max(min(ly),min(ry))>.5*max(max(ly)-min(ly),max(ry)-min(ry)):
                seen.extend((i,v) for v in re.findall(rule,clean(left+right)))
        if len(values)!=1 or len({v for _,v in seen})!=1:continue
        a=values.pop()
        i,b=seen[0]
        same=(a==b) if name=='拍摄日' else float(a)==float(b)
        found.append(dict(name=name,text=a,ocr=b,same=same,index=i))
    return found

def scan(img,info,text,boxes,reference):
    report=dict(info=info,residual=residual(img),copies=duplicates(img),fields=semantics(text,boxes),scene=scene.fields(text,boxes))
    if not report['copies']:
        from repeated import locate,heatmap
        try:
            pair=locate(img)
            if pair:
                pair['heat']=preview(heatmap(img,pair))
                report['similar']=pair
        except cv2.error:
            report['similarUnavailable']=True
    if reference:
        ref,metadata=read(reference)
        textures=report['copies'] or report.get('similar',{}).get('regions',[])
        report['pair']=dict(compare(img,ref,boxes,textures),image=preview(ref),info=metadata)
        for f in report['fields']:
            f['changedArea']=f['index'] in report['pair'].get('affected',[])
    return report

def describe(report):
    info=report['info']
    lines=['图片核验 · '+info['format']+' '+str(info['width'])+'×'+str(info['height'])]
    if info.get('declarations'):
        lines.append('文件自述 · '+'、'.join(info['declarations'])+'。标签可修改，未验证签名。')
    if (report.get('detector') or {}).get('crossReview'):
        lines.append('生成特征联合复查 · 请索取原文件并核对发布来源，暂不能判定真伪。')
    if (report.get('detector') or {}).get('weakReview'):
        lines.append('生成特征弱线索 · 建议查证发布记录，未达到联合提示标准。')
    if report.get('peer'):
        peer=report['peer']
        lines.append('PE Tiny 辅助筛查 · '+('双版本达到实验阈值' if peer['high'] else '未达到双版本阈值')+'，分数不是生成概率，不能确定真伪。')
    if info['date']:lines.append('文件记录的拍摄时间 '+info['date']+'，可被修改。')
    if report.get('similar'):lines.append('近似纹理 · 两处局部结构相似，可能来自自然纹理或重复设计，无法推断复制方向或判定篡改。')
    if report.get('similarUnavailable'):lines.append('近似纹理检测未完成。')
    if report['copies']:lines.append('发现像素完全相同的重复纹理，也可能是重复设计。')
    for f in report['fields']:
        lines.append(f['name']+' · 文本 '+f['text']+' / 图中识别 '+f['ocr']+('，一致' if f['same'] else '，请核对差异'))
    for row in report.get('scene',[]):
        lines.append(row['name']+' · '+row['status']+' · 文字 '+row['text']+' / 图中 '+(row['ocr'] or '未识别到同项'))
    if 'pair' in report and any(f.get('changedArea') for f in report['fields']):
        lines.append('版本差异落在文字框内，请放大核对字符和背景。')
    if 'pair' in report:lines.append('参考图对比 · '+report['pair']['status'])
    return '\n'.join(lines)+'\n像素差异与重压缩残差不能单独证明篡改。'

