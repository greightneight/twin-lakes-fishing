# Downloads sharper land, height, tree and stream data for just the Twin Lakes area. Run from a work folder; writes look/f/.
import io,json,math,urllib.request as u,urllib.parse as q
from PIL import Image
from concurrent.futures import ThreadPoolExecutor as T
X0,X1,Y0,Y1=-3000,35000,37500,64500
k=111195*math.cos(math.radians(47.04));lon=lambda x:x/k-95.25;lat=lambda y:47.25-y/111195;bb=f'{lon(X0):.6f},{lat(Y1):.6f},{lon(X1):.6f},{lat(Y0):.6f}'
def get(url,p=None):return u.urlopen(u.Request(url+('?'+q.urlencode(p) if p else ''),headers={'User-Agent':'Mozilla/5.0'}),timeout=100).read()
# These servers keep pixels square in degrees and quietly widen the area if the picture's shape doesn't match, which stretches the map.
# So ask for a picture with the same shape as the area in degrees, then squeeze it to the size we want.
wide=lambda h:round(h*((X1-X0)/k)/((Y1-Y0)/111195))
def save(fn,b,w,h,how):
    a=Image.open(io.BytesIO(b));assert a.size==(wide(h),h),a.size;a.resize((w,h),how).save(fn)
S='https://imagery.geoplatform.gov/iipp/rest/services/Vegetation/USFS_FIA_BIGMAP_AboveGroundBiomass/ImageServer/'
SP=[746,743,741,375,105,125,129,12,94,95,71,823,833,809,318,316,951,543,544,701,972,241]
F=json.loads(get(S+'query',dict(where='spcd in (%s)'%','.join(map(str,SP)),outFields='objectid,spcd',returnGeometry='false',f='json')));R={int(f['attributes']['spcd']):f['attributes']['objectid'] for f in F['features']}
def tree(s):
    for n in range(3):
        try:save(f'look/f/trees/{s}.tif',get(S+'exportImage',dict(bbox=bb,bboxSR=4326,imageSR=4326,size=f'{wide(864)},864',format='tiff',pixelType='F32',interpolation='RSP_NearestNeighbor',mosaicRule=json.dumps({'mosaicMethod':'esriMosaicLockRaster','lockRasterIds':[R[s]]}),f='image')),1216,864,Image.NEAREST);return s,'ok'
        except Exception as e:err=str(e)
    return s,err
def dem(_):save('look/f/dem.tif',get('https://elevation.nationalmap.gov/arcgis/rest/services/3DEPElevation/ImageServer/exportImage',dict(bbox=bb,bboxSR=4326,imageSR=4326,size=f'{wide(1456)},1456',format='tiff',pixelType='F32',interpolation='RSP_BilinearInterpolation',f='image')),2048,1456,Image.BOX);return 'dem'
def lc(_):open('look/f/lc.png','wb').write(get('https://www.mrlc.gov/geoserver/mrlc_display/NLCD_2021_Land_Cover_L48/wms',dict(service='WMS',version='1.1.1',request='GetMap',layers='NLCD_2021_Land_Cover_L48',styles='',srs='EPSG:4326',bbox=bb,width=1368,height=972,format='image/png')));return 'lc'
def names(_):
    d=json.loads(get('https://hydro.nationalmap.gov/arcgis/rest/services/nhd/MapServer/6/query',dict(where="gnis_name is not null",geometry=bb,geometryType='esriGeometryEnvelope',inSR=4326,outSR=4326,outFields='gnis_name',f='geojson',resultRecordCount=2000)));json.dump(d,open('look/f/names.json','w'));return 'names',len(d.get('features',[])),str(d)[:200]
with T(12) as t:
    A=[t.submit(f,0) for f in(dem,lc,names)]+[t.submit(tree,s) for s in SP]
    for a in A:
        try:print(a.result())
        except Exception as e:print('ERR',e)
