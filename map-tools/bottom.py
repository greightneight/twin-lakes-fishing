# What's on the lake bottom, from three real sources, and nothing else:
#  plants  = state map of plants at the surface (Minnesota DNR, each lake's newest survey, 2020 to 2023)
#  shore   = federal soil survey (USDA): is the ground at the water's edge sand or muck? It's the shore, not the lake bed
#  shapes  = holes, humps, flats and steep drops worked out from the depth picture
# Writes d/b<lake>.png (red lily pads, green shore 0 muck, 128 unknown, 255 sand, blue standing plants) and bottom.json (labels).
import json,math,pathlib,re,sys,numpy as np
from PIL import Image,ImageDraw,ImageFilter
from scipy.ndimage import distance_transform_edt as edt,label,gaussian_filter as gf,binary_closing
from scipy.cluster.vq import kmeans2
P=pathlib.Path(__file__).resolve().parent;L=P.parent/'app/look';I=P/'focus-inputs/bottom';J=json.load(open(L/'look.json'));K=111195*math.cos(math.radians(47.04))
MUCK=re.compile('muck|Seelyeville|Haslie|Mooselake|Rifle|Markey|Rondeau|Nidaros|Leafriver',re.I);SAND=re.compile('loamy sand|loamy fine sand|sandy loam|Bootlake|Graycalm|Eagleview|Menahga|Friendship|Redeye|Nymore|Verndale|Dorset|Rockwood|Sugarbush|Isan-Isan',re.I)
KIND={'ZIP':'wild rice','TS':'cattails','SCS':'bulrushes','NV':'lily pads','NO':'lily pads','PN':'floating weeds','SFLO':'floating weeds','SAS':'arrowhead','PHAU':'tall reeds','PHA':'reed grass'}
flem=json.load(open(I/'flem1.json'))['features'];ids={'80003000':['80003000','29015700']};out={}
for i,l in J['lakes'].items():
    if i=='shell':continue
    x0,z0,x1,z1=l[:4];a=np.array(Image.open(L/f'd/{i}.png').convert('RGBA')).astype(float);h,w=a.shape[:2];s=w/(x1-x0);wet=a[...,1]>127;d=np.where(wet,(a[...,0]+a[...,2]/64)*.2,0);pt=lambda lo,la:(((lo+95.25)*K-x0)*s,((47.25-la)*111195-z0)*s);W=lambda v,u:(round(x0+u/s),round(z0+v/s));ac=s*s*4046.86;lab=[]
    def spots(m,n):# n well spread points inside a patch
        v=np.argwhere(m);n=max(1,n)
        c=v.mean(0)[None] if n==1 else kmeans2(v[::max(1,len(v)//4000)].astype(float),n,seed=3,minit='++')[0]
        e=edt(m);r=[]
        for q in c:
            k=np.hypot(*(v-q).T)-e[v[:,0],v[:,1]]*2.2;r.append(v[k.argmin()])
        return r
    # plants
    cls={}
    for f in flem:
        t=f['attributes']
        if t['dowlknum'] not in ids.get(i,[i]):continue
        m=np.zeros((h,w),bool)
        for r in f['geometry']['rings']:
            g=Image.new('1',(w,h));ImageDraw.Draw(g).polygon([pt(*p) for p in r],fill=1);m^=np.array(g)
        k=KIND.get(t['primarytaxa']);
        if k:cls[k]=cls.get(k,np.zeros((h,w),bool))|(m&wet)
        yr=t['year']
    pads=np.zeros((h,w));tall=np.zeros((h,w));A={}
    for k,m in cls.items():
        (pads if 'lily' in k or 'float' in k else tall)[m]=1;A[k]=round(m.sum()/ac,1)
        c,n=label(binary_closing(m,iterations=max(1,int(12*s))))
        for j in range(1,n+1):
            q=(c==j)&m;ar=q.sum()/ac
            if ar>.7:
                for p in spots(q,min(9,round(ar/7)+1)):lab.append([k,*W(*p),'plant',round(ar,1)])
    # shore soil
    pad=int(160*s);S=Image.new('L',(w+2*pad,h+2*pad),0);D=ImageDraw.Draw(S)
    T=json.load(open(I/f'soil{i}.json'))['Table'][1:]
    for r in T:
        v=90 if MUCK.search(r[2]) else 200 if SAND.search(r[2]) else 0
        for poly in re.findall(r'\(\((.*?)\)\)',r[3]):
            for n,ring in enumerate(poly.split('), (')):
                if n:continue
                q=[tuple(map(float,p.split())) for p in ring.strip('() ').split(',')];D.polygon([(lambda u:(u[0]+pad,u[1]+pad))(pt(*p)) for p in q],fill=v)
    for r in T:# holes and water go on last
        if r[2]=='Water':
            for poly in re.findall(r'\(\((.*?)\)\)',r[3]):
                q=[tuple(map(float,p.split())) for p in poly.split('), (')[0].strip('() ').split(',')];D.polygon([(lambda u:(u[0]+pad,u[1]+pad))(pt(*p)) for p in q],fill=0)
    so=np.array(S);wp=np.pad(wet,pad);far=edt(~wp)/s;ok=(so>0)&~wp&(far<70);_,ix=edt(~ok,return_indices=True);near=so[ix[0],ix[1]][pad:-pad,pad:-pad];gap=(edt(~ok)/s)[pad:-pad,pad:-pad];ins=edt(wet)/s
    shore=np.where(wet&(ins<26)&(gap<95),near,0)
    rim=wet&(ins>8)&(ins<18);tot=0;sh={}
    for v,k in((200,'sandy shore'),(90,'muck shore')):
        m=rim&(shore==v);sh[k]=int(m.sum());c,n=label(binary_closing(m,iterations=int(max(1,14*s)))&rim,np.ones((3,3)))
        for j in range(1,n+1):
            q=(c==j)&m;ln=q.sum()/s/s/10
            if ln>170:
                for p in spots(q,max(1,min(9,round(ln/450)))):lab.append([k,*W(*p),'shore',round(ln)])
    t=sum(sh.values()) or 1;sand=round(100*sh['sandy shore']/t)
    # shapes in the depth picture
    if l and d.max()>6:
        ds=gf(d,2.5*s)/np.maximum(gf(wet.astype(float),2.5*s),.01)*wet;mx=d.max();st=np.ones((3,3))
        def leaves(sign):
            f=[];lv=np.arange(1.2,mx,1.) if sign>0 else np.arange(mx-.6,2,-1.);prev=[]
            for q in lv:
                m=wet&((ds>q) if sign>0 else (ds<q));c,n=label(m,st);cur=[]
                for j in range(1,n+1):
                    r=c==j
                    if r.sum()/ac<.25:continue
                    if sign<0 and ins[r].min()<4:continue
                    cur.append(r)
                for r in cur:
                    e=[o for o in f if (o['m']&r).any()]
                    if sign>0:
                        if len(e)==1 and not e[0]['done'] and not any((x is not r) and (x&e[0]['m']).any() for x in cur):e[0]['m']=r;continue
                        for o in e:o['done']=1
                        f=[o for o in f if not any(o is y for y in e)] if e else f
                        f.append(dict(m=r,base=q,done=0))
                    else:
                        if e:continue
                        f.append(dict(m=r,base=q,done=0))
            return f
        H=[]
        for o in leaves(1):
            v=d*o['m'];p=np.unravel_index((gf(v,3*s)).argmax(),v.shape);H.append((v.max(),v.max()-o['base'],p))
        H.sort(key=lambda t:-t[0]);keep=[]
        for t0,pr,p in H:
            if (t0>mx*.97 or pr>=2.4) and all(np.hypot(p[0]-q[0],p[1]-q[1])/s>180 for q in keep):
                keep.append(p);lab.append(['Deepest spot' if len(keep)==1 else f'Hole, {round(t0)} ft',*W(*p),'shape',99 if len(keep)==1 else 30+pr])
        for o in leaves(-1):
            v=np.where(o['m'],ds,99);p=np.unravel_index(v.argmin(),v.shape);top=v.min();rise=o['base']-top
            if rise>=1.8:lab.append([f"Hump, {round(top)} ft",*W(*p),'shape',40+rise])
        gy,gx=np.gradient(ds,.3048*0+1/s*3.2808);sl=gf(np.hypot(gx,gy),6*s)*wet
        c=[];v=np.where(wet&(ins>12)&(ds>4),sl,0)
        while len(c)<4:
            p=np.unravel_index(v.argmax(),v.shape)
            if v[p]<.085:break
            c.append(p);lab.append(['Drop-off',*W(*p),'shape',20+v[p]*50]);yy,xx=np.ogrid[:h,:w];v[np.hypot(yy-p[0],xx-p[1])/s<420]=0
        fl=wet&(sl<.012)&(ds>3)&(ds<mx*.8)&(ins>40);c2,n=label(fl)
        for j in range(1,n+1):
            q=c2==j
            if q.sum()/ac>9:
                p=spots(q,1)[0];lab.append([f"Flat, {round(float(np.median(ds[q])))} ft",*W(*p),'shape',15+min(20,q.sum()/ac/4)])
    # what the state wrote about, with no exact place
    if i=='80003000':
        yy,xx=np.mgrid[:h,:w];zz=z0+yy/s;low=zz>49700;ed=wet&low&(abs(d-11)<.35)&(ins>60)&(tall<1);v=np.argwhere(ed)
        for t in(.25,.8):
            q=v[np.argsort(v[:,1])][int(len(v)*t)];lab.append(['Weed edge, about 11 ft',*W(*q),'plant',60])
        q=np.argwhere(wet&~low&(ins>150)&(tall<1));q=q[np.hypot(*(q-q.mean(0)).T).argmin()];lab.append(['Silty bottom',*W(*q),'muck',50])
    lab=[[t[0][0].upper()+t[0][1:]]+t[1:] for t in lab]
    # a coarse grid so a tap can say what's there
    cw=10;gw,gh=int((x1-x0)/cw)+1,int((z1-z0)/cw)+1;iy=np.minimum(((np.arange(gh)+.5)*cw*s).astype(int),h-1);ix2=np.minimum(((np.arange(gw)+.5)*cw*s).astype(int),w-1);G=np.full((h,w),'.')
    G[shore==200]='S';G[shore==90]='M'
    for k,m in cls.items():G[m]={'wild rice':'r','cattails':'c','bulrushes':'b','lily pads':'l'}.get(k,'f')
    g=''.join(G[iy][:,ix2].ravel());rle=re.sub(r'(.)\1*',lambda m:m[1]+(str(len(m[0])) if len(m[0])>1 else ''),g)
    lab.sort(key=lambda t:-t[4]*(1 if t[3]=='shape' else .02 if t[3]=='shore' else .8))
    sg=gf(np.where(shore==200,255.,np.where(shore==90,0.,128.)),1);img=np.stack([gf(pads,1),sg,gf(tall,1)],-1);img[...,0]*=255;img[...,2]*=255
    Image.fromarray(img.clip(0,255).astype('uint8')).save(L/f'd/b{i}.png',optimize=True)
    out[i]=dict(grid=[gw,cw,rle],labels=[t[:4] for t in lab],plants={k:float(v) for k,v in A.items()},year=yr if cls else None,sand=sand);print(l[4],yr if cls else '-',A,'sand shore %',sand,len(lab));print('  ',[t[0] for t in lab])
(L/'bottom.json').write_text(json.dumps(out,separators=(',',':')))
