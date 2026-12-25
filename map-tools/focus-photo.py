import json,math,time,numpy as np,io,urllib.request as u,urllib.parse as q
from PIL import Image
from concurrent.futures import ThreadPoolExecutor as T
Image.MAX_IMAGE_PIXELS=None
k=111195*math.cos(math.radians(47.04));lon=lambda x:x/k-95.25;lat=lambda y:47.25-y/111195
def get(url,p,t=100):
    for n in range(8):
        try:return u.urlopen(u.Request(url+'?'+q.urlencode(p),headers={'User-Agent':'Mozilla/5.0'}),timeout=t).read()
        except Exception as e:er=e;time.sleep(3+n*2)
    raise er
bb=lambda x0,y0,x1,y1:f'{lon(x0):.7f},{lat(y1):.7f},{lon(x1):.7f},{lat(y0):.7f}'
N='https://imagery.nationalmap.gov/arcgis/rest/services/USGSNAIPPlus/ImageServer/'
X,Y,W=14950,48150,2900
def tile(a):
    i,j=a;s=W/4;fn=f'look/air/v{i}{j}.png'
    import os
    if os.path.exists(fn):return i,j,Image.open(fn).convert('RGB')
    b=get(N+'exportImage',dict(bbox=bb(X+i*s,Y+j*s,X+i*s+s,Y+j*s+s),bboxSR=4326,imageSR=4326,size='2128,1450',adjustAspectRatio='false',format='png',f='image'));open(fn,'wb').write(b);return i,j,Image.open(io.BytesIO(b)).convert('RGB')
im=Image.new('RGB',(5800,5800))
def meta(_):
    d=json.loads(get(N+'query',dict(where='1=1',geometry=bb(15300,49700,15900,50400),geometryType='esriGeometryEnvelope',inSR=4326,outFields='*',returnGeometry='false',f='json')));return [{a:b for a,b in f['attributes'].items() if b and any(t in a.lower() for t in('name','date','year','state','res'))} for f in d.get('features',[])][:6]
def nhd(_):
    F=[]
    for a in range(2):
        d=json.loads(get('https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer/6/query',dict(where='1=1',geometry=bb(9500,44500,28000,57500),geometryType='esriGeometryEnvelope',inSR=4326,outSR=4326,outFields='*',f='geojson',resultOffset=a*2000,resultRecordCount=2000)));F+=d.get('features',[])
        if len(d.get('features',[]))<2000:break
    json.dump(F,open('look/air/nhd.json','w'));return len(F),F[0]['properties']
def roads(_):
    s,w,n,e=lat(57000),lon(9500),lat(44500),lon(18500);Q=f'[out:json][timeout:45];(way["building"]({s},{w},{n},{e});way["man_made"="pier"]({s},{w},{n},{e});way["highway"]({s},{w},{n},{e});nwr["tourism"]({s},{w},{n},{e});nwr["leisure"]({s},{w},{n},{e}););out geom;'
    for h in('overpass-api.de','overpass.kumi.systems','overpass.private.coffee'):
        try:
            d=json.loads(u.urlopen(u.Request(f'https://{h}/api/interpreter',data=q.urlencode({'data':Q}).encode(),headers={'User-Agent':'map-test/1.0'}),timeout=50).read());json.dump(d,open('look/air/osm.json','w'));from collections import Counter
            return h,Counter(next((a+'='+t[a] for a in('man_made','highway','tourism','leisure','building') if a in t),'') for t in(f.get('tags',{}) for f in d['elements']))
        except Exception as ex:r=str(ex)
    return r
with T(3) as t:
    R=[]
    for i,j,p in t.map(tile,[(i,j) for i in range(4) for j in range(4)]):im.paste(p.resize((1450,1450),Image.LANCZOS),(i*1450,j*1450))
    im.save('look/air/twins2.png');print(im.size)
    for r in R:
        try:print(r.result())
        except Exception as e:print('ERR',e)
