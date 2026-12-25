# Builds the land and depth pictures for just the Twin Lakes area, sharper than look-prep.py (which still builds every lake). x/y are the same metres as map.json.
import json,math,numpy as np,pathlib,sys
from PIL import Image,ImageDraw
from scipy.ndimage import distance_transform_edt as edt,gaussian_filter as gf,zoom
X0,X1,Y0,Y1=-3000,35000,37500,64500
FOCUS=['80003000','29015700','80003300','80003400','80003700','80003900','29024900','29024800']
out=pathlib.Path(sys.argv[1]);(out/'d').mkdir(parents=True,exist_ok=True)
L=[json.loads(l.rstrip(',\n')) for l in open('bathy/map.json') if l[0]=='{'];bgr=L.pop()
kk=111195*math.cos(math.radians(47.04))
def xy(c):a=np.array([p[:2] for p in c],float);return np.c_[(a[:,0]+95.25)*kk,(47.25-a[:,1])*111195]
def dec(r):return r if isinstance(r,np.ndarray) and r.ndim==2 else np.cumsum(np.array(r,float).reshape(-1,2),0)
def rings(f):
    o=[]
    def go(c):
        if isinstance(c[0][0],(int,float)):o.append(xy(c))
        else:[go(z) for z in c]
    go(f['geometry']['coordinates']);return o
# full-detail shores, depth lines and rivers for this area
HY=json.load(open('look/f/hydro.json'));# names follow the US Geological Survey (look/f/names.json): the state's numbers alone don't say which branch is the Shell
NAMES={'M-096-035':'Shell River','M-096-035-004':'Shell River','M-096-035-005':'Blueberry River','M-096-035-002':'Fishhook River','M-096-035-002-002':'Straight River'}
for l in L:
    if l['id'] in FOCUS:
        o=[r for f in HY if f['properties']['dowlknum']==l['id'] for r in rings(f)]
        if o:l['o']=o
        cs={}
        for f in json.load(open(f"bathy/{l['id']}.json"))['c']:
            v=f['properties'].get('abs_depth')
            if v and f['geometry']:cs.setdefault(v,[]).extend(rings(f))
        if cs:l['c']=sorted(cs.items())
        print(l['n'],[len(q) for q in l['o']],[(a,len(b)) for a,b in l['c']])
bgr['bg']=[r for f in HY if f['properties']['dowlknum'] not in FOCUS and f['properties']['wb_class'] in('Lake or Pond','Riverine polygon') for r in rings(f)[:1]]
ISL=[r for f in HY if f['properties']['wb_class']=='Riverine island' for r in rings(f)[:1]]
STR=json.load(open('look/streams.json'))['features'];parts=lambda f:[xy(c) for c in (f['geometry']['coordinates'] if f['geometry']['type']=='MultiLineString' else [f['geometry']['coordinates']])]
bgr['riv']=[p for f in STR if 'Ditch' not in (f['properties']['strm_type_desc'] or '') and 'Connector' not in (f['properties']['strm_type_desc'] or '') for p in parts(f)]
# hills: high byte + low byte, in 1/16 metre above the lowest point
dem=np.array(Image.open('look/f/dem.tif'));dem=np.where(dem<-1000,np.nan,dem);print('metres',np.nanmin(dem),np.nanmax(dem),np.isnan(dem).sum())
dem=np.nan_to_num(dem,nan=np.nanmin(dem));dem=gf(dem,1.1);im=Image.fromarray(dem).resize((1520,1080),Image.BICUBIC);dem=np.array(im);lo=float(dem.min())
q=np.round((dem-lo)*8).astype(int);Image.fromarray(np.dstack([q>>8,q&255,q*0]).astype('uint8')).save(out/'hills.png',optimize=True)
# land: R forest, G pine share, B farm ; water picture: R open water, G marsh, B town
p=Image.open('look/f/lc.png').convert('RGB');a=np.array(p).astype(int);PAL={11:(70,107,159),21:(222,197,197),22:(217,146,130),23:(235,0,0),24:(171,0,0),31:(179,172,159),41:(104,171,95),42:(28,95,44),43:(181,197,143),52:(204,184,121),71:(223,223,194),81:(220,217,57),82:(171,108,40),90:(184,217,235),95:(108,159,184)}
K=list(PAL);D=np.stack([((a-np.array(PAL[k]))**2).sum(-1) for k in K],-1);c=np.array(K)[D.argmin(-1)];print('worst colour match',D.min(-1).max(),{k:round(float((c==k).mean())*100,1) for k in K})
H,W=c.shape;sx=W/(X1-X0);sy=H/(Y1-Y0);f=lambda m:(np.clip(gf(m.astype(float),.6),0,1)*255).astype('uint8')
S=2;wm=Image.new('L',(W*S,H*S));dr=ImageDraw.Draw(wm);P=lambda q:[((x-X0)*sx*S,(y-Y0)*sy*S) for x,y in q]
for r in bgr['riv']:
    dr.line(P(dec(r)),fill=150,width=1)
