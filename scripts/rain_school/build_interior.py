"""Interior extension to After the Bell. Build from the original shot in Blender 5.3.
From the workspace root, run
    blender -b --factory-startup output/雨停以前/雨停以前.blend --python-exit-code 1 -P scripts/rain_school/build_interior.py -- save
The working file is written to 室内篇制作/interiors.blend, leaving the original intact.
Use interior_run.py on that file for rendering and interior_package.py for the user-facing project.
"""
from pathlib import Path
import bpy,sys,math,random,time,json,os,glob
from math import sin,cos,pi,radians as rad,sqrt
from mathutils import Vector as V, Euler, Matrix
from bpy_extras.anim_utils import action_get_channelbag_for_slot
import numpy as np
root=Path(__file__).resolve().parents[2]
home=root/'output'/'雨停以前'
dev=home/'室内篇制作'
dev.mkdir(exist_ok=True,parents=True)
sys.dont_write_bytecode=True
for sk in ('expert','lighting-rendering','animation'):
    sys.path.append(str(root/'vendor/blender'/('scenario-blender-'+sk)/'scripts'))
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
t0=time.time()
def log(*a): print("HALL",round(time.time()-t0,2),*a,flush=True)
if not bpy.app.background or Path(bpy.data.filepath).name!='雨停以前.blend':
    raise RuntimeError("Start Blender in background with the original 雨停以前.blend")
s=bpy.context.scene
s.frame_set(1)
s.name='雨停以前  /  四场 · 明德中学'
s.frame_end=552
bpy.context.preferences.filepaths.save_version=0
ext=list(s.objects)
outcam=s.camera
for m in list(s.timeline_markers):s.timeline_markers.remove(m)
s.timeline_markers.new('01   /   操场 · 明德中学',frame=1).camera=outcam
END=552
TAU=2*pi
R=random.Random(15177)
U=R.uniform
pick=R.choice
def section(name):
    global coll
    if name not in bpy.data.collections:
        coll=bpy.data.collections.new(name)
        s.collection.children.link(coll)
    else: coll=bpy.data.collections[name]
    return coll
def ob(name,data):
    o=bpy.data.objects.new(name,data)
    coll.objects.link(o)
    return o
def linear(o,cycle=False):
    ad=o.animation_data
    for f in action_get_channelbag_for_slot(ad.action,ad.action_slot).fcurves:
        for k in f.keyframe_points:k.interpolation='LINEAR'
        if cycle:f.modifiers.new('CYCLES')
def keyed(x,attr,pairs):
    for fr,val in pairs:
        setattr(x,attr,val)
        x.keyframe_insert(data_path=attr,frame=fr)
def prim(name,pts,faces,mats,inds=None,bevel=0,smooth=False):
    m=bpy.data.meshes.new(name)
    m.from_pydata(pts,[],faces)
    for mat in mats:m.materials.append(mat)
    if inds is not None:m.polygons.foreach_set('material_index',np.array(inds,'i'))
    if smooth:m.shade_smooth()
    m.update()
    o=ob(name,m)
    if bevel:
        b=o.modifiers.new('潮湿磨边','BEVEL')
        b.width=bevel;b.segments=2;b.limit_method='ANGLE';b.harden_normals=True
    return o
