# Adds docks, buildings, roads, stream mouths, names, the aerial photo and the tree mask to look.json. Args: output folder.
import json,sys,numpy as np
from PIL import Image,ImageDraw
from scipy.ndimage import uniform_filter
Image.MAX_IMAGE_PIXELS=None
out=sys.argv[1];J=json.load(open(out+'/look.json'));T=json.load(open('look/air/things.json'));X,Y,W=14950,48150,2900
im=Image.open('look/air/twins.png').convert('RGB');a=np.array(im).astype(np.float32);N=a.shape[0];S=N/W
# docks marked by hand on the 2023-era USDA photo: pixel ends (half metre each) inside three crops
D={(15150,49950):[(792,150,808,185),(705,192,718,228),(543,305,558,333),(405,430,472,468),(415,470,441,482),(365,602,396,612),(364,677,391,674),(362,708,385,702),(362,746,385,742),(372,768,395,766),(368,792,398,790),(372,858,418,847),(386,875,412,862),(390,888,414,882),(397,908,425,895),(396,928,428,912),(402,943,430,938),(417,963,443,951),(430,978,445,970),(449,1010,475,1009),(458,1049,498,1031),(530,1156,546,1144),(535,1190,552,1180)],
(16250,49550):[(132,230,157,252),(85,275,97,297),(200,282,225,290),(218,165,235,178),(328,185,330,205),(535,195,530,222),(522,462,526,516),(639,426,644,478),(466,468,472,505),(1058,630,1014,652),(1082,684,1045,695),(1097,762,1066,764),(1088,955,1045,943)],
(15650,49700):[(160,438,184,481),(360,310,385,352),(565,175,585,222),(837,66,842,108),(946,100,940,138)]}
docks=[[x+p[0]/2,y+p[1]/2,x+p[2]/2,y+p[3]/2] for (x,y),l in D.items() for p in l]
for p in T['piers']:  # Spirit Lake's docks come from OpenStreetMap: keep the longest straight run
    q=np.array(p).reshape(-1,2);d=np.hypot(*(q[:,None]-q[None]).transpose(2,0,1));i,j=np.unravel_index(d.argmax(),d.shape)
    if d[i,j]>3:docks.append([round(float(v),1) for v in(*q[i],*q[j])])
B=[]
for x,y,l,w,an in T['build']:
    px,py=int((x-X)*S),int((y-Y)*S)
    if 4<px<N-4 and 4<py<N-4:c=np.median(a[py-3:py+4,px-3:px+4].reshape(-1,3),0)
    else:c=[(112,104,98),(96,74,62),(128,128,126),(84,92,88)][int(x*3+y)%4]
    B.append([x,y,l,w,an,int(c[0])*65536+int(c[1])*256+int(c[2])])
J['things']=dict(roads=T['roads'],build=B,docks=docks);J['photo']=[X,Y,X+W,Y+W]
tw='80003000'
J['mouths']=[[tw,'Shell River comes in',17038,48803],[tw,'Bridge between the lakes',16367,49664],[tw,'Shell River goes out',16756,49992],[tw,'Small stream comes in',16877,48638],['80003400','Shell River comes in',11548,52039],['80003400','Blueberry River comes in',11935,52211],['80003400','Shell River goes out',13583,50563],['29024900','Stream comes in',15232,45497],['29024900','Stream goes out',14157,47092],['29024800','Stream comes in',13319,45512],['80003900','Stream comes in',10640,55980],['80003700','Stocking Creek goes out',14304,52961]]
nm=[]
for n,p in J['rivers']:
    q=np.array(p).reshape(-1,2);q=q[(q[:,0]>7500)&(q[:,0]<27500)&(q[:,1]>44800)&(q[:,1]<57000)]
    if len(q)>8 and not any(v[0]==n and abs(v[1]-q[len(q)//2][0])+abs(v[2]-q[len(q)//2][1])<6000 for v in nm):m=q[len(q)//2];nm.append([n,round(float(m[0])),round(float(m[1]))])
J['names']=nm+[['Menahga',11950,55800]]
im.resize((4096,4096),Image.LANCZOS).save(out+'/twins.webp',quality=74,method=6)
# trees: rough, green and darkish in the photo. 160 = no photo, use the forest map; 0 = never (roads, roofs, open ground)
cx,cy,cs=9500,44500,5;w,h=1800,2500;M=np.full((h,w),160,np.uint8)
g=a[...,1];v=a.mean(-1);k=int(cs*S);sd=np.sqrt(np.maximum(uniform_filter(v*v,11)-uniform_filter(v,11)**2,0));mg=uniform_filter(g-(a[...,0]+a[...,2])/2,11);mv=uniform_filter(v,11);tree=((sd>9)&(mg>6)&(mv<105)&(mv>30))[k//2::k,k//2::k]
i0,j0=(X-cx)//cs,(Y-cy)//cs;M[j0:j0+tree.shape[0],i0:i0+tree.shape[1]]=np.where(tree,255,0)
o=Image.fromarray(M);d=ImageDraw.Draw(o);P=lambda x,y:((x-cx)/cs,(y-cy)/cs)
for wd,_,p in T['roads']:d.line([P(p[i],p[i+1]) for i in range(0,len(p),2)],fill=0,width=max(2,round((wd+7)/cs)))
for x,y,l,b,an,_ in B:
    c,s=np.cos(an),np.sin(an);l,b=l/2+3,b/2+3;d.polygon([P(x+u*l*c-t*b*s,y+u*l*s+t*b*c) for u,t in((-1,-1),(1,-1),(1,1),(-1,1))],fill=0)
o.save(out+'/clear.png',optimize=True);J['clear']=[cx,cy,cx+w*cs,cy+h*cs,cs]
json.dump(J,open(out+'/look.json','w'),separators=(',',':'));print(len(docks),'docks',len(B),'buildings',len(nm),'river names','tree share in photo',round(float(tree.mean()),2))