for r in bgr['bg']:
    z=P(dec(r)); 
    if len(z)>2: dr.polygon(z,fill=255)
for r in ISL:dr.polygon(P(r),fill=0)
def rast(rings,w,h,ox,oy,s):
    m=np.zeros((h,w),bool)
    for r in rings:
        z=[((x-ox)*s,(y-oy)*s) for x,y in dec(r)]
        if len(z)<3: continue
        t=Image.new('1',(w,h));ImageDraw.Draw(t).polygon(z,fill=1);m^=np.array(t)
    return m
wa=np.array(wm);meta={}
ALL=[(l['id'],r) for l in L for r in l['o'][:1]]+[('',r) for r in bgr['bg']]
ALL=[(i,p,p.min(0),p.max(0)) for i,p in((i,dec(r)) for i,r in ALL)];RV=[(p,p.min(0),p.max(0)) for p in map(dec,bgr['riv'])]
# lakes you can fish as one: their shores touch or nearly touch (pairs.py)
JOIN=[('Twin Lakes',['80003000','29015700'])];L=[l for l in L if l['id'] in FOCUS]
BY={l['id']:l for l in L}
for n,ids in JOIN:
    ms=[BY[i] for i in ids];seen={}
    for m in ms:
        for k,v in m['seen'].items():
            if v>=m['last']-8:seen[k]=9999
    L=[l for l in L if l['id'] not in ids]+[dict(ms[0],n=n,max=max(m['max'] for m in ms),seen=seen,last=0,rules=any(m['rules'] for m in ms),r=[list(x) for x in {tuple(q) for m in ms for q in m['r']}],parts=ms)]
def one(l):
    ms=l.get('parts') or [l];R=[one_(m,ms,l) for m in ms];_,dep,m,*b=R[0]
    for q in R[1:]: dep=np.maximum(dep,q[1]);m=m|q[2]
    x0,y0,x1,y1=b;o=R[0][-1];save(l,dep,m,OTH[l['id']]);return l,dep,m,x0,y0,x1,y1
OTH={}
def smooth(dep,m,cs):
    """Fill between the state's depth lines like a stretched sheet. It can't rise above or dip below the lines on
    either side, so it adds no bumps, and the in-between lines curve evenly. The deepest basin becomes a smooth bowl."""
    import scipy.sparse as sp
    from scipy.sparse.linalg import cg
    fix=m&(edt(m)<1.5);v=np.zeros(m.shape);basin=m.copy()
    for d,n in cs:
        k=n&(edt(n)<1.5);fix|=k;v[k]=d
    basin=cs[-1][1]&~fix;top=float(cs[-1][0]);un=m&~fix
    def solve(un,v,src,x0):
        ix=-np.ones(un.shape,int);ix[un]=np.arange(un.sum());r,c=np.nonzero(un);n=len(r);b=src[un].astype(float);R=[];C=[]
        for dr,dc in((0,1),(0,-1),(1,0),(-1,0)):
            j=ix[r+dr,c+dc];k=j>=0;R.append(np.nonzero(k)[0]);C.append(j[k]);b[~k]+=v[r[~k]+dr,c[~k]+dc]
        R=np.concatenate(R);C=np.concatenate(C);A=sp.csr_matrix((-np.ones(len(R)),(R,C)),(n,n))+sp.diags(np.full(n,4.))
        x,info=cg(A,b,x0=x0[un],rtol=2e-5,maxiter=2500,M=sp.diags(np.full(n,.25)));o=v.copy();o[un]=x;return o,info
    a,i1=solve(un,v,np.zeros(m.shape),dep)
    if basin.any() and dep.max()>top+.3:
        z=np.zeros(m.shape);u,i2=solve(basin,z,np.full(m.shape,1e-3),np.maximum(dep-top,0));a=a+u/max(u.max(),1e-9)*(dep.max()-top-.1)*basin
    f=np.where(m,a,-.12*np.minimum(edt(~m),30));a=np.minimum(gf(f,2.4),dep.max()-.1);k=fix;e=np.abs(a-v)[k];print('off the state lines, ft: middle %.2f, 95%% %.2f, worst %.2f'%(np.median(e),np.percentile(e,95),e.max()),'deepest %.1f was %.1f'%(a[m].max(),dep.max()),'solver',i1)
    return np.clip(a,.05,None)*m
