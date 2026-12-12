"""Render do passeio 3D com relevo real, câmera em perspectiva e edição de fotos."""
import sys,math,subprocess
from pathlib import Path
from functools import lru_cache
import numpy as np
import moderngl as gl
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
from scipy.ndimage import map_coordinates
from imageio_ffmpeg import get_ffmpeg_exe
from terreno import routes,D,SOURCE
from trilha import compose

PREVIEW='--preview' in sys.argv
W,H=(960,540) if PREVIEW else (1920,1080)
S=W/1920
FPS=24
A=Path('assets')
C=gl.create_standalone_context()
canvas=C.simple_framebuffer((W,H))
canvas.use()
P=C.program(vertex_shader="""
#version 330
in vec3 pos;
in vec3 normal;
uniform mat4 camera;
out vec2 uv;
out float light;
out float distanceCam;
void main(){
    gl_Position=camera*vec4(pos,1.);
    distanceCam=gl_Position.w;
    uv=vec2(pos.x/6.,pos.y/5.);
    light=dot(normal,normalize(vec3(-.5,-.45,.82)));
}
""",fragment_shader="""
#version 330
in vec2 uv;
in float light;
in float distanceCam;
uniform sampler2D tex;
uniform float clock;
out vec4 color;
void main(){
    vec3 surf=texture(tex,uv).rgb;
    vec3 rgb=surf*(.72+.34*light);
    if(surf.b-surf.r>.19){
        float a=sin(uv.x*1350.+sin(uv.y*230.)*3.+clock*2.);
        float b=sin(uv.y*2200.+cos(uv.x*390.)*3.-clock*3.);
        rgb+=.025*a*b+.025*pow(max(0.,a*b),4.);
    }
    float fog=smoothstep(.9,3.2,distanceCam)*.42;
    float edge=min(min(uv.x,1.-uv.x),min(uv.y,1.-uv.y));
    color=vec4(mix(vec3(.20,.55,.60),mix(rgb,vec3(.86,.93,.89),fog),smoothstep(0.,.13,edge)),1.);
}
""")
terrain=np.load(D/'elevation.npy')*1.86/2255
y,x=np.mgrid[0:5:501j,0:6:601j].astype('f')
dy,dx=np.gradient(terrain,.01)
normals=np.dstack((-dx,-dy,np.ones_like(dx)))
normals/=np.linalg.norm(normals,axis=2)[:,:,None]
verts=np.dstack((x,y,terrain,normals)).astype('f')
indices=np.arange(x.size).reshape(x.shape)[:-1,:-1].reshape(-1,1)+np.array([0,1,601,601,1,602])
mesh=C.vertex_array(P,[(C.buffer(verts),'3f 3f','pos','normal')],C.buffer(indices.astype('i')))
im=Image.open(D/'buzios.png')
tex=C.texture(im.size,3,im.tobytes())
tex.build_mipmaps()
tex.anisotropy=4
tex.use()
paths=routes()
def normalize(v):return v/np.linalg.norm(v)
def smooth(t):
    t=min(1,max(0,t))
    return t*t*(3-2*t)
def perspective(focus,dist,az,tilt):
    direction=np.array([math.sin(az)*math.sin(tilt),math.cos(az)*math.sin(tilt),math.cos(tilt)])
    eye=focus+dist*direction
    right=normalize(np.cross(direction,[0,0,1]))
    up=np.cross(right,direction)
    view=np.eye(4)
    view[:3,:3]=[right,up,direction]
    view[:3,3]=-view[:3,:3]@eye
    return np.array([[1.24,0,0,0],[0,1.24*W/H,0,0],[0,0,-1.001,-.025],[0,0,-1,0]])@view
def elevate(pts):
    return np.column_stack((pts,map_coordinates(terrain,[pts[:,1]*100,pts[:,0]*100]),np.ones(len(pts))))
def project(mat,pts):
    converted=elevate(np.asarray(pts))@mat.T
    return (1+converted[:,:2]/converted[:,3:4]*[1,-1])*[W*.5,H*.5]
def fontpath(name,w):
    path=D/(name+'.ttf')
    if not path.exists():
        font=TTFont(A/(name+'.woff2'))
        axes={a.axisTag:a for a in font['fvar'].axes}
        instance=instantiateVariableFont(font,{'wght':w,**({'opsz':94} if 'opsz' in axes else {})})
        instance.flavor=None
        instance.save(path)
    return str(path)
