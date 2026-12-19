"""Local repeated texture candidates. Never infer copy direction or authenticity."""
import cv2
import numpy as np
from PIL import Image

def locate(img):
    w,h=img.size
    if min(w,h)<128:return
    g=cv2.cvtColor(np.asarray(img),cv2.COLOR_RGB2GRAY)
    keys,desc=cv2.SIFT_create(nfeatures=2000,contrastThreshold=.025).detectAndCompute(g,None)
    if desc is None or len(keys)<6:return
    matches=cv2.BFMatcher().knnMatch(desc,desc,k=3)
    pairs=[]
    for i,(_,m,n) in enumerate(matches):
        j=m.trainIdx
        if j<=i or m.distance>=.78*n.distance or matches[j][1].trainIdx!=i:continue
        a,b=keys[i].pt,keys[j].pt
        if max(abs(a[k]-b[k]) for k in (0,1))<64:continue
        if a>b:a,b=b,a
        pairs.append((m.distance,a,b))
    pairs=sorted(pairs)[:100]
    smooth=cv2.GaussianBlur(g,(5,5),1.1)
    best=None
    best_score=.985
    for i,(_,a,b) in enumerate(pairs):
        for _,c,d in pairs[i+1:]:
            u,v=np.subtract(c,a),np.subtract(d,b)
            length=np.linalg.norm(u)
            if not 10<=length<=58:continue
            scale=np.linalg.norm(v)/length
            if not .65<=scale<=1.55 or np.linalg.norm(v-scale*u)>1.6:continue
            x,y=np.rint(np.add(a,c)/2).astype(int).tolist()
            p,q=np.rint(np.add(b,d)/2).astype(int).tolist()
            if min(x,y,w-x,h-y)<24:continue
            patch=smooth[y-24:y+24,x-24:x+24]
            if patch.std()<12:continue
            radius=round(24*scale)
            if min(p,q,w-p,h-q)<radius+3:continue
            if max(abs(p-x),abs(q-y))<radius+28:continue
            region=smooth[q-radius-3:q+radius+3,p-radius-3:p+radius+3]
            template=cv2.resize(patch,(2*radius,2*radius))
            score,_,(dx,dy),_=cv2.minMaxLoc(cv2.matchTemplate(region,template,cv2.TM_SQDIFF))
            if score>100*template.size:continue
            candidate=region[dy:dy+2*radius,dx:dx+2*radius]
            correlation=float(cv2.matchTemplate(candidate,template,cv2.TM_CCOEFF_NORMED)[0,0])
            if not correlation>best_score:continue
            # Require agreement across textured subregions, not just one edge.
            err=cv2.absdiff(candidate,template)
            if sum(t.std()>6 and e.mean()<10 for t,e in zip(tiles(template),tiles(err)))<6:continue
            best_score=correlation
            best=dict(regions=[[(x-24)/w,(y-24)/h,48/w,48/h],
                [(p-radius-3+dx)/w,(q-radius-3+dy)/h,2*radius/w,2*radius/h]],scale=round(radius/24,2))
    return best

def heatmap(img,result):
    # Highlight only the measured pair, never extrapolate to a full edit mask.
    gray=cv2.GaussianBlur(cv2.cvtColor(np.asarray(img),cv2.COLOR_RGB2GRAY),(5,5),1.1)
    boxes=[tuple(round(t*dim) for t,dim in zip(box,img.size*2)) for box in result['regions']]
    a,b=[gray[y:y+h,x:x+w] for x,y,w,h in boxes]
    error=cv2.absdiff(cv2.resize(a,b.shape[::-1]),b)
    strength=np.clip(255.-12*cv2.blur(error,(5,5)).astype(float),0,255).astype(np.uint8)
    color=cv2.applyColorMap(strength,cv2.COLORMAP_INFERNO)[:,:,::-1]
    out=cv2.cvtColor(gray//2,cv2.COLOR_GRAY2RGB)
    for x,y,w,h in boxes:
        out[y:y+h,x:x+w]=cv2.resize(color,(w,h))
    view=Image.fromarray(out)
    view.thumbnail((1000,1000))
    return view

def tiles(a):
    return [part for row in np.array_split(a,3) for part in np.array_split(row,3)]