boxverts=((-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1))
boxfaces=((3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7))
Z=V((0,0,1));Y=V((0,1,0));X=V((1,0,0))
class Batch:
    def __init__(self):
        self.v=[];self.f=[];self.i=[];self.ids={}
        self.basis=Matrix.Identity(3);self.origin=V()
    def pose(self,pos=(0,0,0),rot=(0,0,0)):
        self.basis=Euler(rot).to_matrix()
        self.origin=V(pos)
        return self
    def add(self,verts,faces,mat):
        n=len(self.v)
        self.v.extend([self.origin+self.basis@V(p) for p in verts])
        self.f.extend(tuple(k+n for k in f) for f in faces)
        self.i.extend([self.ids.setdefault(mat,len(self.ids))]*len(faces))
    def box(self,m,p,d,r=None):
        x,y,z=p; a,b,c=[k*.5 for k in d]
        if r is None: vs=[(x+a*i,y+b*j,z+c*k) for i,j,k in boxverts]
        else:
            mat=Euler(r).to_matrix()
            vs=[V(p)+mat@V((a*i,b*j,c*k)) for i,j,k in boxverts]
        self.add(vs,boxfaces,m)
    def rod(self,m,p,q,r,r2=None,n=8,caps=True):
        p=V(p);q=V(q);axis=(q-p).normalized()
        if r2 is None:r2=r
        u=axis.orthogonal().normalized()
        v=axis.cross(u)
        ring=[u*cos(i*TAU/n)+v*sin(i*TAU/n) for i in range(n)]
        vs=[p+r*x for x in ring]+[q+r2*x for x in ring]
        fs=[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        if caps:fs.extend([tuple(reversed(range(n))),tuple(range(n,2*n))])
        self.add(vs,fs,m)
    def line(self,m,pts,r,end=None,n=6):
        if end is None:end=r
        for i in range(1,len(pts)):
            self.rod(m,pts[i-1],pts[i],r+(end-r)*(i-1)/(len(pts)-1),r+(end-r)*i/(len(pts)-1),n)
    def tube(self,m,pts,r,n=8,closed=False):
        pts=list(map(V,pts))
        verts=[];faces=[];u=None
        for j,p in enumerate(pts):
            nxt=pts[(j+1)%len(pts)] if j+1<len(pts) or closed else p
            prev=pts[j-1] if j or closed else p
            d=(nxt-prev).normalized()
            u=d.orthogonal().normalized() if u is None else (u-d*u.dot(d)).normalized()
            v=d.cross(u)
            verts.extend(p+r*(u*cos(TAU*k/n)+v*sin(TAU*k/n)) for k in range(n))
            b=j*n;t=(j+1)%len(pts)*n
            if j+1<len(pts) or closed:
                for k in range(n):
                    h=(k+1)%n
                    faces.append((b+k,b+h,t+h,t+k))
        if not closed:faces.extend([tuple(reversed(range(n))),tuple(range(len(verts)-n,len(verts)))])
        self.add(verts,faces,m)
    def poly(self,m,pts):
        self.add(pts,[tuple(range(len(pts)))],m)
    def done(self,name,bevel=0,smooth=False):
        if self.f:return prim(name,self.v,self.f,self.ids.keys(),self.i,bevel,smooth)
def cube(name,m,p,d,bv=0,rot=None):
    b=Batch();b.box(m,(0,0,0),d);o=b.done(name,bv);o.location=p
    if rot:o.rotation_euler=rot
    return o
def col(c):
    if isinstance(c,(float,int)):return (c,c,c,1)
    return tuple(c)+(1.,) if len(c)==3 else c
def node(nt,kind,x=0,y=0):
    a=nt.nodes.new(kind);a.location=(x,y);return a
def put(nt,inp,value):
    if hasattr(value,'is_output'):nt.links.new(value,inp)
    else:inp.default_value=value
def mathn(nt,op,a,b,x=0,y=0):
    t=node(nt,'ShaderNodeMath',x,y)
    t.operation=op
    put(nt,t.inputs[0],a); put(nt,t.inputs[1],b)
    return t.outputs[0]
def mulv(nt,v,f,x,y):
    a=node(nt,'ShaderNodeVectorMath',x,y);a.operation='MULTIPLY'
    put(nt,a.inputs[0],v);a.inputs[1].default_value=f
    return a.outputs[0]
def noise(nt,p,scale,det=4,rough=.64,x=-740,y=0):
    a=node(nt,'ShaderNodeTexNoise',x,y)
    put(nt,a.inputs['Vector'],p)
    a.inputs['Scale'].default_value=scale
    a.inputs['Detail'].default_value=det
    a.inputs['Roughness'].default_value=rough
    return a.outputs[0]
def ramp(nt,val,stops,x=-350,y=0):
    r=node(nt,'ShaderNodeValToRGB',x,y)
    a=r.color_ramp.elements
    a[0].position=stops[0][0];a[0].color=col(stops[0][1])
    a[1].position=stops[-1][0];a[1].color=col(stops[-1][1])
    for p,c in stops[1:-1]:a.new(p).color=col(c)
    put(nt,r.inputs[0],val)
    return r.outputs[0]
def pos(nt,x=-1120,y=0):return node(nt,'ShaderNodeNewGeometry',x,y).outputs['Position']
def simple(name,c,rough=.6,metal=0,light=None):
    m=bpy.data.materials.new(name)
    m.diffuse_color=col(c)
    nt=m.node_tree;bs=nt.nodes['Principled BSDF'];bs.location=(100,240)
    nt.nodes['Material Output'].location=(410,240)
    bs.inputs['Base Color'].default_value=col(c)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    if light:
        bs.inputs['Emission Color'].default_value=col(light[0])
        bs.inputs['Emission Strength'].default_value=light[1]
        m.cycles.emission_sampling='NONE'
    return m
def emit(name,c,st):
    m=bpy.data.materials.new(name);m.diffuse_color=col(c)
    nt=m.node_tree;nt.nodes.remove(nt.nodes['Principled BSDF'])
    e=node(nt,'ShaderNodeEmission',0,0)
    e.inputs[0].default_value=col(c)
    e.inputs[1].default_value=st
    put(nt,nt.nodes['Material Output'].inputs[0],e.outputs[0])
    m.cycles.emission_sampling='NONE'
    return m
def patina(name,base,dark,scale=1.,rough=.67,mt=0,streak=1.0,amp=.26,light=None):
    m=simple(name,base,rough,mt,light)
    nt=m.node_tree; bs=nt.nodes['Principled BSDF']
    p=pos(nt,-1580,160)
    v=mulv(nt,p,(streak,streak,1),-1370,160)
    a=noise(nt,v,scale,6,.71,-1150,300)
    b=noise(nt,p,scale*4.7,5,.69,-1150,-60)
    val=mathn(nt,'ADD',a,b,-910,190)
    val=mathn(nt,'MULTIPLY',val,.5,-740,190)
    c=ramp(nt,val,[(.35,dark),(.423,dark),(.47,tuple(i*.52+j*.48 for i,j in zip(dark,base))),(.49,tuple(k*.77 for k in base)),(.54,base),(.64,tuple(k*1.33 for k in base))],-475,330)
    put(nt,bs.inputs[0],c)
    if amp:
        h=noise(nt,p,scale*23,3,.64,-815,-180)
        bump=node(nt,'ShaderNodeBump',-245,-125)
        bump.inputs[0].default_value=amp;bump.inputs['Distance'].default_value=.012/scale
        put(nt,bump.inputs['Height'],h)
        put(nt,bs.inputs['Normal'],bump.outputs[0])
    return m
def light(name,kind,at,power,color,sz=1,target=None,ang=78,ratio=None,blend=.7):
    d=bpy.data.lights.new(name,kind);o=ob(name,d);o.location=at
    d.color=color;d.energy=power
    if kind=='AREA':
        d.shape='DISK';d.size=sz
        if ratio:d.shape='RECTANGLE';d.size_y=sz*ratio
    if kind in ('SPOT','POINT'):d.shadow_soft_size=sz
    if kind=='SPOT':d.spot_size=rad(ang);d.spot_blend=blend
    if kind=='SUN':d.angle=rad(sz)
    if target is not None:o.rotation_euler=(V(target)-V(at)).to_track_quat('-Z','Y').to_euler()
    return o
def sign(name,word,m,at,height,width=None,depth=.02,rot=0):
    f=bpy.data.curves.new(name,'FONT'); f.body=word;f.align_x='CENTER';f.align_y='CENTER'
    f.font=font; f.size=1.;f.extrude=depth;f.resolution_u=6;f.bevel_depth=.002;f.bevel_resolution=1
    o=ob(name,f);f.materials.append(m)
    bpy.context.view_layer.update()
    bb=[V(i) for i in o.bound_box]
    h=max(i.y for i in bb)-min(i.y for i in bb)
    w=max(i.x for i in bb)-min(i.x for i in bb)
    mesh=bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    mesh.transform(Matrix.Diagonal(((width/w if width else height/h),height/h,1.,1.))@Matrix.Translation(-sum(bb,V())/8))
    bpy.data.objects.remove(o,do_unlink=True)
    o=ob(name,mesh);o.location=at;o.rotation_euler=(pi/2,0,rot)
    return o

# MATCHED SURFACES
def named(prefix):return next(m for m in bpy.data.materials if m.name.startswith(prefix))
stucco,edge,green,brick,stone,rust,iron,grey,red,wood,paper=[named('%02d '%j) for j in range(1,12)]
black=named('沥青缆线');dull=named('阴翳');milk=named('乳白釉');hole=named('暗部')
bleach=patina('楼内 | 粉化的白灰',(.52,.489,.374),(.086,.071,.044),.72,.77,0,2.72,.32)
paint=patina('楼内 | 旧绿釉漆',(.06,.16,.128),(.018,.035,.021),1.43,.421,0,2.2,.39)
darkwood=patina('楼内 | 深栗门框',(.075,.029,.012),(.014,.009,.003),2.4,.38,0,8,.24)
varnish=patina('楼内 | 蜜色清漆',(.384,.161,.042),(.104,.039,.012),3.4,.4,0,11,.25)
deskgreen=patina('楼内 | 课桌烤漆',(.079,.13,.107),(.044,.022,.006),8,.42,.49,2,.32)
nickel=patina('楼内 | 黄铜',(.459,.269,.092),(.094,.04,.009),4.7,.33,.686,1)
bone=patina('楼内 | 珐琅白',(.62,.63,.58),(.194,.204,.146),4,.38,.16,1)
blue=patina('楼内 | 蓝底搪瓷牌',(.016,.089,.147),(.024,.037,.036),3,.33,.39)
paper2=patina('楼内 | 褪色的纸',(.765,.728,.583),(.416,.359,.287),2.9,.66,0,1,.1)
post=patina('楼内 | 海报朱墨',(.45,.04,.014),(.129,.024,.012),2.66,.66,0,2)
wire=simple('楼内 | 电线',(.014,.015,.011),.48)
clay=[patina('楼内 | 水磨石 %s'%j,(v,v*.974,v*.889),(.048,.046,.032),2.3,.485,0,1,.49) for j,v in enumerate([.246,.294,.32,.231])]
for m in clay:
    nt=m.node_tree;bs=nt.nodes['Principled BSDF']
    damp=noise(nt,pos(nt,-985,655),.812,5,.74,-720,694)
    put(nt,bs.inputs['Roughness'],ramp(nt,damp,[(.12,.057),(.452,.09),(.507,.23),(.574,.46)],-352,739))
    bs.inputs['Metallic'].default_value=.145
teal=(.24,.629,1.)
yellow=(1.,.479,.166)
wlit=emit('楼内 | 日光灯',(.55,.874,1.),6.4)
worn=emit('楼内 | 走廊灯泡',(1.,.526,.203),10.3)
unlit=simple('楼内 | 熄灭的日光管',(.52,.533,.492),.28)
shine=emit('楼内 | 雨线',(.461,.79,1.),.521)
cobalt=emit('楼内 | 远景雾气',(.19,.541,1.),.264)
back=simple('楼内 | 窗外树影',(.013,.021,.024),.82,0,((.17,.41,.71),.066))
shadow=simple('楼内 | 潮斑',(.052,.043,.021),.711)
font_cn=bpy.data.fonts.load('/System/Library/Fonts/STHeiti Medium.ttc')
def typeface(base):
    paths=glob.glob('/System/Library/AssetsV2/com_apple_MobileAsset_Font*/**/AssetData/'+base+'.ttc')
    return bpy.data.fonts.load(paths[0]) if paths else font_cn
font=font_cn
kai=typeface('Kaiti');hand=typeface('Xingkai')
def label(title,body,mat,at,h,w=None,extr=.001,rot=0,face=None,tilt=0):
    global font
    font=face or font_cn
    o=sign(title,body,mat,at,h,w,depth=extr,rot=rot)
    o.rotation_euler[1]=tilt
    return o
def track(name,start,end,A,B,ta,tb,lens,stop=2.65,focus=(5.,5.),bow=0.):
    cam=ob(name,bpy.data.cameras.new(name))
    c=cam.data;c.lens=lens;c.sensor_width=36.;c.clip_end=240;c.clip_start=.02;c.passepartout_alpha=1.
    c.dof.use_dof=True;c.dof.aperture_fstop=stop;c.dof.aperture_blades=9
    for fr in sorted(set(list(range(start,end,4))+[end])):
        t=(fr-start)/(end-start)
        u=t*.61+t*t*(3.-2*t)*.39
        p=V(A).lerp(V(B),u)
        p.x+=sin(u*pi)*bow
        cam.location=p
        tar=V(ta).lerp(V(tb),u)
        cam.rotation_euler=(tar-p).to_track_quat('-Z','Y').to_euler()
        c.dof.focus_distance=focus[0]+(focus[1]-focus[0])*u
        for path in ('location','rotation_euler'):cam.keyframe_insert(data_path=path,frame=fr)
        c.dof.keyframe_insert(data_path='focus_distance',frame=fr)
    linear(cam);linear(c)
    s.timeline_markers.new(name,frame=start).camera=cam
    return cam
def interval(objs,start,end):
    for o in objs:
        if o.type=='CAMERA':continue
        pairs=[(1,False)] if start==1 else [(1,True),(start-1,True),(start,False)]
        pairs.append((end,False))
        if end<552:pairs.append((end+1,True))
        for path in ('hide_render','hide_viewport'):keyed(o,path,pairs)
def indoor_floor(name,hw,length,start,step):
    b=Batch()
    b.box(dull,(0,start+length*.5,-.076),(2*hw+.22,length,.131))
    n=int(math.ceil((2*hw)/step))
    dx=2*hw/n
    for i in range(n):
        for j in range(int(math.ceil(length/step))):
            dish=pick(clay)
            b.box(dish,(-hw+dx*(.5+i),start+(j+.5)*step,-.012),(dx-.006,step-.006,.024))
    b.done(name+' | 水磨石',.002)
    oil=patina('楼内 | 返潮地面的水洼 '+name,(.062,.075,.068),(.018,.026,.024),3.4,.063,.45,1,.12)
    b=Batch()
    for i in range(int(length*1.47)):
        x=U(-hw+.29,hw-.29);y=U(start,start+length)
        r=U(.05,.618);k=U(.23,.97)
        delta=U(0,TAU)
        for j in range(3):
            a=U(0,TAU)
            cx=x+r*.64*cos(a);cy=y+r*k*.48*sin(a)
            verts=[]
            for n in range(49):
                theta=TAU*n/49
                r1=r*(.673+.18*cos(3*theta+delta)+.107*sin(7*theta+delta)+U(-.061,.07))
                verts.append((cx+r1*cos(theta),cy+r1*k*sin(theta),.001+.000032*(i*3+j)))
            b.poly(oil,verts)
    b.done(name+' | 窗下雨渍')
def ornament(name,x,y,z,h,mat=red):
    b=Batch()
    b.rod(iron,(x,y+.03,z),(x,y,z),h*.56,n=48)
    b.rod(mat,(x,y,z),(x,y-.09,z),h*.51,h*.45,n=40)
    b.rod(nickel,(x,y-.09,z),(x,y-.13,z),.026,n=10)
    b.done(name)
def grit(name,width,ymin,ymax,amount):
    b=Batch()
    for i in range(amount):
        x=pick([-1,1])*width*(1-U(.012,.99)**2.3)
        y=U(ymin,ymax)
        b.pose((x,y,.002),(0,0,U(0,TAU)))
        r=U(.019,.145)
        if i%8==0:
            b.poly(pick([paper,paper2]),[(-.103,-.149,.004),(.105,-.149,.003),(.092,.138,.007),(.037,.151,.026),(-.113,.10,.009)])
            for j in range(9):
                b.box(edge,(-.03+U(.0,.03),j*.021-.113,.009+j*.00022),(U(.086,.152),.0017,.00032))
        elif i%4==0:
            b.poly(pick([grey,iron]),[(.0,r,.008),(-r*.511,0,.0005),(.0,-r*.5,.0011),(.5*r,.2*r,.009)])
        elif i%7==2:
            b.box(pick([stucco,edge,brick]),(0,0,r*.092),(r,.64*r,.192*r),(.09,.078,.0))
        else:
            b.add([(0,-r*.5,.002),(-r*.232,0,.001),(0,r*.028,.016),(r*.253,-r*.14,.003),(.06*r,r*.71,.004)],[(0,3,2),(0,2,1),(1,2,4),(2,3,4)],pick([wood,rust,dull,green]))
    b.done(name+' | 剥落碎片、枯叶与旧纸')
def chair(name,p,theta,topple=0):
    b=Batch().pose(p,(topple,0,theta))
    for a in (-1,1):
        x=a*.19
        b.rod(deskgreen,(x,-.216,.029),(x,-.158,.443),.018,n=10)
        b.rod(deskgreen,(x,.211,.025),(x,.164,.425),.02,n=10)
        b.rod(deskgreen,(x,.172,.407),(x,.236,.862),.018,n=9)
        for y in (-.219,.213):b.rod(black,(x,y,0),(x,y,.046),.021,n=10)
        b.rod(rust,(x,-.19,.194),(x,.19,.194),.014,n=8)
        b.box(deskgreen,(x,0,.427),(.038,.387,.033))
    b.rod(iron,(-.192,.144,.337),(.192,.144,.337),.016,n=9)
    for j in range(3):b.box(varnish,(0,(j-1)*.136,.462),(.459,.133,.041))
    for j in range(2):
        b.box(wood,(0,.185+j*.017,.709+.109*j),(.466,.044,.097),(-.15,0,0))
        for x in (-.188,.188):b.rod(nickel,(x,.152+j*.017,.714+.109*j),(x,.183+j*.017,.714+.109*j),.006,n=7)
    return b.done(name,.004)
def classroom_window(b,x,y,z,w,h,n,side=-1,bars=2):
    dx=w/n
    for k in range(n+1):
        cy=y-w*.5+k*dx
        b.box(iron,(x,cy,z+h*.5),(.122,.045 if k%2 else .067,h))
        if k%2==0:
            b.box(grey,(x-side*.064,cy,z+h*.5),(.016,.023,h))
    for v in (0,h-.454,h):
        b.box(iron,(x,y,z+v),(.124,w,.082))
    b.box(stone,(x-.036*side,y,z),(.44,w+.18,.119))
    for i in range(bars):
        b.rod(iron,(x-side*.171,y-w*.5,z+.242+.158*i),(x-side*.171,y+w*.5,z+.242+.158*i),.018,n=10)
def outside(name,x,y0,y1,n,fr0,fr1,far=False):
    # 3D tree forms in the rainy courtyard, seen through the left windows
    b=Batch();b.box(cobalt,(x-5.,(y0+y1)/2,4.),(.128,y1-y0+28,26))
    for j in range(n):
        y=U(y0-4,y1+3)
        x0=x-U(.81,3.9)
        p=V((x0,y,-2.5));v=p+V((U(-.36,.25),U(-.89,.85),5.2))
        b.rod(back,p,v,.247,.143,11)
        def branch(p,v,r,d):
            q=p+v
            b.rod(back,p,q,r,r*.59,n=6)
            if d:
                for a in [-1,0,1]:branch(q,v*.6+V((U(-.25,.25),a*U(.25,.79),U(-.74,.41))),r*.59,d-1)
            else:
                for j in range(12):
                    center=q+V((U(-.311,.31),U(-.38,.38),U(-.37,.37)))
                    d=V((.01,U(-.116,.116),U(-.203,.16)))
                    e=V((.0,-d.z*.43,d.y*.43))
                    b.poly(back,[center-d,center-e,center+d,center+e])
        for k in (-1,0,1):branch(v-Z*U(.4,2.24),V((.02,k*1.2,U(.59,1.89))),.087,3)
    o=b.done(name+' | 窗外香樟');o.visible_shadow=False
    b=Batch()
    for j in range(int((y1-y0)*572)):
        p=V((x-U(.19,1.258),U(y0-1.5,y1+1.5),U(-.13,5.32+(fr1-fr0)*.25)))
        q=p+V((0,.02,-U(.068,.18)))
        b.poly(shine,[p-Y*.0024,q-Y*.002,p+Y*.0045])
    o=b.done(name+' | 风雨');o.visible_shadow=False;o.display_type='BOUNDS'
    keyed(o,'location',[(fr0,(0,0,0)),(fr1,(0,1.62,-(fr1-fr0)*.25))]);linear(o)
def haze(name,at,dims,hue,glow,stretch=1.):
    # Broad spatial scattering, with soft camera-facing edge falloff
    m=emit(name,hue,glow);n=m.node_tree
    e=next(q for q in n.nodes if q.type=='EMISSION');e.location=(370,100)
    gen=node(n,'ShaderNodeTexCoord',-920,167).outputs['Generated']
    d=node(n,'ShaderNodeVectorMath',-702,172);d.operation='DISTANCE'
    put(n,d.inputs[0],gen);d.inputs[1].default_value=(.5,0,.5)
    grad=ramp(n,d.outputs['Value'],[(0,1.),(.09,.68),(.213,.257),(.358,.064),(.49,0)],-491,183)
    put(n,e.inputs[1],mathn(n,'MULTIPLY',grad,glow,71,157))
    a=node(n,'ShaderNodeAddShader',644,60)
    trans=node(n,'ShaderNodeBsdfTransparent',367,-192)
    put(n,a.inputs[0],trans.outputs[0]);put(n,a.inputs[1],e.outputs[0])
    out=n.nodes['Material Output'];out.location=(857,60);put(n,out.inputs[0],a.outputs[0])
    dx,dz=dims[0]*.5,dims[1]*.5
    b=Batch();b.poly(m,[(-dx,0,-dz),(dx,0,-dz),(dx,0,dz),(-dx,0,dz)])
    o=b.done(name);o.location=at;o.display_type='WIRE'
    o.visible_shadow=o.visible_glossy=o.visible_diffuse=o.visible_volume_scatter=o.visible_transmission=False
    return o


def door(b,pos,theta,w,side=1,m=paint):
    b.pose(pos,(0,0,theta))
    x=w*side*.5
    for u in [side*.054,side*(w-.054)]:b.box(m,(u,0,1.1),(.108,.091,2.18))
    for h in (.1,.981,2.136):b.box(m,(x,0,h),(w-.2,.095,.123))
    b.box(m,(x,0,.539),(w-.196,.063,.78))
    for v in [.193,.85]:
        for face in [-1,1]:b.box(darkwood,(x,face*.037,v),(w-.264,.023,.024))
    for v in (.271,w-.271):
        for face in [-1,1]:b.box(darkwood,(side*v,face*.037,.521),(.018,.025,.654))
    b.box(iron,(x,0,1.56),(.032,.046,1.084))
    b.box(iron,(x,0,1.69),(w-.189,.042,.033))
    for j in [-1,1]:
        b.box(nickel,(side*(w-.084),j*.055,1.),(.088,.024,.187))
        b.rod(nickel,(side*(w-.084),j*.056,1.03),(side*(w-.084),j*.12,1.03),.023)
        b.rod(nickel,(side*(w-.084),j*.12,1.03),(side*(w-.21),j*.12,1.03),.018)
    b.pose()
def shade_tube(name,at,m,power,hue,twist=0,angle=0):
    x,y,z=at;b=Batch().pose(at,(0,angle,twist))
    for i in [-1,1]:
        b.rod(wire,(i*.52,0,.033),(i*.52,0,3.69-z+i*.52*sin(angle)),.005,n=6)
    b.box(iron,(0,0,.059),(1.343,.156,.091))
    b.box(grey,(0,0,.01),(1.39,.24,.034))
    for t in [-1,1]:
        b.box(grey,(t*.645,0,-.036),(.034,.21,.105))
        b.rod(m,(-.629,t*.056,-.049),(.629,t*.056,-.049),.019,n=12)
    b.done(name,.003)
    if power:
        lamp=light(name+' · 照明','AREA',(x,y,z-.103),power,hue,1.274,(x,y,.04),ratio=.157)
        lamp.rotation_euler.z=twist
        return lamp
def boardnotes(name,at,theta=0,width=2.06,head='通知栏'):
    b=Batch().pose(at,(0,0,theta))
    b.box(darkwood,(0,0,0),(width,.089,1.219))
    b.box(green,(0,-.052,0),(width-.097,.019,1.118))
    for x in [-1,1]:b.box(grey,(x*(width*.5-.026),-.065,0),(.021,.044,1.214))
    for i in range(13):
        u,v=U(-width*.39,width*.39),U(-.315,.201)
        a=U(-.24,.24) if i%3 else U(-.65,.72);z=-.068-i*.0029
        b.box(pick([paper,paper2,paper,grey,post]),(u,z,v),(.243,.0017,.356),(0,a,0))
        for k in range(8):
            off=.073-.021*k
            b.box(iron,(u+sin(a)*off,z-.0015,v+cos(a)*off),(U(.132,.202),.001,.0028),(0,a,0))
        b.box(red,(u+sin(a)*.128,z-.002,v+cos(a)*.128),(.146,.001,.023),(0,a,0))
        b.rod(rust,(u+sin(a)*.15,z-.002,v+cos(a)*.15),(u+sin(a)*.15,z-.013,v+cos(a)*.15),.008)
    b.done(name,.003)
    label(name+' · 抬头',head,paper2,V(at)+Euler((0,0,theta)).to_matrix()@V((0,-.082,.453)),.134,rot=theta,face=kai)
def corridor():
    section('10  /  门厅过道 · 砖墙')
    R.seed(65218)
    cam=track('02   /   门厅到西廊',217,336,(-.255,-.83,1.417),(.331,3.37,1.276),(-.18,12.,1.429),(.78,13.2,1.435),25.,2.55,(7.2,4.2),.105)
    indoor_floor('门厅到西廊',1.876,25.71,-3.,.626)
    b=Batch();win=Batch()
    b.box(bleach,(0,10.11,3.823),(4.263,25.16,.32))
    b.box(paint,(-1.963,10.11,.48),(.211,25.28,.982))
    b.box(bleach,(-1.986,10.11,3.355),(.26,25.18,.677))
    b.box(bleach,(1.987,10.11,1.831),(.241,25.24,3.687))
    b.box(paint,(1.887,10.11,.652),(.071,25.27,1.304))
    for side in (-1,1):
        for z,mat,size in [(1.297 if side>0 else .914,iron,.055),(.066,iron,.131),(3.506,edge,.035)]:
            b.box(mat,(side*1.858,10.07,z),(.089,25.19,size))
    b.box(bleach,(-1.924,-.742,1.9),(.32,3.7,3.54))
    for i in range(6):
        y=1.052+i*3.61
        b.box(bleach,(-1.912,y,2.037),(.43,.427,2.322))
        b.box(paint,(-1.878,y,.643),(.35,.449,1.286))
        b.box(edge,(0,y,3.514),(3.92,.324,.336))
        b.box(bleach,(1.861,y,2.293),(.248,.381,2.264))
        b.box(paint,(1.819,y,.626),(.204,.398,1.274))
        classroom_window(win,-1.966,y+1.805,.948,3.248,2.105,6)
        for side in [-1,1]:
            b.box(edge,(side*1.809,y,.094),(.298,.444,.179))
    # A pair of slipping entrance doors
    for side in (-1,1):
        b.box(paint,(1.608*side,1.,.635),(.636,.236,1.301))
        b.box(bleach,(1.608*side,1.,2.49),(.634,.232,2.419))
        b.box(darkwood,(1.278*side,1.,1.623),(.138,.274,3.231))
        b.box(edge,(1.286*side,1.,.16),(.16,.31,.32))
        door(win,(1.209*side,.999,.017),side*rad(64 if side==-1 else 80),1.195,-side)
    b.box(bleach,(0,1.,3.068),(2.498,.239,.829))
    for h in (2.259,2.696):b.box(darkwood,(0,.987,h),(2.561,.17,.082))
    for i in range(5):win.box(iron,((i-2)*.405,.987,2.486),(.035,.077,.419))
    b.box(bleach,(0,22.276,3.43),(4.22,.42,.83))
    b.box(paint,(0,22.276,.44),(4.22,.36,.9))
    for j in range(-3,4):
        win.box(iron,(j*.61,22.217,1.974),(.065,.128,2.211))
    for h in (.912,1.84,2.551,3.086):win.box(iron,(0,22.221,h),(3.78,.12,.044))
    win.box(cobalt,(0,23.71,1.947),(6.,.098,4.42))
    for j in range(13):
        x=U(-2.21,2.21)
        u=x+U(-1.43,1.26)
        y=U(22.46,23.35)
        if j%2:win.rod(back,(x,y,.03),(u,y,3.974),.051,.011)
        for k in range(7):
            z=U(.65,3.576)
            p=V((x+(u-x)*z/4,y,z))
            q=p+V((U(-.87,.87),0,U(.167,.781)))
            if j%2:win.rod(back,p,q,.013,.003,n=6)
            for m in range(16):
                a=q+V((U(-.21,.21),0,U(-.114,.114)))
                if j%2:win.poly(back,[a+X*.061,a+Z*.061,a-X*.084,a-Z*.026])
    b.done('内廊 | 旧涂层、矮墙与过梁',.011)
    win.done('穿堂门 | 破窗与窗栓',.004)
    outside('西楼',-1.967,.9,23,8,217,336)
    section('11  /  西廊 · 各班门牌与公告')
    boardnotes('门口布告',(1.76,2.822,1.787),-pi/2,2.294,'校   务   公   告')
    boardnotes('红榜',(1.762,13.737,1.764),-pi/2,1.82,'荣   誉   榜')
    b=Batch()
    for i,y in enumerate([5.944,10.786,16.36,20.63]):
        b.box(darkwood,(1.799,y,1.125),(.109,1.336,2.246))
        b.box(hole,(1.741,y,1.125),(.019,1.102,2.201))
        b.box(darkwood,(1.796,y,2.392),(.122,1.32,.37))
        for k in (-1,0,1):b.box(pick([dull,iron,green]),(1.72,y+k*.404,2.389),(.024,.36,.269))
        door(b,(1.691,y-.54,.025),pi/2+rad([12,1,32,0][i]),1.09,1,green)
        b.box(iron,(1.291,y-.716,2.733),(1.044,.057,.051))
        b.box(blue,(1.243,y-.714,2.473),(.882,.061,.364))
        for k in (-1,1):
            b.box(grey,(1.243,y-.75,2.473+.155*k),(.846,.01,.011))
            b.box(grey,(1.243+.421*k,y-.75,2.473),(.012,.012,.31))
            b.rod(rust,(1.243+.31*k,y-.713,2.616),(1.243+.31*k,y-.716,2.72),.009)
        t=['初三一班','初三二班','初二二班','初二一班'][i]
        label('门牌 · '+t,t,milk,(1.243,y-.762,2.47),.146,.732)
        if i<3:
            b.box(darkwood,(1.823,y+1.992,1.931),(.105,2.274,1.248))
            for j in range(4):
                for k in range(2):
                    pick([iron,dull,hole,dull])
                    b.box(named('碎窗 · '+str((j*k+i+j)%4)),(1.751,y+1.16+.551*j,1.653+k*.568),(.039,.512,.525))
                    if not k and (i+j)%2:
                        y0=y+1.161+.551*j
                        b.poly(dull,[(1.725,y0-.243,1.389),(1.725,y0-.181,1.678),(1.725,y0-.024,1.498),(1.725,y0+.023,1.563),(1.725,y0+.237,1.398)])
    b.done('西楼 | 教室门与搪瓷牌',.004)
    chair('过道 | 墙边的椅子',(1.387,7.241,.002),-.982)
    chair('过道 | 翻倒的椅子',(-1.237,6.304,.249),.26,-pi/2)
    chair('过道 | 远处的椅子',(-.687,16.9,.005),-.85)
    ornament('西楼 | 下课铃',1.607,4.459,2.557,.322)
    b=Batch()
    for j in range(3):
        x=1.391+j*.105
        b.rod(rust if j%2 else iron,(x,-1.8,3.261),(x,22.3,3.261),.032+j*.007,n=10)
        for k in range(12):
            y=.89+k*1.799
            b.rod(grey,(x,y,3.261),(x,y+.05,3.261),.055+j*.007,n=8)
            b.rod(iron,(x,y,3.26),(x,y,3.7),.009,n=5)
    for j in range(5):
        y=1.51+j*3.61
        b.line(wire,[(1.463+.096*sin(a*.367),y+.25*a,3.226-.531*sin(a*pi/12)) for a in range(13)],.014,n=6)
    for y in [2.06,7.68,14.972]:
        b.box(rust,(-1.593,y,.29),(.332,.433,.58))
        b.box(wood,(-1.597,y,.592),(.362,.466,.057))
    b.done('楼道 | 旧暖气与吊线')
    grit('西楼',1.76,-1.,21.5,458)
    section('12  /  西廊 · 光与雾')
    for i,y in enumerate([2.861,6.467,10.078,13.688,17.302,20.911]):
        light('西窗 | 天光','AREA',(-3.76,y+.608,3.37),[76,128,27,111,49,73][i],(.305,.608,1.),1.349,(.45,y-1.91,.26),ratio=1.22)
        if i in (0,1,3,5):
            light('西窗 | 斜射','SPOT',(-4.022,y+.945,3.92),1940,(.291,.674,1.),.085,(.61,y-1.973,.068),43,blend=.416)
    light('尽头 | 雨幕','AREA',(0,22.108,1.91),39,(.265,.649,1.),2.111,(.0,8.,.41))
    light('门厅 | 琥珀色余光','AREA',(-.6,.401,2.57),54,yellow,1.46,(1.6,1.5,.74))
    light('门厅 | 墙面反光','POINT',(.787,2.01,1.986),13,yellow,.88)
    light('走廊 | 返光','AREA',(.241,9.88,.447),11,teal,4.1,(-.116,8.91,3.66))
    for j,y in enumerate([3.11,7.81,12.27,16.7,20.62]):
        live=j==1 or j==4
        lamp=shade_tube('旧式吊灯 '+str(j+1),(0,y,2.982 if j!=2 else 2.826),worn if live else unlit,(46 if j==1 else 20) if live else 0,yellow,angle=.315 if j==2 else 0)
        if j==1:
            keyed(lamp.data,'energy',[(f,46*k) for f,k in [(217,.85),(236,.921),(258,1.),(281,.92),(284,.732),(291,.894),(312,.86),(336,.97)]])
    for j,y in enumerate([4.222,8.124,13.13,17.6,21.67]):
        haze('西廊水雾 %d'%j,(-1.412,y,1.84),(5.84,5.07),(.187,.493,1.),.037)
    haze('长廊深处',(0,21.429,1.868),(8.82,8.35),(.315,.684,1.),.127)
    haze('旧吊灯光晕',(0,7.651,2.87),(3.61,3.412),yellow,.125)
    return cam


# ROOM 302 / FRONT WALL AND CHALK
def room_clock(y):
    b=Batch()
    z=3.107
    for r,dy,dy2,m in [(.38,-.03,.093,darkwood),(.356,.083,.124,nickel),(.332,.114,.129,black),(.314,.12,.141,bone)]:
        b.rod(m,(0,y-dy,z),(0,y-dy2,z),r,n=72)
    for j in range(60):
        a=TAU*j/60
        r=.275 if j%5==0 else .294
        b.box(black,(r*sin(a),y-.143,z+r*cos(a)),(.015 if j%5==0 else .004,.003,.059 if j%5==0 else .021),(0,a,0))
    for a,l,k in [(53,.249,0),(19.4,.182,1)]:
        u=a*TAU/60
        b.rod(black,(-.042*sin(u),y-.153-k*.009,z-.042*cos(u)),(l*sin(u),y-.153-k*.009,z+l*cos(u)),.012,.005)
    b.rod(red,(0,y-.124,z),(0,y-.181,z),.027,n=16)
    return b.done('03 | 教室挂钟 · 3时53分')
def chalkboard(y):
    m=simple('黑板 | 粉笔擦过的痕迹',(.025,.051,.041),.74)
    nt=m.node_tree;bs=nt.nodes['Principled BSDF']
    p=pos(nt,-1490,182)
    d=noise(nt,mulv(nt,p,(.512,1.,6.086),-1290,338),1.5,6,.699,-1010,266)
    swirl=noise(nt,p,2.433,7,.664,-1010,-82)
    t=mathn(nt,'MULTIPLY',d,swirl,-761,195)
    put(nt,bs.inputs[0],ramp(nt,t,[(.126,(.013,.028,.023)),(.273,(.022,.05,.037)),(.379,(.054,.084,.062)),(.535,(.121,.169,.131))],-352,251))
    chalk=patina('黑板 | 带灰的粉笔字',(.579,.617,.575),(.167,.191,.157),29,.923,0,1,.167,((.26,.465,.422),.093))
    chalk2=simple('黑板 | 没擦干净的字',(.247,.319,.281),.862)
    b=Batch()
    b.box(darkwood,(0,y,1.948),(5.677,.124,1.679))
    b.box(m,(0,y-.063,1.948),(5.534,.025,1.563))
    for z in (1.147,2.738):b.box(wood,(0,y-.08,z),(5.655,.047,.056))
    b.box(wood,(0,y-.134,1.127),(5.689,.139,.034))
    b.box(grey,(0,y-.21,1.142),(5.661,.018,.021))
    for x in [-1.94,1.473]:
        b.box(paper,(x,y-.146,1.165),(.176,.092,.04))
        b.box(dull,(x,y-.146,1.199),(.176,.079,.026))
    for i in range(21):
        x=U(-2.61,2.52);z=1.155
        b.rod(pick([chalk,chalk2,paper]),(x,y-.126,z),(x+U(.023,.084),y-.154,z),.006,n=8)
    b.done('黑板 | 白灰、板擦与粉笔槽',.003)
    for i,char in enumerate('好好学习天天向上'):
        x=(-2.51+.55*i) if i<4 else (.86+.55*(i-4))
        label('朱漆木字  '+char,char,post,(x,y+.002,3.13+U(-.015,.015)),.314,extr=.024,face=font_cn,tilt=U(-.042,.042))
    for i,char in enumerate('明天见'):
        label('黑板字  '+char,char,chalk,(-.671+i*.536,y-.082,2.006+U(-.035,.042)),[.41,.413,.44][i],extr=.002,face=hand,tilt=U(-.06,.032))
    b=Batch()
    def stroke(coords,r=.005,mat=chalk):
        b.line(mat,[(x,y-.081,z) for x,z in coords],r,n=5)
    # A chalk plane and a dotted flight path.
    stroke([(1.03,2.203),(1.708,2.473),(1.523,2.008),(1.286,2.14),(1.03,2.203)],.0065)
    stroke([(1.286,2.14),(1.708,2.473),(1.34,2.104),(1.294,1.965),(1.286,2.14)],.005)
    stroke([(1.294,1.965),(1.419,2.076)],.005)
    for j in range(26):
        path=[]
        for t in (j/26.,(j+.53)/26.):
            path.append((1.169-1.945*t+.142*sin(4*pi*t),2.015-.528*(1-(1-t)**4)+.128*sin(TAU*t)+.034*cos(t*7)))
        stroke(path,.005,mat=chalk2)
    stroke([(-2.48,1.789),(-2.115,2.384),(-1.471,1.789),(-2.48,1.789)],.0031,chalk2)
    stroke([(-2.114,2.387),(-2.11,1.789),(-2.039,1.789),(-2.041,1.86),(-2.114,1.86)],.0031,chalk2)
    for i in range(13):
        x=U(-2.49,-1.611)
        stroke([(x,1.339+i*.022),(x+U(.073,.381),1.35+i*.022)],.0025,mat=dull)
    b.done('粉笔画 | 飞机航迹与残题')
    label('日期','6月28日',chalk2,(2.253,y-.081,2.465),.119,face=kai)
    label('值日','值日生',chalk2,(2.321,y-.081,1.888),.113,face=kai)
def teacher(y):
    b=Batch()
    b.box(wood,(0,y-.877,.074),(6.62,1.751,.148))
    b.box(darkwood,(0,y-1.744,.084),(6.66,.045,.134))
    b.box(nickel,(0,y-1.757,.135),(6.64,.014,.024))
    b.pose((.474,y-1.247,.156))
    b.box(varnish,(0,0,.85),(1.693,.664,.064))
    b.box(wood,(0,0,.504),(1.512,.522,.671))
    b.box(darkwood,(0,-.27,.506),(1.264,.029,.47))
    b.box(wood,(0,-.295,.506),(1.207,.032,.438))
    for side in [-1,1]:
        b.box(wood,(.719*side,0,.411),(.099,.57,.821))
        b.box(rust,(.719*side,0,.058),(.12,.586,.101))
    for j in range(3):
        for i in range(R.randint(2,6)):
            x=-.62+j*.26+U(-.022,.018)
            h=.899+i*.041
            b.box(paper,(x,.012,h+.013),(.233,.299,.035),(0,0,U(-.057,.057)))
            b.box(pick([red,green,wood,dull]),(x,.012,h+.033),(.241,.309,.005))
    b.rod(iron,(.216,.12,.886),(.216,.12,1.054),.061,n=16)
    for j in range(9):
        b.rod(pick([wood,green,rust]),(.216,.12,1.018),(.216+U(-.091,.091),.12+U(-.064,.064),U(1.09,1.212)),.006,n=6)
    b.done('讲台与讲桌上的旧教案',.006)
    # Reading lamp, bulb under an enamel shade
    x=1.141;v=y-1.33;z=1.046
    b=Batch().pose((x,v,z))
    b.rod(iron,(0,0,0),(0,0,.039),.129,.113,28)
    b.line(nickel,[(0,0,.026),(.068,0,.331),(-.113,0,.56),(-.219,0,.535)],.014,n=9)
    for p in [(0,0,.039),(.068,0,.331),(-.113,0,.56)]:
        b.rod(iron,V(p)-Y*.027,V(p)+Y*.027,.031,n=10)
    b.rod(green,(-.198,0,.565),(-.265,0,.392),.071,.195,36,False)
    b.rod(worn,(-.264,0,.398),(-.273,0,.386),.185,.166,36)
    b.done('讲台 | 旧式台灯')
    light('讲台台灯 | 桌面','AREA',(x-.277,v,z+.371),17,(1.,.414,.101),.241,(x-.519,v-.055,z-.039))
    light('讲台台灯 | 回光','POINT',(x-.311,v-.107,z+.277),3,yellow,.22)
    light('板面反光','AREA',(1.439,v-.577,1.251),14,(1.,.49,.196),1.37,(1.285,y,2.257))
    haze('台灯下的粉尘',(x-.26,v-.28,z+.38),(1.824,1.223),yellow,.105)
def fan(x,y,z,phase,speed):
    b=Batch()
    b.rod(iron,(x,y,z+.1),(x,y,3.69),.019,n=12)
    b.rod(grey,(x,y,3.517),(x,y,3.68),.051,.143,16)
    b.rod(grey,(x,y,z+.004),(x,y,z+.132),.134,.105,24)
    b.done('吊扇 | 轴杆')
    b=Batch()
    b.rod(iron,(0,0,-.053),(0,0,.037),.117,.14,24)
    b.rod(grey,(0,0,-.081),(0,0,-.041),.058,.108,24)
    for j in range(3):
        b.pose((0,0,0),(0,0,TAU*j/3))
        b.box(iron,(.164,0,0),(.19,.074,.019))
        b.box(grey,(.462,0,.012),(.576,.155,.015),(rad(-8),0,0))
        b.box(rust,(.711,0,.012),(.024,.159,.019),(rad(-8),0,0))
    o=b.done('吊扇 | 风带动的叶片',.003);o.location=(x,y,z)
    keyed(o,'rotation_euler',[(f,(0,0,phase+speed*(f-337)/24.+.032*sin(f*.062))) for f in range(337,557,5)])
    linear(o)
def cloth(x,y,z,width,height,seed):
    mat=patina('棉麻窗帘',(.51,.522,.425),(.145,.119,.091),1.87,.883,0,1.7,.173,((.265,.493,.6),.085))
    vs=[];fs=[];m=25;n=34
    for j in range(n+1):
        v=j/n
        for i in range(m+1):
            u=i/m
            a=TAU*u*5.96+.31*sin(v*pi*1.17)
            rag=.045*sin(i*.97)+.013*cos(i*2.666)
            vs.append((x+.063*cos(a)+.103*sin(v*pi)+v*v*(.093+.128*cos(u*3.981)),y+width*(u-.5)*(1.+v*.153)+.049*sin(v*2.86+u),z-v*height+rag*v*v))
            if j<n and i<m:
                if j>n-5 and i in (1,18,20,21):continue
                q=j*(m+1)+i
                fs.append((q,q+1,q+m+2,q+m+1))
    o=prim('窗帘 | 斑驳棉布',vs,fs,[mat],smooth=True)
    o.shape_key_add(name='垂落')
    for j in range(2):
        key=o.shape_key_add(name='风 '+str(j+1));key.slider_min=-1.
        for k,v in enumerate(vs):
            a=(k//(m+1))/n;u=(k%(m+1))/m
            key.data[k].co.x+=a**1.62*(.175+.082*sin(u*5+seed+2.98*a+j*pi))
            key.data[k].co.y+=a*a*.06*sin(4.3*a+seed+j*2.)
            key.data[k].co.z+=a**3*.052*cos(6.1*u+seed)
        keyed(key,'value',[(f,.41+.44*sin(seed+f*(.058+j*.0347)+j*1.13)+.097*sin(f*.16+2*j)) for f in range(337,557,4)])


def desksurface():
    m=simple('课桌 | 橡木纹、划痕与蜡',(.3,.171,.085),.399)
    n=m.node_tree;bs=n.nodes['Principled BSDF']
    p=pos(n,-1680,426)
    v=mulv(n,p,(.87,18.22,13.6),-1440,338)
    g=noise(n,v,3.445,5,.65,-1188,161)
    g.node.inputs['Distortion'].default_value=2.36
    v2=mulv(n,p,(.21,8.5,3.82),-1440,644)
    f=noise(n,v2,32.1,4,.64,-1165,632)
    base=mathn(n,'ADD',g,f,-914,223)
    a=mathn(n,'MULTIPLY',base,.5,-680,286)
    put(n,bs.inputs[0],ramp(n,a,[(.22,(.066,.031,.01)),(.363,(.129,.058,.019)),(.49,(.247,.093,.022)),(.559,(.31,.153,.047)),(.652,(.418,.254,.111)),(.77,(.533,.32,.14))],-330,347))
    wet=noise(n,p,19.41,4,.76,-822,-236)
    put(n,bs.inputs['Roughness'],ramp(n,wet,[(.244,.18),(.48,.295),(.68,.49)],-494,-181))
    bump=node(n,'ShaderNodeBump',-229,-127);bump.inputs['Distance'].default_value=.00084;bump.inputs['Strength'].default_value=.318
    put(n,bump.inputs['Height'],f);put(n,bs.inputs['Normal'],bump.outputs[0])
    return m
def desk(name,x,y,a,plank,items):
    b=Batch().pose((x,y,0),(0,0,a))
    # Seat side toward camera, chalkboard at +Y
    b.box(plank,(0,0,.758),(.819,.526,.048))
    b.box(darkwood,(0,.205,.657),(.718,.034,.164))
    b.box(wood,(0,0,.578),(.726,.446,.031))
    b.rod(deskgreen,(-.321,.019,.241),(.321,.019,.241),.018,n=10)
    for i in [-1,1]:
        u=i*.321
        b.box(wood,(.352*i,0,.665),(.026,.448,.165))
        b.box(deskgreen,(u,.004,.304),(.045,.068,.546))
        b.box(deskgreen,(u,0,.048),(.058,.445,.052))
        for j in [-1,1]:
            b.box(black,(u,j*.192,.022),(.063,.074,.044))
            b.rod(nickel,(.359*i,j*.145,.636),(.373*i,j*.145,.636),.009,n=8)
    if items:
        for i in range(R.randrange(1,5)):
            x0=U(-.091,.065)
            b.box(pick([paper,paper2]),(x0,-.047,.604+i*.0217),(.221,.29,.022),(0,0,U(-.31,.45)))
    o=b.done(name,.0038)
    return o
def book(b,x,y,a,z=.782):
    b.pose((x,y,z),(0,0,a))
    b.box(paper2,(0,0,.008),(.159,.222,.013))
    b.box(pick([green,blue,paper,post,dull]),(0,0,.017),(.162,.225,.003))
    b.box(paper,(0,.021,.019),(.115,.047,.001))
    b.box(dull,(-.072,0,.016),(.014,.223,.008))
    for k in range(4):b.box(rust,(0,.03-k*.008,.0198),(.079,.0015,.0005))
def room_shell():
    b=Batch();w=Batch()
    b.box(bleach,(0,4.9,3.826),(8.9,12.2,.32))
    b.box(bleach,(0,-1.261,1.912),(8.97,.35,3.932))
    b.box(bleach,(0,10.98,1.849),(8.933,.366,3.723))
    b.box(paint,(0,10.803,.626),(8.479,.174,1.255))
    b.box(iron,(0,10.697,1.249),(8.503,.036,.036))
    b.box(iron,(0,10.702,.062),(8.594,.047,.123))
    b.box(bleach,(4.342,4.883,1.868),(.301,12.11,3.768))
    b.box(bleach,(-4.339,4.885,3.395),(.299,12.11,.612))
    for side in [-1,1]:
        x=side*4.198
        h=1.257 if side==1 else .921
        b.box(paint,(x,4.883,h*.5),(.155,12.06,h))
        b.box(iron,(x-side*.072,4.883,h),(.041,12.041,.039))
        b.box(dull,(x-side*.074,4.885,.062),(.014,12.065,.13))
    for j in range(4):
        y=.092+j*3.391
        b.box(bleach,(-4.218,y,2.006),(.361,.429,2.232))
        b.box(paint,(-4.153,y,.508),(.212,.443,1.049))
        b.box(edge,(0,y,3.552 if j!=3 else 3.666),(8.57,.321,.303 if j!=3 else .131))
        b.box(bleach,(4.185,y,2.397),(.243,.317,2.323))
        b.box(paint,(4.17,y,.616),(.221,.339,1.284))
        if j==3:continue
        yc=y+1.696
        classroom_window(w,-4.182,yc,.928,3.008,2.20,6,bars=1)
        w.rod(grey,(-3.944,y-.128,3.188),(-3.944,y+3.485,3.188),.019,n=10)
        for shift in [-1,1]:
            width=U(.565,.938)
            center=yc+shift*1.162
            cloth(-3.965,center,3.096,width,U(2.09,2.63),R.random()*15)
            for k in range(7):w.rod(iron,(-3.944,center+(k-3)*width/7.,3.195),(-3.944,center+(k-3)*width/7.,3.054),.008)
    b.box(bleach,(-4.219,10.56,2.143),(.351,.48,2.559))
    b.box(bleach,(-4.219,-.536,2.018),(.351,1.16,2.39))
    b.done('教室 | 抹灰墙体、绿漆墙裙与横梁',.011)
    w.done('教室 | 大开间钢窗与帘钩',.004)
    b=Batch()
    # A partially open side door facing the passage.
    for y in (1.36,9.254):
        b.box(hole,(4.089,y,1.122),(.071,1.173,2.263))
        for i in [-1,1]:b.box(darkwood,(4.07,y+i*.58,1.149),(.139,.113,2.334))
        b.box(darkwood,(4.078,y,2.269),(.14,1.245,.119))
        door(b,(4.038,y-.52,.014),pi*.5+.428 if y>5 else pi*.5+.06,1.062,1)
        b.box(blue,(4.067,y,2.53),(.064,.762,.221))
        label('教室 | 班级牌 '+str(y),'初三二班',milk,(4.03,y,2.535),.113,rot=-pi/2)
    b.box(darkwood,(4.095,5.189,2.019),(.081,3.773,1.318))
    for i in range(7):
        for k in range(2):
            b.box(named('碎窗 · '+str((i+2*k)%4)),(4.04,3.605+.523*i,1.719+.601*k),(.033,.481,.557))
    for k in range(3):b.rod(rust,(3.892,-1.,3.316-.069*k),(3.892,10.701,3.316-.069*k),.031)
    for vx in (-3.413,3.413):
        b.box(darkwood,(vx,10.71,3.025),(.481,.211,.59))
        b.box(iron,(vx,10.588,3.025),(.39,.048,.514))
        for k in range(10):b.box(black,(vx,10.557,2.833+k*.044),(.346,.025,.018))
        b.line(wire,[(vx,10.646,3.275),(vx,10.611,3.416),(vx+.511,10.574,3.328),(vx+.649,10.658,3.693)],.009,n=5)
    b.box(bone,(3.731,10.641,1.41),(.269,.064,.162))
    for k in range(3):b.box(iron,(3.656+k*.075,10.595,1.419),(.041,.023,.058))
    b.done('教室 | 木门、广播喇叭与电闸',.005)
    boardnotes('教室 | 学习园地',(-3.476,10.656,1.975),0,1.089,'课 程 表')
    boardnotes('教室 | 学生值日表',(3.46,10.665,1.98),0,1.111,'班 级 公 约')
def arrange():
    plank=desksurface()
    b=Batch()
    for j in range(7):
        for i in range(6):
            if (j,i) in [(0,2),(2,4),(3,3),(6,0)]:continue
            x=[-3.22,-2.136,-1.032,.878,1.915,2.98][i]+U(-.089,.131)
            y=.988+1.183*j+U(-.146,.134)
            theta=U(-.13,.14)
            if (j,i)==(4,1):
                x,y,theta=-2.136,5.813,.0
                desk('特写 | 窗边课桌',x,y,theta,plank,True)
                continue
            if (j,i) in [(3,1),(4,4),(5,3),(2,1)]:theta+=U(.34,.73)
            desk('旧课桌  %02d 排 · %02d 列'%(j+1,i+1),x,y,theta,plank,R.random()<.21)
            if (j,i) in [(1,2),(3,4),(6,3),(4,2),(5,1),(5,0),(3,1)]:continue
            if R.random()<.8:
                align=U(-.091,.133)
                chair('旧木椅  %02d 排 · %02d 列'%(j+1,i+1),(x+U(-.073,.079),y-.53,.0),pi+theta+align)
            else:
                chair('歪斜的椅子',(x+U(-.2,.209),y-.517,.0),pi+U(-.864,.83))
            if R.random()<.36:book(b,x+U(-.184,.131),y+U(-.09,.089),theta+U(-.44,.554))
            elif R.random()<.48:
                b.pose((x+U(-.184,.131),y,.784),(0,0,theta+U(-.741,.447)))
                b.poly(pick([paper,paper2]),[(-.096,-.109,0),(.119,-.109,.001),(.117,.109,.002),(.018,.147,.017),(-.105,.134,.0)])
    b.done('散落的课本与试卷')
    chair('空教室 | 过道中倒伏的椅子',(.167,6.298,.258),.568,-pi/2)
    chair('空教室 | 椅子放上桌', (2.087,4.473,1.659),2.715,pi)
    grit('教室',4.,.045,9.317,519)
def lightroom():
    for i,y in enumerate([1.792,5.186,8.502]):
        light('窗外 | 斜落的月光','AREA',(-5.635,y+.789,3.427),[44,66,91][i],(.258,.612,1.),1.156,(-.378,y-.518,.648),ratio=1.432)
        light('窗外 | 穿过破窗','SPOT',(-6.562,y+.906,4.342),[685,927,1092][i],(.315,.687,1.),.065,(.222,y-1.319,.24),42,blend=.407)
    light('窗外 | 斜掠黑板','AREA',(-3.201,7.338,2.957),91,(.227,.617,1.),1.63,(-.37,10.698,1.82),ratio=.612)
    light('教室 | 蓝色返光','AREA',(.0,5.143,.678),26,(.27,.619,1.),3.05,(0,5.213,3.72))
    light('教室 | 天花漫反射','AREA',(.036,5.032,3.339),12,(.296,.57,.953),3.226,(.046,6.441,.191))
    light('走廊 | 门缝的余光','AREA',(3.863,8.972,1.925),31,(1.,.498,.164),1.427,(1.036,6.547,.815),ratio=.16)
    light('走廊 | 旧铁窗','AREA',(3.726,2.542,1.988),21,yellow,1.542,(2.1,3.877,.749),ratio=.32)
    haze('粉尘 | 前窗',(-2.673,8.568,2.083),(6.106,5.929),(.247,.609,1.),.092)
    haze('粉尘 | 后窗',(-3.226,4.113,1.762),(4.118,4.915),(.216,.511,1.),.112)
    haze('粉尘 | 讲台',(.169,9.17,1.365),(9.541,7.188),(.266,.558,.842),.021)
def schoolroom():
    R.seed(237911)
    section('20  /  初三二班 · 窗与墙')
    track('03   /   初三二班 · 明天见',337,480,(1.079,-.114,1.453),(-.261,3.708,1.254),(-1.173,10.345,1.658),(-.283,10.318,1.631),24.8,2.169,(7.46,6.736),.047)
    indoor_floor('初三二班',4.194,12.16,-1.265,.594)
    room_shell()
    outside('教室',-4.301,.0,10.43,6,337,552)
    section('21  /  黑板 · 粉笔字与时钟')
    room_clock(10.738);chalkboard(10.669);teacher(10.59)
    section('22  /  课桌椅与练习簿')
    arrange()
    section('23  /  吊扇 · 日光灯 · 灯光')
    for x,y,z,a,d in [(-1.38,5.821,2.791,1.63,.274),(1.52,7.658,2.926,1.17,.081)]:fan(x,y,z,a,d)
    for x in (-2.41,.0,2.41):
        for y in (2.46,6.377,9.183):
            if x==0.0 and y>7:continue
            shade_tube('教室 | 熄灭的灯管',(x,y,3.184),unlit,0,teal,angle=.318 if x>2 and y<3 else .0)
    lightroom()
    insert()
    finish_detail()


def finish_detail():
    section('25  /  窗下斜光 · 雨滴')
    # Close to the windows the light catches the edge of the rain and motes of chalk.
    rain=emit('窗下 | 雨迹',(.498,.795,1.),.84)
    b=Batch()
    for j in range(6811):
        p=V((U(-4.69,-4.36),U(-.9,10.49),U(0,39.147)))
        q=p+V((0,.012,-U(.031,.174)))
        b.poly(rain,[p-Y*.0029,q-Y*.006,q+Y*.00321,p+Y*.0018])
    o=b.done('窗下 | 迎风的斜雨');o.visible_shadow=False;o.visible_diffuse=False;o.display_type='BOUNDS'
    keyed(o,'location',[(337,(0,0,0)),(552,(0,2.326,-35.42))]);linear(o)
    speck=emit('明尘 | 微光',(.673,.796,.789),.421)
    for j in range(3):
        b=Batch()
        for i in range(212):
            x=U(-3.871,-.615) if i<146 else U(-.467,2.855)
            y=U(7.116,10.02)
            z=U(.538,3.274)
            r=U(.00052,.00293)
            b.poly(speck,[(x-r,y,z-r),(x+r,y,z-r),(x,y,z+r)])
        o=b.done('浮尘 | 粉笔灰');o.visible_shadow=o.visible_diffuse=o.visible_glossy=False
        keyed(o,'location',[(f,(.084*cos(f*.038+j)+.0021*(f-341),.07*sin(f*.02+j),.067*cos(f*.049+j)-.00168*(f-337))) for f in range(337,557,7)])
        linear(o)
    # A cool reflection shifts on the desktop as cloud passes.
    rim=light('纸飞机 | 云隙微光','AREA',(-2.145,6.053,1.224),.059,(.49,.817,1.),.134,(-2.1,5.826,.81),ratio=.41)
    keyed(rim.data,'energy',[(337,.063),(480,.063),(494,.094),(509,.235),(536,.337),(552,.312)])
    # Delicate broken window panes with a few remaining triangular fragments.
    b=Batch()
    for i in range(15):
        y=.32+i*.514 if i<6 else 3.706+((i-6)%6)*.514+3.392*((i-6)//6)
        if i in (4,6,9,11,13):continue
        x=-4.182
        b.poly(named('碎窗 · 2'),[(x,y,.987),(x,y+.452,.987),(x,y+.455,U(1.32,1.66)),(x,y+.373,1.194),(x,y+.291,1.238),(x,y+.123,1.095),(x,y,U(1.21,1.57))])
    b.done('窗框 | 残留的三角碎片')


def insert():
    section('24  /  窗边 · 纸飞机')
    x=-2.136;y=5.813;z=.782
    # The same battered desk remains in place across the wide and the insert.
    eye0=V((x+.216,y-.751,z+.521));eye1=V((x-.049,y-.576,z+.407))
    target0=V((x-.019,y+.007,z+.043));target1=V((x-.014,y+.013,z+.044))
    cam=track('04   /   纸飞机',481,552,eye0,eye1,target0,target1,51.,4.91,((eye0-target0).length-.043,(eye1-target1).length+.006),-.019)
    # A thread-sewn exercise book, with school imprint and handwritten class line.
    faded=patina('簿册 | 褪色的湖蓝纸',(.131,.242,.186),(.072,.142,.129),8.36,.81,0,1.9,.38)
    ink=simple('簿册 | 印刷油墨',(.017,.045,.051),.72)
    ruling=simple('簿册 | 方格线',(.244,.317,.314),.64)
    pencilblue=patina('文具 | 蓝漆',(.028,.132,.239),(.079,.04,.012),19,.366,0,1,.24)
    pulp=patina('折纸 | 暖白细纤维',(.762,.703,.568),(.622,.565,.438),62.11,.811,0,1,.181)
    b=Batch()
    center=V((x-.148,y-.014,z+.001));ang=.236
    b.pose(center,(0,0,ang))
    for k in range(10):
        b.box(paper2 if k%3 else paper,(0,U(-.00048,.00048),.0004+.00093*k),(.179+U(-.0004,.00034),.236,.0009),(0,0,U(-.002,.002)))
    b.box(faded,(0,0,.01015),(.182,.242,.00143))
    b.box(ink,(-.086,0,.01094),(.011,.243,.00044))
    for j in [-1,1]:
        b.box(ink,(j*.0777,.0,.01097),(.00045,.219,.00013))
        b.box(ink,(0,j*.1096,.01097),(.156,.00043,.00013))
    for v in (.034,.03,.067,.071,-.031,-.054,-.078,-.101):
        b.box(ink,(0,v,.01117),(.142,.00047,.00013))
    b.box(faded,(-.086,0,.01142),(.00114,.242,.0002))
    for i in range(20):b.box(paper2,(-.085,-.111+.0114*i,.01172),(.00034,.00536,.00018))
    b.done('纸飞机旁 | 明德中学练习本',.000034)
    def flat(name,body,mat,pos,height,width=None,face=None):
        o=label(name,body,mat,(0,0,0),height,width,extr=.00016,face=face)
        o.location=center+Euler((0,0,ang)).to_matrix()@V(pos)
        o.rotation_euler=(0,0,ang)
        o.data.transform(Matrix.Diagonal((1.,1.,.024,1.)))
    flat('练习本 | 标题','练  习  本',ink,(0,.049,.01143),.022,.099,kai)
    flat('练习本 | 校名','明 德 中 学',ink,(0,-.092,.01143),.0069,.067,kai)
    flat('练习本 | 班别','班 级',ink,(-.052,-.044,.0114),.0054,.021)
    flat('练习本 | 姓名','姓 名',ink,(-.052,-.067,.0114),.0054,.021)
    flat('蓝黑水笔 | 三年二班','初三（二）班',ink,(.009,-.0427,.01157),.0097,.073,hand)
    # Folded glider, creased spine and doubled wing edge. Metre units.
    centerplane=V((x+.056,y+.013,z+.01187))
    angle=-.355
    b=Batch();seam=Batch()
    nose=V((-.149,0,.001))
    A=V((.104,0,-.01183));B=V((.102,0,.058))
    b.poly(pulp,[nose,V((-.034,0,.00027)),A,B])
    for direction in [-1,1]:
        def pt(x1,y1,z1):return V((x1,y1*direction,z1))
        fold=pt(.094,.0041,.0569)
        tail=pt(.098,.101,.072)
        corner=pt(.081,.111,.0737)
        nick=pt(.09,.009,.0589)
        a=pt(-.148,.0009,.0017)
        b.poly(pulp,[a,pt(-.034,.0011,.00011),pt(.099,.002,-.0113),fold])
        b.poly(pulp,[a,fold,tail,corner])
        b.poly(paper2,[a,corner,pt(.054,.1,.066)])
        b.poly(pulp,[a,pt(-.033,.008,.0236),pt(.09,.003,.0027)])
        b.poly(pulp,[a,nick,pt(.075,.033,.0611)])
        b.poly(pulp,[pt(-.078,.0344,.0247),pt(.0813,.111,.0739),pt(.0456,.104,.0589)])
        seam.rod(paper2,a,fold,.00041,n=5)
        for j in range(1,14):
            f=j/15
            p=a.lerp(fold,f)+Z*.00054
            q=a.lerp(corner,f)+Z*.00041
            r=a.lerp(tail,f)+Z*.00041
            b.poly(ruling,[p,q,q+X*.000165,p+X*.000165])
    join=seam.done('纸飞机 | 折痕');join.location=centerplane;join.rotation_euler.z=angle
    plane=b.done('纸飞机 | 作业纸折翼')
    plane.location=centerplane
    plane.rotation_euler.z=angle
    sol=plane.modifiers.new('纸张厚度 0.13 mm','SOLIDIFY');sol.thickness=.00013
    bev=plane.modifiers.new('折痕','BEVEL');bev.width=.000091;bev.segments=2
    # A fountain of shallow worn dents and scratches along the front edge.
    b=Batch().pose((x,y,z+.000067))
    for i in range(195):
        ux=U(-.39,.389);uy=U(-.257,.25)
        l=U(.002,.032)
        if i<77:uy=U(-.258,-.202)
        b.poly(pick([rust,darkwood,wood,wood,wood,varnish]),[(ux,uy,.00002),(ux+l,uy+U(-.0008,.0019),.00001),(ux,uy+U(.00012,.00062),.000031)])
    for a0 in range(54):
        a=TAU*a0/54.
        if R.random()<.23:continue
        b.rod(darkwood,(.238+.041*cos(a),.136+.041*sin(a),.000059),(.238+.041*cos(a+.125),.136+.041*sin(a+.125),.000062),U(.00021,.00076),n=4)
    b.done('课桌 | 刻痕与杯底水印')
    b=Batch().pose((x+.109,y-.101,z+.0044),(0,0,-.396))
    b.rod(pencilblue,(-.068,0,0),(.072,0,0),.00417,n=6)
    b.rod(paper,(-.0673,0,0),(-.083,0,0),.004,.0008,n=6)
    b.rod(black,(-.082,0,0),(-.086,0,0),.001,.00016,n=7)
    b.rod(nickel,(.071,0,0),(.083,0,0),.00436,n=14)
    b.rod(red,(.0811,0,0),(.089,0,0),.00402,n=12)
    for u in (.072,.075,.079,.081):b.rod(iron,(u,0,0),(u+.0007,0,0),.00442,n=14)
    b.done('蓝漆铅笔 | 笔尖与铜帽')
    b=Batch().pose((x+.193,y-.039,z+.0073),(0,0,.182))
    b.box(milk,(0,0,0),(.056,.023,.014));b.box(post,(.011,0,0),(.024,.0245,.0148))
    b.box(blue,(.018,0,0),(.006,.025,.015))
    b.done('半截橡皮',.002)
    # Beads left by windblown rain.
    water=simple('水滴 | 湿木纹折光',(.104,.077,.043),.061,.5)
    water.node_tree.nodes['Principled BSDF'].inputs['Coat Weight'].default_value=.63
    b=Batch()
    for i in range(124):
        u,v=U(-.4,.383),U(-.247,.24)
        if -.249<u<.147 and -.134<v<.177:continue
        r=.00076+.00496*R.random()**3
        p=V((x+u,y+v,z+.00004))
        pts=[];faces=[]
        for k in range(4):
            az=k*.466
            for j in range(10):
                a=j*TAU/10
                pts.append(p+V((cos(a)*r*1.115*cos(az),sin(a)*r*cos(az),r*.62*sin(az))))
                if k<3:faces.append((10*k+j,10*k+(j+1)%10,10*k+(j+1)%10+10,10*k+j+10))
        faces.append(tuple(range(30,40)))
        b.add(pts,faces,water)
    b.done('课桌 | 雨水珠',smooth=True)
    # Reflected light under the billowing curtain and a warm edge from the teacher's desk.
    light('折痕 | 窗下蓝光','AREA',(x-.451,y+.323,z+.365),1.155,(.34,.693,1.),.269,(x,y,z+.01),ratio=1.39)
    light('折痕 | 琥珀反射','AREA',(x+.357,y+.539,z+.229),.474,(1.,.52,.184),.152,(x+.02,y,z+.02))

def build():
    interval(ext,1,216)
    ids={o.name for o in s.objects}
    a=corridor()
    interval([o for o in s.objects if o.name not in ids],217,336)
    log('corridor',len(s.objects))
    if 'corridor' not in args:
        ids={o.name for o in s.objects}
        schoolroom()
        interval([o for o in s.objects if o.name not in ids],337,552)
        log('room',len(s.objects))
    s.frame_set(1);bpy.context.view_layer.update()
    if 'save' in args:
        bpy.data.orphans_purge(do_recursive=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(dev/'interiors.blend'),compress=True)
    print('RESULT',json.dumps(dict(objects=len(s.objects),frames=s.frame_end)))
build()