fonts=[fontpath('fraunces',350),fontpath('fraunces-italic',350),fontpath('inter-tight',540)]
@lru_cache(None)
def font(id,size):return ImageFont.truetype(fonts[id],max(1,round(size*S)))
def p(v):return int(v*S)
def box(x,y,w,h):return (p(x),p(y),p(x+w),p(y+h))
cream='#fff8e8'
pine='#173f3b'
accent='#df6438'
@lru_cache(2)
def photo(f):
    return Image.open(A/f if isinstance(f,str) else SOURCE/f'{f}.jpg').convert('RGB')
def gradient(bottom,alpha):
    arr=(np.linspace(0,1,bottom)**1.32*alpha).astype('uint8')
    return Image.fromarray(arr[:,None]).resize((W,bottom))
shade=gradient(p(600),214)
shade2=gradient(p(535),225)
def vignette(img,mask):
    img.paste((10,29,26),(0,H-mask.height,W,H),mask)
def caption(img,pre,title,alpha=1):
    if not pre:return
    d=ImageDraw.Draw(img)
    d.line((p(112),p(827),p(175),p(827)),fill=cream,width=p(3))
    d.text((p(200),p(828)),pre.upper(),font=font(2,30),fill=cream,anchor='lm')
    d.text((p(105),p(930)),title,font=font(0,106),fill=cream,anchor='lm')
def slide(f,u,pre,title,j):
    src=photo(f)
    iw,ih=src.size
    scale=min(iw/W,ih/H)/(1.024+.077*(u if j%2==0 else 1-u))
    x0=(iw-W*scale)*(.27+.45*u)
    y0=(ih-H*scale)*(.49 if f!='cafe.webp' else .60)
    img=src.transform((W,H),Image.Transform.AFFINE,(scale,0,x0,0,scale,y0),Image.Resampling.BILINEAR)
    vignette(img,shade)
    caption(img,pre,title)
    return img
