"""Mutual feature matches, robust similarity transform, conservative overlap mask."""
import cv2
import numpy as np

def features(img):
    gray=np.asarray(img.convert('L'))
    scale=min(1.,1000/max(gray.shape))
    if scale<1:gray=cv2.resize(gray,None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA)
    keys,desc=cv2.SIFT_create(nfeatures=1500).detectAndCompute(gray,None)
    return np.float32([k.pt for k in keys]),desc,scale,gray.size

def match(target,ref):
    a,x,sa,na=features(target)
    b,y,sb,nb=features(ref)
    if min(len(a),len(b))<16:return
    matcher=cv2.BFMatcher()
    def pairs(p,q):
        return {m.queryIdx:m.trainIdx for m,n in matcher.knnMatch(p,q,k=2) if m.distance<.72*n.distance}
    backward=pairs(y,x)
    matches=[(i,j) for i,j in pairs(x,y).items() if backward.get(j)==i]
    if len(matches)<16:return
    i,j=np.array(matches).T
    u,v=a[i],b[j]
    matrix,mask=cv2.estimateAffinePartial2D(v,u,ransacReprojThreshold=2.5)
    if matrix is None or not np.isfinite(matrix).all():return
    keep=mask.ravel().astype(bool)
    count=int(keep.sum())
    if count<16 or count<.6*len(matches):return
    area=lambda pts:cv2.contourArea(cv2.convexHull(pts[keep]))
    spans=(area(u)/na,area(v)/nb)
    if max(spans)<.16:return
    error=np.linalg.norm(v[keep]@matrix[:,:2].T+matrix[:,2]-u[keep],axis=1)
    matrix[:,:2]*=sb/sa
    matrix[:,2]=(matrix[:,2]+.5)/sa-.5+matrix[:,:2]@np.full(2,(1-1/sb)*.5)
    return matrix,dict(inliers=count,matches=len(matches),spread=min(spans),error=float(np.median(error)/sa))

def align(target,ref):
    fit=match(target,ref)
    if not fit:return
    m,stats=fit
    if stats['spread']<.10 or stats['error']>1.2:return
    if not .25<=np.linalg.norm(m[:,0])<=4:return
    w,h=target.size
    stencil=np.ones((ref.height,ref.width),np.uint8)
    valid=cv2.warpAffine(stencil,m,(w,h),flags=cv2.INTER_NEAREST)
    valid=cv2.erode(valid,np.ones((9,9),np.uint8)).astype(bool)
    if valid.mean()<.60:return
    b=cv2.warpAffine(np.asarray(ref),m,(w,h),flags=cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE)
    stats['overlap']=round(100*float(valid.mean()),1)
    return b,valid,stats
