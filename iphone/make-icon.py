# Draws the app icon from the real depth map of the Twins. Needs numpy and Pillow.
import numpy as np
from PIL import Image,ImageFilter
from pathlib import Path
H=Path(__file__).parent;N=2048
a=Image.open(H.parent/'app/look/d/80003000.png');w,h=a.size
r,g,_=a.split();k=1720/max(w,h);W,K=int(w*k),int(h*k)
def put(c,b):
    o=Image.new('L',(N,N),0);o.paste(c.resize((W,K),Image.BICUBIC).filter(ImageFilter.GaussianBlur(b)),((N-W)//2,(N-K)//2));return np.asarray(o)/255
ft=put(r,7)*51;m=np.clip((put(g,5)-.5)*14+.5,0,1)
C=np.array([[124,205,203],[74,164,184],[38,120,160],[22,82,132],[14,52,100],[9,30,68]],float)
q=np.clip(ft/4.5,0,4.999);i=q.astype(int);f=q-i;s=np.clip((f-.94)/.06,0,1)[...,None]
lake=C[i]*(1-s)+C[i+1]*s
yy,xx=np.mgrid[0:N,0:N]/N
land=np.array([22,58,46])*(1-yy)[...,None]+np.array([10,30,32])*yy[...,None]
glow=np.asarray(Image.fromarray((m*255).astype('uint8')).filter(ImageFilter.GaussianBlur(46)))/255
land=land+glow[...,None]*np.array([34,60,48])
o=land*(1-m[...,None])+lake*m[...,None]
Image.fromarray(np.clip(o,0,255).astype('uint8')).resize((1024,1024),Image.LANCZOS).save(H/'TwinLakes/Assets.xcassets/AppIcon.appiconset/icon.png')
