"""Gera o relevo, a textura do vídeo e o mapa local da página a partir dos dados abertos."""
from pathlib import Path
from collections import defaultdict
import math
import json
import mapbox_vector_tile
from PIL import Image, ImageDraw
from scipy.ndimage import gaussian_filter, distance_transform_edt, map_coordinates
import numpy as np

D=Path('.work')
D.mkdir(exist_ok=True)
SOURCE=Path(__file__).parent/'insumos'
N=800
W,H=6*N,5*N
X,Y=6283,9254
def project(lon,lat):
    return ((lon+180)/360*16384-X, (1-math.asinh(math.tan(math.radians(lat)))/math.pi)*8192-Y)
def routes():
    out={}
    for name in ['geriba','ferradurinha','porto','pedras','orla']:
        r=json.loads((SOURCE/f'{name}.json').read_text(encoding='utf-8'))['routes'][0]
        out[name]=np.array([project(-41.9039611,-22.7708633)]+[project(*pair) for pair in r['geometry']['coordinates']])
    return out

if __name__ == '__main__':
    layers=defaultdict(list)
    for file in SOURCE.glob('14_*.pbf'):
        _,x,y=map(int,file.stem.split('_'))
        tile=mapbox_vector_tile.decode(file.read_bytes(),default_options={'y_coord_down':True})
        for l in ['water','landcover','building','transportation']:
            for f in tile.get(l,{}).get('features',[]):
                kind=f['properties'].get('class')
                geom=f['geometry']
                shapes=geom['coordinates']
                if not geom['type'].startswith("Multi"): shapes=[shapes]
                for shape in shapes:
                    if 'Polygon' in geom['type']:shape=shape[0]
                    if len(shape)>1:
                        pts=[(round((x-X+u/4096)*N),round((y-Y+v/4096)*N)) for u,v in shape]
                        layers[l].append((kind,pts))
    def dem(x,y):
        data=np.array(Image.open(SOURCE/f'12_{x}_{y}.png'),dtype=np.float32)
        return data[:,:,0]*256+data[:,:,1]+data[:,:,2]/256-32768
    raw=np.block([[dem(x,y) for x in range(1570,1573)] for y in range(2313,2315)])
    y,x=np.mgrid[0:5:501j,0:6:601j].astype('f')
    terrain=map_coordinates(raw,[(y+2)*64-.5,(x+3)*64-.5],order=3)
    water=Image.new('L',(W,H))
    draw=ImageDraw.Draw(water)
    for k,pts in layers['water']: draw.polygon(pts,255)
    atsea=np.array(water.resize((601,501)))>128
    distance=distance_transform_edt(atsea)
    land=gaussian_filter(np.maximum(terrain,0)*(~atsea),.65)*(~atsea)
    np.save(D/'elevation.npy',land.astype('f'))
    sand=np.clip(1-distance/25,0,1)
    blue=np.array([22,118,133])
    cyan=np.array([109,209,194])
    ocean=Image.fromarray((blue[None,None,:]+(cyan-blue)[None,None,:]*sand[:,:,None]**2).astype('uint8')).resize((W,H))
    im=Image.new('RGB',(W,H),'#dfd5b6')
    pen=ImageDraw.Draw(im)
    for k,pts in layers['landcover']:
        pen.polygon(pts,{'wood':'#83aa7d','grass':'#b7c88d','rock':'#c4bb9d','sand':'#ffe6ac'}.get(k,'#a4bd86'))
    for k,pts in layers['building']:pen.polygon(pts,'#c4ae96')
    for k,pts in layers['transportation']:
        pen.line(pts,'#fbf8e7',width={'primary':9,'tertiary':6,'path':2,'service':2}.get(k,4),joint='curve')
    im.paste(ocean,mask=water)
    im.save(D/'buzios.png')
    # Mesmo recorte para a textura de fundo e as linhas SVG da página.
    region=(1.19,1.56,3.30,3.48)
    y,x=np.gradient(land)
    light=np.clip((y*.021+x*.016),-.19,.11)
    layer=Image.fromarray(((1+light)*180).astype('uint8')).resize((W,H))
    crop=tuple(round(n*N) for n in region)
    lit=np.array(im.crop(crop))*np.array(layer.crop(crop))[:,:,None].astype('f')/180
    base=Image.fromarray(lit.clip(0,255).astype('uint8'))
    base.save('assets/buzios.webp',quality=90)
    info={}
    for key,pts in routes().items():
        pos=((pts-region[:2])*N).round().astype('i')
        info[key]=' '.join(f'{a},{b}' for a,b in pos)
        print(key, pos[0],pos[-1])
    print(base.size)
    Path('rotas.js').write_text("const routePoints = "+json.dumps(info,indent=2)+";\n",encoding='utf8')

