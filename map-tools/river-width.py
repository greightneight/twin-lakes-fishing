# Adds bank distances to app/look/look.json, so streams draw bank to bank. For each centre line point: metres to the left and right bank.
# Banks are the state's river outlines (wb_class "Riverine polygon"). 0,0 means the state has no outline there, so the page draws a thin line.
# Run after focus-prep.py:  python map-tools/river-width.py
import json,math,pathlib,numpy as np
from scipy.ndimage import gaussian_filter1d as g1
R=pathlib.Path(__file__).resolve().parent;F=R.parent/'app/look/look.json';K=111195*math.cos(math.radians(47.04))
J=json.load(open(F));polys=[]
for f in json.load(open(R/'focus-inputs/hydro.json')):
    if f['properties']['wb_class']!='Riverine polygon':continue
    g=f['geometry'];ps=[g['coordinates']] if g['type']=='Polygon' else g['coordinates']
    for p in ps:
        e=[]
        for ring in p:
            a=np.array([q[:2] for q in ring],float);a=np.c_[(a[:,0]+95.25)*K,(47.25-a[:,1])*111195];e.append(np.c_[a[:-1],a[1:]])
        e=np.vstack(e);polys.append((e,e[:,[0,2]].min(),e[:,[0,2]].max(),e[:,[1,3]].min(),e[:,[1,3]].max()))
print(len(polys),'river outlines');CAP=110
def cast(p,n,e):   # distance along n from p to the first bank
    a=e[:,:2]-p;d=e[:,2:]-e[:,:2];c=n[0]*d[:,1]-n[1]*d[:,0];ok=abs(c)>1e-9;c=np.where(ok,c,1)
    t=(a[:,0]*d[:,1]-a[:,1]*d[:,0])/c;u=(a[:,0]*n[1]-a[:,1]*n[0])/c;t=t[ok&(u>=0)&(u<=1)&(t>1e-6)];return t
for r in J['rivers']:
    p=np.array(r[1]).reshape(-1,2);w=np.zeros((len(p),2));t=np.gradient(p,axis=0) if len(p)>1 else p*0;t/=np.maximum(np.hypot(*t.T),1e-9)[:,None];n=np.c_[-t[:,1],t[:,0]]
    for i,q in enumerate(p):
        for e,x0,x1,y0,y1 in polys:
            if not(x0<=q[0]<=x1 and y0<=q[1]<=y1):continue
            a=cast(q,n[i],e);b=cast(q,-n[i],e)
            if len(a)%2 and len(b):w[i]=min(a.min(),CAP),min(b.min(),CAP);break
    if (w.sum(1)>0).mean()<.3 or len(p)<20:w[:]=0   # a creek's last few points sit inside the river it joins: not its own banks
    has=w.sum(1)>0
    # on a bend, the inside bank can't reach past the centre of the curve, or the drawing folds over itself
    if len(p)>4:
        s=np.r_[0,np.cumsum(np.hypot(*np.diff(p,axis=0).T))];th=g1(np.unwrap(np.arctan2(t[:,1],t[:,0])),2);k=np.gradient(th,np.maximum(s,s+np.arange(len(s))*1e-6))
        rad=.85/np.maximum(abs(k),1e-4);w[:,0]=np.where(k>0,np.minimum(w[:,0],rad),w[:,0]);w[:,1]=np.where(k<0,np.minimum(w[:,1],rad),w[:,1])
        if has.any():
            m=g1(has.astype(float),2);w=np.c_[g1(w[:,0]*has,2),g1(w[:,1]*has,2)]/np.maximum(m,1e-6)[:,None]*has[:,None]
    full=w.sum(1)[has];print(r[0],len(p),'points,',f'{has.mean():.0%} with banks,','width m: median %.0f, 90%% %.0f'%(np.median(full),np.percentile(full,90)) if has.any() else 'no outline')
    del r[2:];r.append([round(v) for v in w.ravel()])
json.dump(J,open(F,'w'),separators=(',',':'));print(F.stat().st_size)
