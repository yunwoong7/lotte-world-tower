import cv2, numpy as np, math
from PIL import Image,ImageOps
from pathlib import Path
p=Path('assets/location_views')
names=['north','northeast','east','southeast','south','west','northwest']
mats={}; nominal=[(0,-10),(45,-10),(84,-10),(140,-10),(180,-10),(267,-8),(321,-7)]
def cam(bearing,pitch):
 a,b=np.deg2rad([bearing,pitch]); look=np.array([np.sin(a)*np.cos(b),np.cos(a)*np.cos(b),np.sin(b)])
 right=np.array([np.cos(a),-np.sin(a),0]);return np.stack([right,np.cross(look,right),look]).T
for name in names:
 im=ImageOps.exif_transpose(Image.open(p/(name+'.jpg'))).convert('L');im.thumbnail((1200,950))
 gray=np.asarray(im);h,w=gray.shape
 kp,de=cv2.SIFT_create(nfeatures=9000,contrastThreshold=.012).detectAndCompute(gray,None)
 pos=np.array([k.pt for k in kp]);f=29/43.27*math.sqrt(w*w+h*h)
 ray=(pos-np.array([w/2,h/2]))/f
 ray=np.concatenate([ray,np.ones((len(ray),1))],axis=1)
 ray/=np.linalg.norm(ray,axis=1)[:,None]
 mats[name]=(de,pos,ray)
solves={}
for ni in (0,1,2,3,5,6):
 n=names[ni];m=names[(ni+1)%len(names)];d1,p1,r1=mats[n];d2,p2,r2=mats[m]
 matches=cv2.BFMatcher().knnMatch(d1,d2,k=2)
 good=[a for a,b in matches if a.distance<.77*b.distance]
 i=np.array([g.queryIdx for g in good]);j=np.array([g.trainIdx for g in good])
 _,mask=cv2.findHomography(p1[i],p2[j],cv2.RANSAC,2.5)
 mask=mask.ravel().astype(bool);A=r1[i[mask]];B=r2[j[mask]]
 u,_,v=np.linalg.svd(A.T@B);R=u@v
 if np.linalg.det(R)<0:u[:,-1]*=-1;R=u@v
 solves[n,m]=R
# Western Gangbyeon expressway and Olympic Park are identifiable bearings.
# The row of clouds is not part of the panorama. The photographic mountains
# dissolve back into the sunlit HDR near the geometrical horizon.
poses={'north':cam(17,-11.6)}
for i in (0,1,2,3):
 n,m=names[i:i+2];poses[m]=poses[n]@solves[n,m]
poses['northwest']=poses['north']@solves['northwest','north'].T
poses['west']=poses['northwest']@solves['west','northwest'].T
import json
W,H=12288,1780
elev_top,elev_bottom=13.,-39.
names.append('southwest')
southwest=json.loads((p/'southwest-source.json').read_text())['projection_estimate']
poses['southwest']=np.stack([southwest['right_enu'],-np.array(southwest['up_enu']),southwest['forward_enu']],axis=1)
means={}
sources={}
for name in names:
 image=ImageOps.exif_transpose(Image.open(p/(name+'.jpg'))).convert('RGB')
 sources[name]=np.array(image)
 mean=np.array(image.resize((150,112))).astype(float)
 means[name]=np.median(mean[45:96],axis=(0,1))
az=np.deg2rad(np.arange(W)/W*360.-180.)
azsin,azcos=np.sin(az),np.cos(az)
all_rgb=np.zeros((H,W,3),np.uint8);all_alpha=np.zeros((H,W),np.uint8)
def smooth(x):
 x=np.clip(x,0,1);return x*x*(3-2*x)
for top in range(0,H,40):
 yy=np.arange(top,min(top+40,H))
 el=np.deg2rad(elev_top+(elev_bottom-elev_top)*yy/(H-1))[:,None]
 X=azsin[None,:]*np.cos(el);Y=azcos[None,:]*np.cos(el);Z=np.broadcast_to(np.sin(el),X.shape)
 B=np.zeros((*X.shape,3),np.float32);S=np.zeros(X.shape,np.float32)
 for name in names:
  orient=poses[name];J=sources[name];h,w=J.shape[:2];f=(southwest['approximate_focal_length_pixels'] if name=='southwest' else 29/43.27*math.hypot(w,h))
  dot=lambda c: X*orient[0,c]+Y*orient[1,c]+Z*orient[2,c]
  depth=dot(2);den=np.maximum(depth,.001)
  u=dot(0)/den*f+w*.5;v=dot(1)/den*f+h*.5
  level=np.rad2deg(el)
  # Feather each overlap over 2.8 degrees so parallax within the photographic
  # panorama cannot draw double city lights or rooftop outlines.
  side_margin=.15 if name in ('south','west','southwest') else .07
  top_margin=.18 if name=='southwest' else .08
  mask=smooth(np.minimum(u,w-1-u)/(w*side_margin))*smooth(np.minimum(v,h-1-v)/(h*top_margin))*(depth>.2)
  if name=='southwest':
   # Its independent survey-camera calibration is used only below the skyline.
   azimuth=np.rad2deg(az)%360
   mask*=smooth((azimuth-190)/12)[None,:]*smooth((254-azimuth)/9)[None,:]*smooth((-level-5)/8)
  if not np.any(mask):continue
  im=cv2.remap(J,u.astype('f'),v.astype('f'),cv2.INTER_LINEAR,borderMode=cv2.BORDER_REPLICATE).astype('f')
  # Harmonize seven neighbouring exposures before conversion to the daylight set.
  correction=np.clip((np.array([122,122,117])/np.maximum(means[name],10))**.67,.78,1.25)
  im*=correction
  luma=np.sum(im*np.array([.2126,.7152,.0722]),axis=2)[:,:,None]
  im=luma*.27+im*.73
  weight=mask*depth**5
  B+=im*weight[:,:,None];S+=weight
 alpha=smooth(S/.84)*smooth((6.2-np.rad2deg(el))/3.8)*smooth((np.rad2deg(el)+37)/5.0)
 all_rgb[yy]=np.clip(B/np.maximum(S,.00001)[:,:,None],0,255)
 all_alpha[yy]=np.clip(alpha*255,0,255)
# Both derivatives carry the same licence and visible package credit as the originals.
out=Path('assets/optics');Image.fromarray(all_rgb).save(out/'observatory-city.jpg',quality=93,subsampling=0)
Image.fromarray(all_alpha).save(out/'observatory-coverage.png',optimize=True)

(out/'calibration.json').write_text(json.dumps({'projection':'azimuth east of true north in [-180,+180], elevation 13 to -39 degrees','orientation':{k:m.round(7).tolist() for k,m in poses.items()},'focal_length_35mm':{'Christophe95':29,'Tristan Surtel':30},'match_sources':'SIFT feature matches, RANSAC homography inliers, 3D Kabsch rotation'},indent=2)+'\n')