def pin(d,xy,name,main=False,above=True,align=0):
    x,y=map(int,xy)
    fill=pine if main else cream
    ink=cream if main else pine
    font1=font(2,34)
    w=int(d.textlength(name,font=font1))+p(57)
    dx=int(align*w*.5)
    xl=max(p(19),min(x-w//2+dx,W-w-p(19)))
    y1=y-p(100) if above else y+p(32)
    d.line((x,y,x,y1+p(34)),fill=pine,width=p(4))
    r=p(16)
    d.ellipse((x-r,y-r,x+r,y+r),fill=accent,outline=cream,width=p(5))
    d.rounded_rectangle((xl,y1,xl+w,y1+p(68)),p(34),fill=fill)
    d.text((xl+w//2,y1+p(31)),name,fill=ink,font=font1,anchor='mm')
def render_map(name,u,pre,title):
    points=paths[name]
    start=points[0]
    end=points[-1]
    far=name=='orla'
    mid=start+(end-start)*(.36+.24*smooth(u))
    mid[1]+=.18 if far else .035
    dist= (2.02+.29*math.sin(u*math.pi)) if far else (.73+.25*math.sin(u*math.pi)+.08*u)
    angle={'geriba':.48,'porto':.34,'ferradurinha':-.62,'orla':-.35}[name]+.57*(u-.5)
    camera=perspective(np.array([*mid,.02]),dist,angle,.62+.17*u)
    P['camera'].write(camera.T.astype('f').tobytes())
    P['clock'].value=u*5
    C.enable(gl.DEPTH_TEST)
    canvas.clear(.20,.55,.60,1)
    mesh.render()
    img=Image.frombytes('RGB',(W,H),canvas.read(), 'raw','RGB',0,-1)
    d=ImageDraw.Draw(img)
    progress=smooth((u-.09)/.7)
    arc=np.cumsum(np.r_[0,np.linalg.norm(np.diff(points,axis=0),axis=1)])
    pos=np.linspace(0,progress*arc[-1],200)
    travelled=np.array([np.interp(pos,arc,points[:,i]) for i in range(2)]).T
    trace=list(map(tuple,project(camera,travelled)))
    d.line(trace,fill=cream,width=p(14),joint='curve')
    d.line(trace,fill=accent,width=p(8),joint='curve')
    px,py=trace[-1]
    r=p(13)
    d.ellipse((px-r,py-r,px+r,py+r),fill=accent,outline=cream,width=p(4))
    vignette(img,shade2)
    pin(d,trace[0],'Bella Geribá',True,not far,-.85 if name=='ferradurinha' else (.86 if far or name=='porto' else 0))
    if u>.62:
        pin(d,project(camera,[end])[0],title,above=far or name=="porto",align=.75 if far else 0)

    d.text((p(104),p(888)),pre.upper(),font=font(2,29),fill=cream,anchor='lm')
    d.text((p(101),p(959)),title,font=font(0,78),fill=cream,anchor='lm')
    d.text((W-p(48),H-p(36)),'© OpenStreetMap  ·  OpenFreeMap  ·  AWS Terrain Tiles',fill=cream,font=font(2,19),anchor='rs')
    return img

scenes=[
(0,'varanda.webp','Rua Vieira Câmara   /   Búzios, RJ','Pousada Bella Geribá'),
(3.75,'duplo.webp','A pousada   /   Suítes','Acordar com o jardim à porta'),
(6.5,'cafe.webp','A pousada   /   Café da manhã','Frutas, bolos e café fresco'),
(9.35,'piscina.jpg','A pousada   /   Ao ar livre','Um mergulho antes da praia'),
(12.5,'geriba','01    /    850 m a pé pela Rua Vieira Câmara','Praia de Geribá'),
(16.9,114,'Geribá    /    Beira-mar','O som das ondas'),
(19.4,'ferradurinha','02    /    1,8 km a pé da pousada','Praia da Ferradurinha'),
(23.85,110,'Ferradurinha   /   Entre as pedras','Uma enseada de águas claras'),
(26.6,'orla','03    /    3,4 km de carro da pousada','Orla Bardot'),
(31.25,111,'Centro   /   Junto à Rua das Pedras','Os barcos da Orla Bardot'),
(33.75,'porto','04    /    1,2 km a pé da pousada','Porto da Barra'),
(38.3,112,'Pôr do sol em Manguinhos   /   Búzios, RJ','Bella Geribá'),
(42.5,None,'','')]
def render(j,t):
    at,key,top,title=scenes[j]
    u=min(1,max(0,(t-at)/(scenes[j+1][0]-at)))
    if key in paths:return render_map(key,u,top,title)
    return slide(key,u,top,title,j)
def frame(t):
    i=max(j for j,s in enumerate(scenes) if s[0]<=t)
    img=render(i,t)
    for edge in [i,i+1]:
        if 0<edge<len(scenes)-1 and abs(t-scenes[edge][0])<.38:
            amt=smooth((t-scenes[edge][0]+.38)/.76)
            if i==edge:img=Image.blend(render(i-1,t),img,amt)
            else:img=Image.blend(img,render(i+1,t),amt)
    if t>41.3:img=Image.blend(img,Image.new('RGB',(W,H),pine),smooth((t-41.3)/1.2))
    return img
if PREVIEW:
    for t in [1,5,8,10,13,15,16,18,22,23,25,27,30,32,37,40]:
        frame(t).save(D/f'frame{t}.jpg',quality=91)
else:
    compose(D/'tema.wav')
    cmd=[get_ffmpeg_exe(),'-v','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),
         '-i','-','-i',str(D/'tema.wav'),'-c:v','libx264','-crf','20','-preset','fast','-pix_fmt','yuv420p',
         '-c:a','aac','-b:a','160k','-movflags','+faststart','-shortest',
         '-metadata','title=Bella Geribá · Um passeio por Búzios',
         '-metadata','comment=Rotas © OpenStreetMap, OSRM, OpenFreeMap e AWS Terrain Tiles. Fotos de Búzios por Professorcarlosgoes, Oadampesquisador e Patrick Montenegro (CC BY-SA 4.0), Viniciusmpv (CC BY-SA 3.0). Wikimedia Commons. Créditos e licenças em creditos.html.',
         str(A/'bella-geriba.mp4')]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for i in range(round(42.5*FPS)):
            proc.stdin.write(frame(i/FPS).tobytes())
            if i%60==0:print('frame',i,flush=True)
        proc.stdin.close()
        if proc.wait():raise SystemExit('Erro de codificação')
    subprocess.run([get_ffmpeg_exe(),'-v','error','-y','-i',str(A/'bella-geriba.mp4'),
        '-vf','scale=1280:720:flags=lanczos','-c:v','libx264','-crf','23','-preset','fast',
        '-pix_fmt','yuv420p','-c:a','copy','-movflags','+faststart',str(A/'bella-geriba-720.mp4')],check=True)



