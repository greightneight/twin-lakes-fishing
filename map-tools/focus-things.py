# Roads (OpenStreetMap), buildings (USA Structures, FEMA), and where streams enter and leave each lake. Writes look/air/things.json.
import json,math,numpy as np
from PIL import Image
from shapely.geometry import Polygon,LineString,Point,MultiPoint
from shapely.ops import unary_union,linemerge
kk=111195*math.cos(math.radians(47.04));xy=lambda c:[((p[0]+95.25)*kk,(47.25-p[1])*111195) for p in c]
FOC={'80003000':'Lower Twin','29015700':'Upper Twin','80003300':'Bill','80003400':'Blueberry','80003700':'Stocking','80003900':'Spirit','29024900':'Hinds','29024800':'Lord'}
polys=lambda g:[g['coordinates']] if g['type']=='Polygon' else g['coordinates']
lk={FOC[f['properties']['dowlknum']]:unary_union([Polygon(xy(p[0])).buffer(0) for p in polys(f['geometry'])]) for f in json.load(open('look/f/hydro.json')) if f['properties']['dowlknum'] in FOC}
osm=json.load(open('look/air/osm.json'))['elements'];W={'primary':11,'secondary':10,'tertiary':8,'unclassified':7,'residential':6,'service':4,'track':3}
roads=[]
for f in osm:
    t=f.get('tags',{})
    if t.get('highway') in W and 'geometry' in f:
        l=LineString(xy([(p['lon'],p['lat']) for p in f['geometry']])).simplify(1.2)
        roads.append([W[t['highway']],int(t.get('surface','') in('gravel','dirt','unpaved','ground','sand') or t['highway'] in('track',)),[round(v,1) for p in l.coords for v in p]])
B=[]
for f in json.load(open('look/air/fema.json')):
    if not f['geometry']:continue
    for p in polys(f['geometry']):
        q=Polygon(xy(p[0])).buffer(0)
        if q.is_empty or q.area<18:continue
        r=list(q.minimum_rotated_rectangle.exterior.coords);a,b=math.dist(r[0],r[1]),math.dist(r[1],r[2]);i=0 if a>=b else 1
        an=math.atan2(r[i+1][1]-r[i][1],r[i+1][0]-r[i][0]);c=q.minimum_rotated_rectangle.centroid
        B.append([round(c.x,1),round(c.y,1),round(max(a,b),1),round(min(a,b),1),round(an,3)])
print(len(roads),'roads',len(B),'buildings; within 60 m of a lake:',sum(any(l.distance(Point(b[0],b[1]))<60 for l in lk.values()) for b in B))
X0,X1,Y0,Y1=-3000,35000,37500,64500;D=np.array(Image.open('look/f/dem.tif'));H=lambda p:float(D[min(1455,max(0,int((p[1]-Y0)/(Y1-Y0)*1456))),min(2047,max(0,int((p[0]-X0)/(X1-X0)*2048)))])
out=[]
for f in json.load(open('look/streams.json'))['features']:
    ty=f['properties']['strm_type_desc'] or ''
    if 'Connector' in ty:continue
    g=f['geometry']
    for c in(g['coordinates'] if g['type']=='MultiLineString' else [g['coordinates']]):
        l=LineString(xy(c)[::-1])   # state lines run uphill, so turn them round
        for n,p in lk.items():
            if l.distance(p)>40:continue
            a,b=Point(l.coords[0]),Point(l.coords[-1]);A,Z=p.distance(a)<60,p.distance(b)<60
            far=l.coords[-1] if A else l.coords[0];e=a if A else b
            out.append((n,'out' if A and not Z else 'in' if Z and not A else 'both' if A and Z else 'pass',round(e.x),round(e.y),ty,f['properties']['kittle_nbr'],round(l.length),'lake %.1f far %.1f'%(H((p.representative_point().x,p.representative_point().y)),H(far))))
for o in sorted(out):print(o)
piers=[[round(v,1) for p in xy([(q['lon'],q['lat']) for q in f['geometry']]) for v in p] for f in osm if f.get('tags',{}).get('man_made')=='pier' and 'geometry' in f]
print('piers',[(round(p[0]),round(p[1]),next((n for n,l in lk.items() if l.distance(Point(p[0],p[1]))<60),'')) for p in piers])
for f in osm:
    t=f.get('tags',{})
    if any(a in t for a in('tourism','leisure')) and t.get('name'):print(t.get('name'),t.get('tourism') or t.get('leisure'),[round(v) for v in xy([(f['geometry'][0]['lon'],f['geometry'][0]['lat'])] if 'geometry' in f else [(f['lon'],f['lat'])] if 'lon' in f else [(-95,47)])[0]])
json.dump(dict(roads=roads,build=B,piers=piers),open('look/air/things.json','w'))