def save(l,dep,m,oth):
    sd=gf(np.clip(128+(edt(m)-edt(~m))*3,0,255).astype(float),1.6);sd=np.where(m,np.maximum(sd,128),np.minimum(sd,127))
    v=np.clip(np.round(dep*320),0,16383).astype(int)*m;Image.fromarray(np.dstack([v>>6,sd,np.where(m,v&63,oth)]).astype('uint8')).save(out/f"d/{l['id']}.png",optimize=True)
def one_(l,ms,G):
    pts=np.vstack([dec(r) for m in ms for r in m['o']]);x0,y0=pts.min(0);x1,y1=pts.max(0);pad=.12*max(x1-x0,y1-y0)
    x0-=pad;y0-=pad;x1+=pad;y1+=pad;s=(800 if len(ms)==1 else 1100)/max(x1-x0,y1-y0);w,h=int((x1-x0)*s),int((y1-y0)*s)
    m=rast(l['o'],w,h,x0,y0,s);cs=[(d,rast(r,w,h,x0,y0,s)&m) for d,r in l['c'] if any(len(q)>3 for q in r)]
    dep=np.zeros((h,w));prev,dp=m,0.
    mx=l['max'] or 10
    for i in range(len(cs)+1):
        if i<len(cs): d,n=cs[i];ring=prev&~n;a1=edt(prev);a2=edt(~n) if n.any() else a1*0+1e9;t=a1/np.maximum(a1+a2,1e-6);dep[ring]=dp+(d-dp)*t[ring];prev,dp=n,float(d)
        else:
            top=min(mx,dp+(5 if cs else mx));a1=edt(prev);dep[prev]=dp+(top-dp)*(a1/max(1,a1.max()))[prev]
    # every other lake and stream that shows in this close-up
    o=Image.new('L',(w,h));q=ImageDraw.Draw(o);on=lambda a,b:b[0]>x0 and a[0]<x0+w/s and b[1]>y0 and a[1]<y0+h/s;PX=lambda p:[((x-x0)*s,(y-y0)*s) for x,y in p]
    for p,a,b in RV:
        if on(a,b): q.line(PX(p),fill=255,width=max(1,round(14*s)))
    for i,p,a,b in ALL:
        if i not in [m['id'] for m in ms] and on(a,b) and len(p)>2: q.polygon(PX(p),fill=255)
    oth=gf(np.array(o,float),.7).astype('uint8')
    if not cs:dep=m*4.5   # no state depth map: flat bottom, so the page never draws depth lines it made up
    dep=smooth(dep,m,cs) if cs else dep;OTH[G['id']]=oth
    return l,dep,m,x0,y0,x0+w/s,y0+h/s
# lakes don't depend on each other, so four at a time (numpy lets threads overlap)
from concurrent.futures import ThreadPoolExecutor
al=np.zeros((H,W),'uint8')
for l,dep,m,x0,y0,x1,y1 in ThreadPoolExecutor(4).map(one,L):
    meta[l['id']]=[round(v) for v in(x0,y0,x1,y1)]+[l['n'],l['near'],l['max'],int(any(len(q)>5 for _,r in l['c'] for q in r)),[k for k,v in l['seen'].items() if v>=l['last']-8],l['r'],int(bool(l['rules']))]+([[[m['n'],m['max'],*[round(float(v)) for v in (lambda q:[*q.min(0),*q.max(0)])(np.vstack([dec(r) for r in m['o']]))]] for m in l['parts']]] if 'parts' in l else [])
    e=np.array([(x0-X0)*sx,(y0-Y0)*sy,(x1-X0)*sx,(y1-Y0)*sy]).round().astype(int);z=np.array(Image.fromarray(np.clip(dep*5,0,255).astype('uint8')).resize((max(1,e[2]-e[0]),max(1,e[3]-e[1])),Image.BOX));v=al[e[1]:e[3],e[0]:e[2]];np.maximum(v,z,out=v)
    b=np.array([(x0-X0)*sx*S,(y0-Y0)*sy*S,(x1-X0)*sx*S,(y1-Y0)*sy*S]).round().astype(int)
    k=np.array(Image.fromarray((m*255).astype('uint8')).resize((max(1,b[2]-b[0]),max(1,b[3]-b[1])),Image.BOX));v=wa[b[1]:b[3],b[0]:b[2]];np.maximum(v,k,out=v)
wa=np.array(Image.fromarray(wa).resize((W,H),Image.BOX))
sv=lambda x,n:Image.fromarray(np.dstack(x)).save(out/n,quality=82,method=6)
sv([f(np.isin(c,[41,42,43,90])),f(np.isin(c,[42]))//1+f(c==43)//2+f(c==90)//3,f(np.isin(c,[81,82]))],'land.webp')
sv([wa,f(np.isin(c,[90,95])),f(np.isin(c,[22,23,24]))],'water.webp')
Image.fromarray(al).save(out/'depth.png',optimize=True)
# the Shell River: one sharp picture, and centre lines for every named river, running downstream
by={}
for f in STR:
    n=NAMES.get(f['properties']['kittle_nbr'])
    if n and 'Connector' not in (f['properties']['strm_type_desc'] or ''):
        for p in parts(f):
            p=p[::-1]
            if f['properties']['kittle_nbr']=='M-096-035' and p[0][0]<12000:   # the west branch is the Kettle until the Blueberry joins it
                j=int(np.hypot(*(p-[9092,53670]).T).argmin());by.setdefault('Kettle River',[]).append(p[:j+1]);by.setdefault('Blueberry River',[]).append(p[j:])
            else:by.setdefault(n,[]).append(p)
for f in json.load(open('look/f/names.json'))['features']:
    if f['properties']['gnis_name']=='Stocking Creek':by.setdefault('Stocking Creek',[]).extend(p for p in parts(f) if p[:,1].mean()<52996)   # south of that it is only a line down the middle of Stocking Lake
def cut(p):
    ok=(p[:,0]>X0+1500)&(p[:,0]<X1-1500)&(p[:,1]>Y0+1500)&(p[:,1]<Y1-1500);o=[];c=[]
    for a,b in zip(p,ok):
        if b:c.append(a)
        elif len(c)>1:o.append(np.array(c));c=[]
        else:c=[]
    return o+([np.array(c)] if len(c)>1 else [])
rivers=[[n,[round(v,1) for v in p.ravel()]] for n in by for q in sorted(by[n],key=lambda a:a[0][0]) for p in cut(q)]
for n,p in rivers:a=np.array(p).reshape(-1,2);print(n,round(float(np.hypot(*np.diff(a,axis=0).T).sum()/1609),2),'mi',a[0].round(),a[-1].round())
nr=json.load(open('look/near.json'));rp=[r for f in nr[0]['features'] if f['properties']['wb_class']=='Riverine polygon' for r in rings(f)]
al_=np.vstack(rp);x0,y0=al_.min(0)-150;x1,y1=al_.max(0)+150;s=1900/(x1-x0);w,h=1900,int((y1-y0)*s);A=lambda p:[((x-x0)*s,(y-y0)*s) for x,y in p];m=np.zeros((h,w),bool)
for p in rp:
    t=Image.new('1',(w,h));ImageDraw.Draw(t).polygon(A(p),fill=1);m^=np.array(t)
o=Image.new('L',(w,h));q=ImageDraw.Draw(o)
for i,p,a,b in ALL:
    if len(p)>2 and b[0]>x0 and a[0]<x1 and b[1]>y0 and a[1]<y1 and not m[min(h-1,max(0,int((p[:,1].mean()-y0)*s))),min(w-1,max(0,int((p[:,0].mean()-x0)*s)))]: q.polygon(A(p),fill=255)
Image.fromarray(np.dstack([m*7,np.clip(128+(edt(m)-edt(~m))*4,0,255),gf(np.array(o,float),.7)*(~m)]).astype('uint8')).save(out/'d/shell.png',optimize=True)
meta['shell']=[round(v) for v in(x0,y0,x0+w/s,y0+h/s)]+['Shell River','Menahga',None,0,[],[],0]
# trees: the three commonest kinds in each square, from Forest Service weights (trees.py)
def tr(c):
    a=np.array(Image.open(f'look/f/trees/{c}.tif')).astype(float);a[~np.isfinite(a)|(a<0)|(a>1e6)]=0;return a
T={str(c):tr(c) for c in(746,743,741,375,105,125,129,12,94,95,71,823,833,809,318,316,951,543,544,701,972,241)};KIND=[[746,743,741],[375],[823],[833,809],[318,316,951,701],[543,544,972],[125],[105,129],[12,94,95,241],[71]]
g=np.stack([gf(sum(T[str(c)] for c in k),.8) for k in KIND]);g=g.reshape(10,432,2,608,2).sum((2,4));tot=g.sum(0);avg=g.sum((1,2));g=np.where(tot>1,g,avg[:,None,None]);od=np.argsort(-g,0)[:3];v=np.take_along_axis(g,od,0);v/=v.sum(0)
Image.fromarray(np.dstack([od[0]|od[1]<<4,v[0]*255,od[2]|(np.round(v[1]/np.maximum(v[1]+v[2],1e-9)*15).astype(int)<<4)]).astype('uint8')).save(out/'trees.png',optimize=True)
print('kinds, share of weight',(avg/avg.sum()*100).round(1))
json.dump(dict(rivers=rivers,box=[X0,Y0,X1,Y1],low=lo,step=.125,lakes=meta),open(out/'look.json','w'))
