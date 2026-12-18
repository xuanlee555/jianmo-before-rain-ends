"""雨停以前 · AFTER THE BELL
blender -b --factory-startup --python-exit-code 1 -P scripts/rain_school/build.py -- save
Coordinates in metres. North is +Y, film axis nearly north. No external textures."""
from pathlib import Path
import bpy, sys, math, random, time, json, os
from math import sin,cos,pi,radians as rad,sqrt
from mathutils import Vector as V, Euler, Matrix
from bpy_extras.anim_utils import action_get_channelbag_for_slot
import numpy as np
root=Path(__file__).resolve().parents[2]
home=root/'output'/'雨停以前'
dev=home/'制作'
dev.mkdir(exist_ok=True,parents=True)
sys.dont_write_bytecode=True
for sk in ('expert','lighting-rendering','animation'):
    sys.path.append(str(root/'vendor/blender'/('scenario-blender-'+sk)/'scripts'))
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
t0=time.time()
def log(*a): print("SCHOOL",round(time.time()-t0,2),*a,flush=True)
if not bpy.app.background or bpy.data.filepath:
    raise RuntimeError("Build the shot in a fresh background Blender process.")
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.name='雨停以前   /   01 操场'
s.render.fps=24
END=216
s.frame_start=1
s.frame_end=END
s.render.resolution_x=1920
s.render.resolution_y=864
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=16
s.render.engine='CYCLES'
s.cycles.samples=64
s.cycles.max_bounces=3
s.cycles.diffuse_bounces=1
s.cycles.glossy_bounces=2
s.cycles.transparent_max_bounces=8
s.cycles.transmission_bounces=2
s.cycles.sample_clamp_indirect=3.
s.cycles.caustics_reflective=False
s.cycles.caustics_refractive=False
s.cycles.use_denoising=True
s.cycles.use_adaptive_sampling=False
s.cycles.seed=71
s.render.use_persistent_data=True
s.view_settings.view_transform='AgX'
s.view_settings.look='AgX - Medium High Contrast'
s.view_settings.exposure=.28
s.render.filepath='//制作/镜头/雨_'
s.render.use_motion_blur=False
s.render.film_transparent=False
s.unit_settings.system='METRIC'
bpy.context.preferences.filepaths.save_version=0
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
stucco=patina('01 斑驳的石灰 · 旧象牙白',(.58,.536,.406),(.051,.056,.038),.72,.75,0,3.5,.52)
edge=patina('02 水泥檐口 · 水渍',(.395,.376,.327),(.023,.029,.018),1.2,.51,0,5.3,.5)
green=patina('03 湖绿墙裙 · 碱蚀',(.091,.204,.171),(.017,.032,.025),1.4,.54,0,2.5)
brick=patina('04 赭石面砖 · 旧红',(.273,.098,.055),(.045,.023,.018),1.9,.65,0,1.6)
treads=patina('05 湿石阶',(.24,.24,.21),(.038,.042,.032),1.9,.25,0,1.6)
rust=patina('06 锈钢',(.115,.052,.021),(.024,.023,.019),4,.44,.54)
iron=patina('07 窗框 · 剥落的墨绿漆',(.074,.12,.112),(.024,.013,.008),4,.37,.45)
grey=patina('08 铅灰漆',(.31,.33,.31),(.036,.036,.021),2.4,.4,.49)
red=patina('09 褪色的朱砂漆',(.51,.05,.014),(.072,.019,.008),1.2,.42,.32,2)
wood=patina('10 樟木课桌',(.30,.134,.044),(.065,.024,.008),2,.51,0,6)
paper=patina('11 渍纸',(.65,.527,.317),(.285,.19,.083),6,.8)
black=simple('沥青缆线',(.009,.012,.014),.49,.15)
hole=simple('暗部',(.006,.009,.009),.975)
dull=simple('阴翳 · 暗绿',(.045,.065,.059),.72)
milk=simple('乳白釉',(.63,.63,.55),.32)
cold=(.38,.81,.94)
sodium=(1.,.42,.12)
warm=(1.,.51,.185)
lit=emit('门楣 · 钨丝',warm,11.)
fluor=emit('走廊 · 旧汞灯',cold,6.)
glasses=[simple('碎窗 · '+str(i),(.02,.045,.054),.10+.024*i,.55,(cold,k)) for i,k in enumerate([.002,.0055,.010,.001,.0035])]
amber=[simple('茶玻璃 · '+str(i),(.18,.082,.025),.24,.14,(warm,k)) for i,k in enumerate([.24,.49,.82,.14])]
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
def mood():
    section('08  /  天光 · 云层')
    w=bpy.data.worlds.new('蓝黑色的积雨云')
    s.world=w
    nt=w.node_tree
    bg=nt.nodes['Background']
    p=node(nt,'ShaderNodeTexCoord',-1250,120).outputs['Generated']
    v=mulv(nt,p,(.72,1.,3.3),-1070,120)
    a=noise(nt,v,3.5,7,.68,-880,120)
    cloud=ramp(nt,a,[(.2,(.014,.037,.074)),(.4,(.041,.102,.17)),(.54,(.13,.238,.32)),(.68,(.29,.46,.59)),(.91,(.45,.6,.74))],-620,140)
    put(nt,bg.inputs[0],cloud);bg.inputs[1].default_value=.285
    moon=light('高窗 · 冷月','AREA',(-15,-11,19),1820,(.32,.58,1.),8,(0,0,3))
    light('操场尽头 · 逆光','AREA',(-11.6,-1.7,8.27),1080,(.35,.68,1.),4,(-5,-14,1))
    light('楼后 · 银边','AREA',(13,5,15),4100,(.42,.67,1.),8,(4,-11,2))
    return moon
def dolly():
    section('00  /  镜头  24 fps')
    cam=ob('A1  /  雨停以前  ·  24mm',bpy.data.cameras.new('24 mm  /  T 2.8'))
    s.camera=cam
    c=cam.data;c.lens=24.;c.sensor_width=36.;c.clip_end=260
    c.passepartout_alpha=1.
    c.dof.use_dof=True;c.dof.aperture_fstop=2.8
    c.dof.aperture_blades=9
    target=ob('跟焦  /  门楣',None);target.location=(0,-3.38,3.7)
    c.dof.focus_object=target
    for f in list(range(1,END+1,5))+([END] if (END-1)%5 else []):
        t=(f-1)/(END-1)
        u=.65*t+.35*(3*t*t-2*t**3)
        cam.location=(-2.55+1.62*u,-30.45+9.55*u,1.48-.31*u)
        aim=(.115-.15*u,-1.5,5.73-2.62*u)
        cam.rotation_euler=(V(aim)-cam.location).to_track_quat('-Z','Y').to_euler()
        for path in ('location','rotation_euler'):cam.keyframe_insert(data_path=path,frame=f)
    linear(cam)
    for f,n in [(1,'01  |  球场'),(69,'02  |  掠过篮架'),(120,'03  |  窗后'),(175,'04  |  门厅'),(216,'05  |  雨未停')]:s.timeline_markers.new(n,frame=f)
    return cam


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
F=.72
H=3.55
T=F+3*H
B=4.08
W=3.0+5*B
def panes(b,x,y,z,w,h,n,k,mats=glasses,structure=iron,broken=.16):
    dx=w/n;dz=h/k
    for i in range(n+1):
        b.box(structure,(x-w/2+i*dx,y,z+h/2),(.069 if i in (0,n) else .041,.125,h+.032))
    for j in range(k+1):
        b.box(structure,(x,y-.009,z+j*dz),(w,.132,.059 if j in (0,k) else .04))
    for i in range(n):
        for j in range(k):
            u=x-w/2+i*dx;v=z+j*dz; m=pick(mats)
            if R.random()<broken:
                if R.random()<.64:
                    pts=[(u,y,v),(u+dx,y,v),(u+dx,y,v+dz*U(.21,.78)),(u+dx*.79,y,v+dz*.19),(u+dx*.6,y,v+dz*.29),(u+dx*.37,y,v+dz*.07),(u+dx*.19,y,v+dz*.24),(u,y,v+dz*U(.39,.92))]
                    b.poly(m,pts)
                    if R.random()>.4:b.poly(m,[(u,y,v+dz),(u,y,v+dz*.84),(u+.16*dx,y,v+dz*.62),(u+dx*.3,y,v+dz*.92),(u+dx*.78,y,v+dz)])
            else:b.box(m,(u+dx/2,y+.007,v+dz/2),(dx-.019,.013,dz-.022),(U(-.045,.045),0,0))
def classroom():
    section('01  /  教学楼 · 外廊')
    base=Batch()
    base.box(edge,(0,4,F/2-.02),(W*2,8.5,F+.04))
    base.box(green,(0,-.284,F-.22),(W*2,.1,.3))
    base.box(stucco,(0,8.14,(T+F)*.5),(W*2,.32,T-F))
    for side in [-1,1]:
        base.box(stucco,(side*(W-.14),4.06,(T+F)*.5),(.28,8.13,T-F))
        for j in range(6):
            x=side*(3.+B*j)
            base.box(edge,(x,.095,(T+F)/2),(.36,.44,T-F+.12))
            base.box(green,(x,.09,F+.86),(.39,.48,1.724))
            base.box(stucco,(x,.06,F+.19),(.49,.57,.396))
    base.done('主体  /  结构柱与基座',.023)
    for fl in range(3):
        z=F+fl*H
        b=Batch(); w=Batch(); rail=Batch()
        b.box(edge,(0,3.95,z+H-.137),(W*2+.64,8.93,.274))
        b.box(stucco,(0,-.45,z+H-.348),(W*2+.56,.22,.235))
        b.box(green,(0,-.604,z+H-.175),(W*2+.56,.03,.13))
        b.box(treads,(0,-.568,z+H-.035),(W*2+.71,.21,.07))
        for side in [-1,1]:
            for j in range(5):
                x=side*(3.+B*(j+.5))
                b.box(stucco,(x,2.23,z+2.93),(B,.23,.74))
                b.box(stucco,(x-side*1.98,2.23,z+1.28),(.12,.23,2.56))
                b.box(stucco,(x+side*1.94,2.23,z+1.28),(.20,.23,2.56))
                if j%2==0:
                    b.box(stucco,(x-side*.695,2.23,z+1.28),(.285,.23,2.56))
                    b.box(iron,(x-side*1.39,2.19,z+2.175),(1.16,.22,.114))
                    panes(w,x-side*1.37,2.21,z+2.21,1.05,.34,2,1)
                    if R.random()<.78:
                        angle=pick([0,0,.37,1.05,-.96,-.55])
                        w.pose((x-side*1.906,2.204,z), (0,0,angle))
                        w.box(iron,(side*.525,.002,1.048),(1.05,.086,2.094))
                        w.box(green,(side*.525,-.054,.59),(.87,.032,.87))
                        w.box(pick(glasses),(side*.525,-.063,1.58),(.86,.031,.73))
                        w.box(grey,(side*.91,-.096,1.05),(.095,.045,.17))
                        w.pose()
                    x1=x+side*.654;ww=2.33
                else:x1=x-.04*side;ww=3.6
                b.box(green,(x1,2.232,z+.50),(ww+.10,.25,1))
                b.box(edge,(x1,2.087,z+.982),(ww+.2,.32,.095))
                panes(w,x1,2.21,z+1.,ww,1.56,5 if ww>3.0 else 4,2)
                if fl>0:
                    rail.box(stucco,(x,-.071,z+.18),(B,.19,.36))
                    rail.box(edge,(x,-.071,z+.36),(B,.235,.085))
                    rail.box(green,(x,-.179,z+.18),(B,.021,.15))
                    if (fl,side,j) not in [(1,-1,2),(2,1,0),(1,1,3)]:
                        rail.box(grey,(x,-.054,z+1.04),(B,.087,.078))
                        rail.box(iron,(x,-.043,z+.91),(B,.032,.036))
                        for k in range(-11,12):
                            if R.random()<.065:continue
                            rail.box(iron,(x+k*.164,-.055,z+.697),(.027 if k%6 else .058,.048,.63))
                    else:
                        for idx in [-1,1]:
                            rail.rod(iron,(x+idx*1.97,-.05,z+1.04),(x+idx*.86,-.28,z+.69),.031)
                if not j%2:
                    rail.box(dull,(x,1.15,z+3.14),(1.34,.23,.1))
                    power=(fl==1 and side==-1 and j==2) or (fl==0 and side==1 and j==2)
                    rail.box(fluor if power else grey,(x,1.15,z+3.073),(1.19,.08,.044))
                    if power:light('教室 · 廊灯','AREA',(x,1.12,z+3.),135 if fl else 95,cold,1.15,(x,1.41,z+.3),ratio=.16)
            if fl==2:
                b.box(stucco,(side*12.9,.0,T+.32),(20.88,.3,.64))
                b.box(edge,(side*12.9,.0,T+.665),(21.,.44,.11))
        b.done('0%dF  /  抹灰墙体与飞檐'%(fl+1),.012)
        w.done('0%dF  /  钢窗、碎玻璃、教室门'%(fl+1))
        rail.done('0%dF  /  阳台栏杆和日光灯'%(fl+1),.005)
def clockwork():
    section('02  /  钟楼 · 门厅')
    b=Batch(); cx=0;cz=11.86
    for m,r,y1,y2 in [(edge,1.46,-1.94,-2.07),(iron,1.29,-2.062,-2.19),(grey,1.22,-2.184,-2.20)]:
        b.rod(m,(cx,y1,cz),(cx,y2,cz),r,n=72)
    face=simple('时钟 · 氧化的珐琅',(.615,.634,.511),.44,.1,((.37,.65,.83),.064))
    b.rod(face,(cx,-2.196,cz),(cx,-2.226,cz),1.168,n=72)
    for i in range(60):
        a=TAU*i/60; l=.26 if i%15==0 else .18 if i%5==0 else .076
        b.box(iron if i%5 else black,((1.125-l/2)*sin(a),-2.241,cz+(1.125-l/2)*cos(a)),(.072 if not i%5 else .026,.03,l),(0,a,0))
    for mins,l,r,y in [(53,.89,.045,-2.29),(19.4,.63,.058,-2.255)]:
        a=mins*TAU/60
        b.rod(black,(-.12*sin(a),y,cz-.12*cos(a)),(l*sin(a),y,cz+l*cos(a)),r,.024)
    b.rod(rust,(0,-2.216,cz),(0,-2.352,cz),.094,n=16)
    b.done('停在三点五十三分的校钟')
def foyer():
    section('02  /  钟楼 · 门厅')
    b=Batch();w=Batch()
    for side in (-1,1):
        x=side*2.59
        b.box(stucco,(x,-.425,8.85),(.867,2.73,9.64))
        b.box(brick,(side*2.65,-1.842,8.86),(.39,.12,9.52))
        b.box(edge,(side*2.986,-1.928,8.9),(.19,.25,9.54))
        b.box(green,(side*2.326,-1.928,8.85),(.129,.24,9.48))
        b.box(stucco,(side*2.906,-.435,2.07),(.40,2.48,3.98))
        b.box(green,(side*2.903,-1.69,1.57),(.43,.13,1.69))
        b.box(iron,(side*2.156,-1.33,7.11),(.088,.075,5.96))
        for j in range(1,24):
            b.box(edge,(side*2.638,-1.909,4.15+j*.391),(.376,.025,.02))
    b.box(stucco,(0,-.673,11.82),(5.92,2.37,3.88))
    b.box(brick,(0,-1.905,11.84),(4.25,.115,3.56))
    for z in (9.99,13.68,13.97):
        b.box(edge,(0,-.21,z),(6.50,3.89,.215))
        b.box(stucco,(0,-2.158,z+.022),(6.59,.15,.095))
    b.box(green,(0,-.33,13.82),(6.15,3.11,.166))
    b.box(edge,(0,2.76,13.91),(6.45,4.4,.245))
    b.box(stucco,(0,2.97,12.56),(5.92,4.17,2.53))
    for k in range(-2,3):
        b.box(stucco,(k*.793,-1.72,7.03),(.111,.421,5.75))
    for j in range(2):
        z=4.11+j*2.92
        panes(w,0,-1.48,z,4.29,2.73,10,4,glasses,grey,.35)
        b.box(edge,(0,-1.49,z+2.81),(4.31,.63,.18))
    w.box(dull,(0,1.28,7.2),(4.39,.22,5.8))
    # Landing, canopy, mouldings and lettering
    b.box(treads,(0,-2.015,F*.5),(6.69,3.52,F))
    for j in range(5):
        h=F*(5-j)/6
        b.box(treads,(0,-3.94-j*.336,h/2),(6.68,.342,h))
        b.box(grey,(0,-4.111-j*.336,h-.023),(6.703,.025,.043))
    for side in (-1,1):
        for j in range(2):
            x=side*(2.645+.62*j)
            b.box(stucco,(x,-3.15,2.19),(.351,.55,3.39))
            b.box(green,(x,-3.157,1.19),(.406,.591,1.48))
            b.box(edge,(x,-3.159,.696),(.471,.638,.452))
            b.box(red,(x,-3.159,1.946),(.415,.60,.05))
        b.box(edge,(side*3.454,-3.62,.51),(.316,3.63,1.02))
        b.box(green,(side*3.454,-3.62,1.044),(.36,3.64,.081))
        b.box(green,(side*3.455,-3.625,1.25),(.097,3.67,.08))
        for i in range(6):b.box(iron,(side*3.455,-1.95-i*.68,1.16),(.047,.05,.25))
    b.box(stucco,(0,-2.613,3.624),(7.61,3.36,.23))
    b.box(edge,(0,-2.56,4.057),(7.725,3.414,.8))
    b.box(stucco,(0,-4.3,4.063),(7.71,.091,.79))
    for z in (3.627,4.50):b.box(green,(0,-2.651,z),(7.88,3.65,.101))
    for z in (3.721,4.408):b.box(rust,(0,-4.357,z),(7.621,.028,.024))
    for i,k in enumerate('明德中学'):
        sign(k+'  /  陶质校名',k,red,(-1.658+i*1.105,-4.404,4.063),.598,depth=.032)
    # Recess with lit inner glazed partition
    b.box(stucco,(0,2.52,2.08),(5.5,.105,3.0))
    b.box(green,(0,2.46,1.26),(5.51,.09,1.09))
    for x in (-2.07,2.07):
        b.box(green,(x,-1.49,1.14),(1.46,.21,.869))
        panes(w,x,-1.496,1.57,1.408,1.9,3,3,glasses,iron,.45)
    panes(w,0,-1.498,2.94,2.776,.516,5,1,amber,iron,.28)
    for i,(side,angle) in enumerate([(-1,-1.06),(1,.25)]):
        w.pose((side*1.365,-1.516,.734),(0,0,angle))
        x=-side*.663
        w.box(green,(x,0,.407),(1.31,.104,.821))
        w.box(iron,(x,-.057,.406),(1.072,.035,.586))
        w.box(green,(x,-.085,.406),(.979,.028,.471))
        panes(w,x,0,.84,1.302,1.26,2,2,glasses,iron,.59)
        w.box(iron,(x,0,2.139),(1.308,.109,.096))
        w.box(grey,(x*1.815,-.11,1.051),(.047,.056,.40))
    w.pose()
    panes(w,.18,2.235,1.67,3.44,1.75,6,3,amber,iron,.18)
    b.box(iron,(0,-2.68,3.415),(1.822,.42,.13))
    b.box(lit,(0,-2.68,3.335),(1.55,.288,.042))
    b.done('门厅  /  雨棚、钟楼与水磨石台阶',.011)
    w.done('楼梯井  /  半开的木门')
    light('值班室 · 灯','POINT',(.37,.45,2.55),96,warm,.62)
    light('雨棚 · 残灯','AREA',(0,-2.765,3.26),192,warm,1.53,(0,-3.9,.99),ratio=.25)
    light('校名 · 檐下反射','AREA',(-.59,-5.68,3.21),32,(1.,.58,.215),2.3,(0,-4.21,4.09),ratio=.25)
    clockwork()
def hoop():
    section('03  /  篮架 · 操场')
    b=Batch()
    b.box(edge,(0,1.326,.151),(.927,2.327,.316))
    b.box(green,(0,1.326,.34),(.971,2.376,.156))
    b.box(iron,(0,1.412,1.62),(.183,.211,2.56))
    b.rod(iron,(0,2.467,.37),(0,1.39,2.44),.074)
    b.rod(iron,(0,.194,.324),(0,1.39,1.91),.064)
    b.box(iron,(0,.799,2.84),(.176,1.683,.155))
    b.rod(iron,(0,1.409,1.97),(0,.12,3.157),.066)
    for side in (-1,1):
        b.rod(rust,(0,1.376,2.61),(side*.683,.009,3.546),.032)
        b.box(rust,(side*.711,.018,3.433),(.067,.069,.963))
    b.box(stucco,(0,-.076,3.475),(1.88,.084,1.126))
    for x,w,z,h,mat in [(0,1.835,3.475,1.075,green),(0,.68,3.274,.495,red)]:
        for side in (-1,1):
            b.box(mat,(x+side*w*.5,-.123,z),(.044,.01,h))
            b.box(mat,(x,-.124,z+side*h*.5),(w,.012,.044))
    b.box(rust,(0,-.186,3.044),(.258,.206,.125))
    def rim(a,r,z):return (cos(a)*r,-.532+sin(a)*r,z)
    b.tube(red,[rim(TAU*i/40,.238,3.045) for i in range(40)],.0165,n=8,closed=True)
    for i in range(12):
        for d in (-1,1):
            a=TAU*i/12
            n=pick([3,4,6,6,6,7]) if i not in [10,9,8] else 2
            b.tube(grey,[rim(a+d*k*TAU/24,.235-.103*(k/7)**.65,3.034-.053*k-.0024*k*k+.00075*d) for k in range(n)],.0051,n=6)
    hoop=b.done('篮球架  /  残破的网与褪色篮板')
    hoop.location=(-6.27,-18.2,0)
    hoop.rotation_euler.z=rad(56)
def lamp():
    section('03  /  篮架 · 操场')
    b=Batch()
    x,y=8.31,-12.41
    for h1,h2,r1,r2 in [(0,.254,.203,.198),(.255,1.15,.135,.117),(1.15,5.64,.087,.049)]:
        b.rod(iron,(x,y,h1),(x,y,h2),r1,r2,16)
    b.line(iron,[(x,y,5.434),(x-.16,y,5.83),(x-.417,y,5.982),(x-1.142,y,6.046),(x-1.34,y,5.961),(x-1.354,y,5.77)],.054,n=10)
    b.rod(rust,(x,y,5.15),(x-.833,y,6.0),.026)
    x-=1.354
    for mat,h1,h2,r1,r2 in [(iron,5.533,5.783,.382,.111),(grey,5.493,5.542,.378,.392),(fluor,5.413,5.491,.151,.333)]:
        b.rod(mat,(x,y,h1),(x,y,h2),r1,r2,24)
    b.done('东操场  /  路灯')
    light('水银路灯 · 伞下','SPOT',(x,y,5.396),1560,(.49,.803,1.),.285,(x-.89,y-.6,0),94,blend=.74)
    light('水银路灯 · 雨幕','POINT',(x,y,5.296),90,cold,.3)
def court():
    section('03  /  篮架 · 操场')
    m=patina('场地 · 雨水',(.064,.075,.072),(.021,.025,.026),1.1,.135,.32,1,.12)
    cube('操场',m,(0,-15,-.126),(128,60,.252))
def setup():
    global font
    font=bpy.data.fonts.load('/System/Library/Fonts/STHeiti Medium.ttc')
    dolly();mood();court();classroom();foyer();hoop();lamp()
    log('blockout',len(s.objects))
    if 'block' not in args:
        detail()
    s.frame_set(1)
    bpy.context.view_layer.update()
    for a in bpy.context.screen.areas:
        if a.type=='VIEW_3D':
            v=a.spaces.active
            v.region_3d.view_perspective='CAMERA'
            v.overlay.show_overlays=False
            v.shading.color_type='MATERIAL'
            v.shading.light='STUDIO'
            v.shading.show_cavity=True
            v.region_3d.view_camera_zoom=10.
def device():
    p=bpy.context.preferences.addons['cycles'].preferences
    if any(d.type=='METAL' for d in p.get_devices_for_type('METAL')):
        p.compute_device_type='METAL'
        for d in p.devices:d.use=d.type=='METAL'
        s.cycles.device='GPU'
    log('render device',s.cycles.device)
def view():
    device()
    if 'gpu' in args:
        s.render.compositor_device='GPU'
        s.cycles.denoising_use_gpu=True
    if 'review' in args:
        import bx_review
        objs=[o for o in s.objects if o.type=='MESH' and o.users_collection[0].name[:2] in ('01','02')]
        log('contact',bx_review.review(objs,str(dev/'review'),views=('front','threequarter','low'),res=360))
    w=int(os.getenv('WIDTH','960'));ns=int(os.getenv('SAMPLES','5'))
    s.render.resolution_x=w;s.render.resolution_y=round(w*.45)
    s.cycles.samples=ns
    for f in map(int,os.getenv('FRAMES','1,110,216').split(',')):
        s.frame_set(f)
        s.render.filepath=str(dev/(os.getenv('TAG','board')+f'_{f:03}.png'))
        t=time.time();bpy.ops.render.render(write_still=True)
        log('render',f,'elapsed',round(time.time()-t,2))
def run():
    setup()
    if 'save' in args:
        bpy.data.orphans_purge(do_recursive=True)
        bpy.ops.wm.save_as_mainfile(filepath=str(home/'雨停以前.blend'),compress=True)
        log('saved',len(s.objects))
    if 'view' in args:view()
    print('RESULT',json.dumps(dict(objects=len(s.objects),duration=END/24,frames=END)))


def wetcourt():
    section('03  /  篮架 · 操场')
    def paint(name,bright,dark):
        m=simple(name,bright,.10,.20)
        nt=m.node_tree;bs=nt.nodes['Principled BSDF']
        bs.location=(780,240);nt.nodes['Material Output'].location=(1080,240)
        p=pos(nt,-1920,350)
        coords=mulv(nt,p,(1,1.57,1),-1650,530)
        wet=noise(nt,coords,.47,6,.705,-1410,555)
        put(nt,bs.inputs['Roughness'],ramp(nt,wet,[(.15,.055),(.487,.079),(.506,.24),(.536,.36),(.63,.48)],-890,555))
        put(nt,bs.inputs[0],ramp(nt,wet,[(.12,dark),(.46,dark),(.58,bright)],-912,290))
        val=node(nt,'ShaderNodeValue',-1400,-730)
        val.label='水圈 · 扩张'
        keyed(val.outputs[0],'default_value',[(1,0.),(END,(END-1)/24*2.64)])
        linear(nt)
        def ripples(freq,ox,oy,xx,yy):
            a=node(nt,'ShaderNodeTexVoronoi',xx,yy)
            a.voronoi_dimensions='2D'
            off=node(nt,'ShaderNodeVectorMath',xx-200,yy-210);off.operation='ADD'
            put(nt,off.inputs[0],p);off.inputs[1].default_value=(ox,oy,0)
            put(nt,a.inputs[0],off.outputs[0]);a.inputs['Scale'].default_value=freq
            phase=mathn(nt,'ADD',a.outputs['Color'],val.outputs[0],xx+195,yy)
            phase=mathn(nt,'FRACT',phase,0,xx+365,yy)
            radius=mathn(nt,'MULTIPLY',phase,.394,xx+545,yy)
            d=mathn(nt,'SUBTRACT',a.outputs['Distance'],radius,xx+718,yy)
            mix=mathn(nt,'SUBTRACT',1.,phase,xx+547,yy-166)
            h=mathn(nt,'ABSOLUTE',d,0,xx+883,yy)
            c=ramp(nt,h,[(.0,1.),(.015,.65),(.027,0.),(.056,.52),(.069,.35),(.09,.30)],xx+1055,yy)
            c=mathn(nt,'SUBTRACT',c,.30,xx+1330,yy)
            return mathn(nt,'MULTIPLY',c,mix,xx+1500,yy)
        ripple=ripples(2.96,28.12,2.528,-1540,-245)
        ripple2=ripples(4.04,18.375,7.65,-1540,-900)
        b=noise(nt,p,9.2,3,.66,-432,60)
        h=mathn(nt,'ADD',ripple,ripple2,145,-340)
        h=mathn(nt,'MULTIPLY',h,.27,327,-362)
        h=mathn(nt,'ADD',b,h,321,-110)
        bump=node(nt,'ShaderNodeBump',545,-55)
        bump.inputs[0].default_value=.48;bump.inputs['Distance'].default_value=.0075
        put(nt,bump.inputs['Height'],h);put(nt,bs.inputs['Normal'],bump.outputs[0])
        return m
    wet=paint('沥青球场 · 积水与扩散涟漪',(.089,.096,.089),(.019,.026,.026))
    ground=bpy.data.objects['操场'];ground.data.materials[0]=wet
    line=paint('球场 · 油漆余痕',(.338,.276,.18),(.064,.069,.063))
    d=Batch().pose((-6.27,-18.2,0),(0,0,rad(56)))
    for x in (-2.47,2.47):
        for i in range(27):
            if R.random()<.24:continue
            d.box(line,(x,1.-i*.232,.0009),(.068,U(.04,.231),.001))
    for j in range(128):
        a=TAU*j/128
        if R.random()<.23:continue
        d.box(line,(-1.84*sin(a),-5.39+1.84*cos(a),.00065),(U(.043,.088),.064,.001),(0,0,a))
    for i in range(145):
        a=pi*i/145
        if R.random()<.28:continue
        d.box(line,(6.51*cos(a),-.56-6.51*sin(a),.0008),(.053,U(.04,.14),.001),(0,0,-a))
    d.done('罚球区  /  褪色的半圆')
    d=Batch()
    for i in range(24):
        x=pick([-1,1])*U(3.7,21);y=U(-15,-5)
        for j in range(R.randint(4,18)):
            xn=x+U(-.52,.61);yn=y+U(.15,.48)
            d.poly(hole,[(x,y,.002),(xn,yn,.002),(xn+.016,yn,.002),(x+.026,y,.002)])
            x,y=xn,yn
    d.done('柏油裂缝')
def props():
    section('04  /  无人使用的教具')
    t=Batch();ch=Batch()
    def desk(x,y,a,flip=0,z=0):
        t.pose((x,y,z),(flip,0,a))
        t.box(wood,(0,0,.778),(.968,.505,.061))
        t.box(wood,(0,.198,.653),(.86,.038,.194))
        t.box(wood,(0,0,.552),(.865,.458,.042))
        for j in [-1,1]:
            t.box(wood,(j*.425,0,.659),(.035,.443,.231))
            t.box(iron,(j*.386,0,.299),(.054,.065,.597))
            t.box(iron,(j*.386,0,.032),(.06,.485,.058))
        t.box(rust,(0,.035,.199),(.782,.035,.034))
    def chair(x,y,a,flip=0,z=0):
        ch.pose((x,y,z),(flip,0,a))
        for j in (-1,1):
            ch.box(iron,(j*.19,-.177,.235),(.023,.03,.47))
            ch.box(iron,(j*.19,.197,.442),(.025,.026,.884))
            ch.box(iron,(j*.19,.012,.246),(.021,.38,.025))
            ch.box(wood,(0,.193,.762+j*.058),(.471,.045,.097))
        ch.box(wood,(0,0,.466),(.476,.4,.041))
    desk(-5.14,-3.1,.17);desk(-6.326,-3.06,-.37,pi/2,.25)
    chair(-4.183,-3.109,-.582);chair(-5.05,-4.565,.73,-pi/2,.23)
    desk(6.017,-4.4,.55,-pi/2,.256)
    chair(6.88,-3.75,.15);chair(5.309,-4.58,.82,.32,.063)
    desk(.716,.513,-.14,F*0,F);chair(-.443,.529,-.23,0,F)
    for side in (-1,1):
        for i in range(9):
            z=F+H*R.randrange(3)
            x=side*U(3.45,19.5)
            if i%2:desk(x,1.04,U(-.4,.4),0,z)
            else:chair(x,.94,U(-1,1),0,z)
    t.done('双人课桌 · 翻倒与堆叠',.008);ch.done('旧木椅',.006)
    # A missing slat, a locked notice case and discarded flyers
    b=Batch().pose((-8.58,-4.38,0),(0,0,rad(9.5)))
    for i in (-1,1):
        b.box(edge,(1.54*i,0,.16),(.34,.41,.32))
        b.box(iron,(1.54*i,0,1.292),(.095,.101,2.596))
    b.box(iron,(0,0,1.514),(3.414,.122,1.324))
    b.box(green,(0,-.063,1.514),(3.281,.017,1.204))
    b.box(iron,(0,0,2.485),(3.735,.714,.104),(.12,0,0))
    b.box(edge,(0,-.315,2.461),(3.78,.109,.13))
    for i in range(11):
        x=U(-1.38,1.38);z=U(1.101,1.906)
        b.box(pick([paper,red,paper,grey]),(x,-.0719-i*.00052,z),(U(.15,.39),.0032+i*.00027,U(.19,.42)),(0,U(-.27,.31),0))
    for x in (-1.62,0,1.62):b.box(grey,(x,-.089,1.514),(.035,.047,1.164))
    b.done('宣传栏  /  褪色的布告',.006)
    sign('橱窗','宣   传   栏',milk,(-8.55,-4.462,2.294),.185,rot=rad(9.5))
    b=Batch()
    for i in range(44):
        x=pick([-1,1])*U(2.88,12);y=U(-11,-2)
        if i<8:x=U(-2.408,2.81);y=U(-6.95,-5.51)
        b.pose((x,y,.006),(0,0,U(-3,3)))
        b.poly(pick([paper,wood,grey]),[(-.11,-.095,0),(.123,-.078,0),(.081,.11,U(.01,.056)),(-.057,.16,.035),(-.11,.012,.01)])
    b.done('散落的试纸')


def garden():
    section('05  /  野生庭院 · 香樟与杂草')
    bark=patina('香樟湿树皮',(.066,.044,.029),(.011,.009,.007),.74,.63,0,12,.7)
    leaves=[simple('湿叶 %d'%i,r,.31+.045*i) for i,r in enumerate([(.032,.056,.024),(.024,.064,.045),(.087,.123,.034),(.032,.092,.059),(.132,.143,.037)])]
    vine=[simple('藤蔓 %d'%i,r,.34+.038*i) for i,r in enumerate([(.074,.125,.043),(.114,.099,.021),(.036,.076,.032),(.067,.113,.05)])]
    grass=[simple('芒草 %d'%i,r,.5) for i,r in enumerate([(.127,.151,.073),(.077,.135,.048),(.127,.092,.028),(.039,.082,.048),(.191,.154,.054)])]
    fallen=[simple('枯叶 %d'%i,r,.35) for i,r in enumerate([(.167,.071,.026),(.27,.122,.023),(.094,.058,.014),(.191,.159,.074)])]
    def leaf(b,p,m,a,l,w,sag=0):
        d=V((cos(a),sin(a),0))
        side=V((-d.y,d.x,U(-.85,.85)))*w
        h=p+d*l*.42+Z*(U(.05,.24)+sag*.37)*l
        b.add([p,h+side,h+Z*(w*.34),h-side,p+d*l+Z*l*sag],[(0,2,1),(0,3,2),(2,4,1),(2,3,4)],m)
    def tree(x,y,height,spread,near=False,bare=False):
        b=Batch();ls=Batch()
        def fork(p,d,l,r,depth):
            q=p+d*l*.43
            d2=(d+V((U(-.43,.43),U(-.38,.38),U(-.2,.21)))).normalized()
            v=q+d2*l*.62
            b.line(bark,[p,q,v],r,r*.57,n=10 if r>.09 else 5)
            if depth:
                angle=U(-pi,pi)
                for j in range(3 if depth>=3 or R.random()<.5 else 2):
                    a=angle+j*2.26
                    nd=(d2*.78+V((cos(a)*U(.6,1.1),sin(a),U(-.48,.77)))).normalized()
                    if depth>2:nd.z=max(nd.z,.08)
                    fork(v if j!=2 else q.lerp(v,U(.14,.9)),nd,l*U(.54,.88),r*U(.37,.65),depth-1)
            elif not bare:
                for k in range(R.randint(3,6)):
                    center=v+d2*U(-.51,.68)+V((U(-.51,.51),U(-.48,.48),U(-.38,.34)))
                    b.rod(bark,v,center,.011,.003,n=4)
                    for j in range(R.randint(8,21)):
                        p=center+V((U(-.23,.23),U(-.27,.27),U(-.19,.22)))
                        a=U(0,TAU)
                        l=U(.106,.31) if near else U(.13,.39)
                        leaf(ls,p,pick(leaves),a,l,l*U(.18,.41),U(-.91,.25))
        base=V((x,y,-.16))
        p=base
        v=V((U(-.46,.46),U(-.61,.61),height*.285))
        b.rod(bark,p,p+v,height*.046,height*.032,13)
        p+=v
        head=p+V((U(-.72,.72),U(-.61,.61),height*.234))
        b.rod(bark,p,head,height*.032,height*.024,10)
        for i in range(9):
            d=V((cos(i*2.49),sin(i*2.49),U(.18,1.44))).normalized()
            fork(p.lerp(head,min(i*.19,1)),d,spread*U(.31,.62),height*U(.008,.018),3)
        b.done('庭院  /  樟树主枝');ls.done('樟树叶  /  雨夜')
    for x,y,h,r in [(-14.41,-8.32,13.,6.64),(14.92,-6.94,12.97,6.31),(12.61,-9.55,7.92,3.71),(-19.3,-2,9.27,4.84),(-24,0,14.67,7.74),(23.46,-3,12.82,5.44),(-8.65,-21.9,8.26,4.08),(7.52,-21.3,9.86,4.42)]:
        tree(x,y,h,r,y<-20)
    for x,y,h,r in [(-10.28,-6.55,9,5.8),(9.17,-3.65,7.4,5.3)]:
        tree(x,y,h,r,False,True)
    log('trees')
    for side in (-1,1):
        b=Batch();g=Batch()
        # Scrub rises out of collapsed planting strips
        b.box(edge,(side*13.63,-1.79,.112),(19.53,2.51,.228))
        b.box(treads,(side*13.67,-3.05,.151),(19.63,.187,.32))
        for n in range(132):
            x=side*U(3.94,22);y=U(-2.89,-.55)
            size=U(.21,1.48)*(1 if abs(x)>7.6 else .65)
            for k in range(7):
                a=U(0,TAU)
                p=V((x,y,.22))
                q=p+size*V((cos(a)*.51,sin(a)*.51,U(.31,1)))
                b.rod(bark,p,q,.012,.005,n=4)
                for j in range(14):
                    leaf(g,q.lerp(p,U(0,.68)),pick(leaves),U(0,TAU),U(.131,.32),U(.045,.093),U(-.52,.67))
        b.done('花池与灌木枝');g.done('野蔷薇 · 湿叶')
        b=Batch();g=Batch()
        for j in range(1280):
            x=side*U(3.6,18);y=U(-4.33,-3.051)
            if j<700:
                x=side*U(6.5,16)
                y=U(-18,-4.36)
            if j<84:x=side*U(3.39,4.06);y=U(-5.77,-3.15)
            if j<43:x=side*U(.67,5.6);y=U(-5.58,-5.453)
            if j<15:x=side*U(2.06,3.33);y=-5.11+R.randrange(5)*.336
            z=.00 if y<-5.4 or abs(x)>3.335 else .12*(1+round((y+5.11)/.336))
            if side==1 and j in range(610,689):
                x=U(6.73,8.14);y=U(-13.21,-11.33)
            if side==-1 and j in range(610,689):
                x=U(-8.661,-5.411);y=U(-19.84,-16.89)
            size=U(.063,.68) * (.58 if j<84 else 1.)
            root=V((x,y,z-.02))
            for blade in range(11):
                a=U(0,TAU); vec=V((sin(a),cos(a),0))
                width=U(.006,.026)*min(1.,size*4)
                edgevec=V((-vec.y,vec.x,0))*width
                p=root+vec*U(.04,.108)
                height=U(.32,1.)*size
                mid=p+Z*height*.65+vec*height*U(.11,.43)
                tip=mid+vec*height*U(.15,.59)+Z*height*U(-.25,.59)
                b.add([p-edgevec,p+edgevec,mid+edgevec*.76,mid-edgevec*.76,tip],[(0,1,2,3),(3,2,4)],pick(grass))
                if blade==0 and R.random()<.3:
                    tip=mid+Z*size*U(.45,.73)
                    g.rod(grass[2],p,tip,.005,.0025,n=3)
                    g.rod(grass[4],tip,tip+vec*.045+Z*.127,.009,.004,n=4)
        b.done('细叶芒与杂草');g.done('荒草 · 抽穗')
    # Long tendrils over the parapets
    section('06  /  藤蔓 · 线路 · 雨水管')
    for side in (-1,1):
        b=Batch();g=Batch()
        def creeper(x,y,z,l,w):
            for k in range(int(11*w)+4):
                dx=U(-w,w)
                lng=l*U(.24,1.18)*(1.-.85*(abs(dx)/w)**2)
                p=V((x+dx,y-U(.015,.14),z+U(-.071,.09)))
                v=U(-.061,.061)
                r=U(.7,1.3)
                for j in range(int(lng/.083)+1):
                    q=p+V((U(-.05,.05)+v*.25,U(-.014,.014),-.086))
                    b.rod(dull,p,q,.008,n=4)
                    if R.random()<.845:
                        h=U(.051,.205)*r
                        leaf(g,q,pick(vine),U(-3.16,.02),h,h*.415,U(-1.33,.51))
                    p=q
        for i in range(22):
            z=F+pick([1,2,3])*H
            creeper(side*U(3.24,20.6),-.67,z+.076,U(.51,2.94),U(.27,1.97))
        creeper(side*U(2.5,3.17),-4.56,4.59,1.64,U(.58,.89))
        for i in range(7):
            x=side*U(3.48,21.)
            creeper(x,-.23,T+.817,U(.83,2.13),U(.39,1.48))
        b.done('女贞  /  木质藤条');g.done('爬山虎  /  倒垂的嫩叶')
    section('03  /  篮架 · 操场')
    b=Batch()
    for i in range(1654):
        x=pick([-1,1])*U(.11,16);y=U(-21.,-3.25)
        if i<551:y=U(-6.241,-3.25)
        if i<261:x=pick([-1,1])*U(3.51,6.1)
        if abs(x)<3.615 and y>-5.47:continue
        if abs(x)<2.56 and R.random()<.77:continue
        a=U(-pi,pi);l=U(.065,.184)
        leaf(b,V((x,y,.007)),pick(fallen),a,l,l*U(.22,.39),U(.03,.3))
    b.done('积水上的枯叶')


def wear():
    section('06  /  藤蔓 · 线路 · 雨水管')
    b=Batch()
    def wire(m,p,q,d,r,wind=.0):
        b.line(m,[V(p).lerp(V(q),i/20)+V((wind,d*.09,-d))*sin(pi*i/20) for i in range(21)],r,n=5)
    for side in [-1,1]:
        # broken and clogged PVC drain pipes
        for j in (0,2,4):
            x=side*(3.29+B*j)
            z0=.45 if j!=2 else 2.9
            b.rod(grey,(x,-.729,z0),(x,-.729,T+.23),.078,n=12)
            b.rod(iron,(x,-.729,T+.23),(x,-.118,T+.428),.087,n=10)
            if j!=2:
                b.rod(iron,(x,-.729,z0),(x,-1.,z0-.33),.083,n=10)
            for k in range(7):
                z=1.176+k*1.63+U(-.083,.081)
                if z<z0:continue
                b.rod(rust,(x,-.729,z-.045),(x,-.729,z+.046),.096,n=10)
                b.rod(iron,(x,-.729,z),(x-side*.21,0,z),.023)
        for j in range(3):
            h=F+H*j+2.864
            for k in range(5):
                x=side*(3+B*k);x2=x+side*B
                if R.random()<.57:wire(black,(x,-.272,h),(x2,-.272,h+.035),U(.022,.586),U(.009,.022))
                if R.random()<.13:wire(rust,(x,-.272,h),(x2,-.272,h+.035),U(.94,2.368),.014)
        for j in range(2):
            x=side*(9.6+8*j)
            b.rod(iron,(x,.26,T+.19),(x,.26,T+U(2.05,2.646)),.031)
        for z in (0,.14,.46):
            wire(black,(side*9.6,.23,T+1.91-z),(side*17.6,.23,T+1.88-z),.347+z,.022)
            wire(black,(side*17.6,.23,T+1.88-z),(side*18,-14.68,9.11-z),1.66+z,.019)
    for h in (0,.18):
        wire(black,(3.059,-1.96,10.316-h),(19.24,-12.51,9.26),1.45+h*1.75,.022)
    # a rooftop lightning rod and PA horn
    b.rod(rust,(-2.44,-.006,14.),(-2.44,-.006,15.29),.041,.018)
    b.rod(iron,(-2.44,0,14.74),(-2.61,-.205,14.74),.11,.124,12)
    b.rod(grey,(-2.61,-.205,14.74),(-2.927,-.512,14.68),.08,.254,24,False)
    b.rod(hole,(-2.88,-.47,14.686),(-2.903,-.49,14.683),.226,.227,24)
    b.done('金属管箍 · 老化的缆线与广播喇叭')
    # Secured boards on selected windows only
    b=Batch()
    for x,z in [(-5.016,1.88),(4.65,1.89),(9.08,8.80),(9.08,5.89),(-8.99,8.93),(-13.68,1.84),(-17.1,5.42)]:
        for j in range(R.randint(2,4)):
            a=U(-.76,.74)
            b.pose((x+U(-.17,.13),2.01-j*.07,z+U(.33,1.056)),(0,a,.01))
            b.box(wood,(0,0,0),(U(2.08,2.849),.057,U(.111,.207)))
            for side in [-1,1]:b.rod(iron,(side*.89,-.025,0),(side*.89,-.044,0),.03)
    b.done('钉死的教室窗户',.003)
    b=Batch()
    for j in range(36):
        x=U(-17,17);y=U(-4.,-3.24)
        if abs(x)<3.71:continue
        b.pose((x,y,.015),(0,0,U(-pi,pi)))
        for i in range(9):
            d=U(.04,.25)
            b.box(pick([edge,brick,stucco]),(U(-.72,.71),U(-.66,.73),d*.106),(d,d*U(.4,.72),d*U(.27,.51)),(U(-.2,.2),U(-.31,.34),U(-pi,pi)))
    b.done('散落的墙皮和红砖',.003)
    # Rough stone splinters, broken tiles and cracks over the walls
    b=Batch()
    for j in range(94):
        if j<32:
            x=pick([-1,1])*U(2.2,2.953)
            y=-1.949;z=U(5.12,12.98)
        else:
            x=pick([-1,1])*U(3.057,19)
            y=-.584;z=pick([4.07,7.61,11.25])
        p=V((x,y,z))
        for k in range(R.randint(3,8)):
            q=p+V((U(-.074,.061),0,U(-.13,-.029)))
            b.rod(dull,p,q,U(.006,.015),.005,4)
            if R.random()<.35:b.rod(dull,p,p+V((U(-.14,.11),0,-.10)),.005,.002,4)
            p=q
    b.done('老墙 · 裂痕')
    section('02  /  钟楼 · 门厅')
    # School notice plaques, lifting curtains behind warm interior doors
    b=Batch()
    b.box(iron,(-2.646,-3.442,2.46),(.313,.052,.561))
    b.box(paper,(-2.646,-3.473,2.46),(.269,.012,.521))
    b.box(red,(-2.646,-3.482,2.595),(.246,.008,.065))
    for i in range(5):b.box(hole,(-2.646,-3.482,2.46-.044*i),(.206,.005,.009))
    b.box(milk,(2.648,-3.45,2.62),(.298,.065,.234))
    b.box(green,(2.648,-3.489,2.62),(.26,.014,.187))
    sign('九号楼','09',milk,(2.648,-3.505,2.627),.128)
    # hinges and diagonal iron rails in the stairwell
    for j in range(2):
        h=4.2+j*2.934
        for z in (.0,.98):b.rod(iron,(-1.634,-1.1,h+z),(1.673,-1.1,h+z+1.72),.043)
        for k in range(14):b.rod(iron,(-1.634+k*.248,-1.1,h+.129*k),(-1.634+k*.248,-1.1,h+.98+.129*k),.014)
    b.done('旧楼牌与楼梯铁栏杆')
    # A missing segment of glazing gives a view of the far wall
    light('阶梯间 · 天井','POINT',(-.47,-.31,7.12),62,(.21,.57,.79),.88)
    light('西侧 · 雨夜的散射光','AREA',(-5.02,-6.49,4.94),244,(.34,.649,.95),4.37,(-3.9,-2.6,1.51))
    light('东侧 · 反射光','AREA',(7.48,-6.13,4.86),191,(.389,.619,.952),3.66,(3.83,-3.15,1.43))
    light('篮板 · 反射光','AREA',(-3.48,-20.13,6.99),162,(.37,.60,.79),3.113,(-6.26,-18.,3))


def atmosphere():
    import bx_light
    section('08  /  天光 · 云层')
    def glow(name,p,width,height,c,intensity,shape='glow'):
        m=emit(name,c,intensity)
        nt=m.node_tree
        e=next(n for n in nt.nodes if n.type=='EMISSION')
        e.location=(720,230)
        out=nt.nodes['Material Output'];out.location=(1280,252)
        add=node(nt,'ShaderNodeAddShader',1030,238)
        trans=node(nt,'ShaderNodeBsdfTransparent',752,16)
        put(nt,add.inputs[0],trans.outputs[0]);put(nt,add.inputs[1],e.outputs[0]);put(nt,out.inputs[0],add.outputs[0])
        co=node(nt,'ShaderNodeTexCoord',-1420,330).outputs['Generated']
        mid=node(nt,'ShaderNodeVectorMath',-1200,330)
        mid.operation='SUBTRACT'
        put(nt,mid.inputs[0],co);mid.inputs[1].default_value=(.5,0,.5)
        rad=node(nt,'ShaderNodeVectorMath',-912,330)
        rad.operation='LENGTH'
        put(nt,rad.inputs[0],mulv(nt,mid.outputs[0],(2,0,2),-1100,-30))
        grad=rad.outputs[1]
        strength=ramp(nt,grad,[(0,1.),(.097,.49),(.33,.172),(.68,.036),(.995,0.)],-630,346)
        if shape!='glow':
            geom=pos(nt,-1375,-423)
            ang=node(nt,'ShaderNodeVectorMath',-1151,-441);ang.operation='ADD';put(nt,ang.inputs[0],geom)
            keyed(ang.inputs[1],'default_value',[(1,(.52,0,0)),(END,(-2.28,0,.16))]);linear(nt)
            n=noise(nt,ang.outputs[0],.56,5,.65,-918,-395)
            n=ramp(nt,n,[(.17,.15),(.56,.62),(.813,1.)],-664,-414)
            if shape=='cone':
                sep=node(nt,'ShaderNodeSeparateXYZ',-1007,640);put(nt,sep.inputs[0],co)
                top=mathn(nt,'SUBTRACT',1.,sep.outputs[2],-808,692)
                cx=mathn(nt,'SUBTRACT',sep.outputs[0],.5,-730,491)
                w=mathn(nt,'ADD',top,.139,-630,714)
                x=mathn(nt,'DIVIDE',cx,w,-495,591)
                v=mathn(nt,'ABSOLUTE',x,0,-331,601)
                soft=ramp(nt,v,[(0,1.),(.137,.85),(.279,.45),(.494,0.)],-140,625)
                factor=ramp(nt,top,[(.0,0.),(.04,1.),(.15,.52),(.35,.205),(.79,.026),(.99,0.)],-264,306)
                strength=mathn(nt,'MULTIPLY',factor,soft,30,311)
            if shape=='mist':
                strength=ramp(nt,grad,[(.0,1.),(.39,.77),(.67,.4),(.99,0.)],-493,96)
            strength=mathn(nt,'MULTIPLY',strength,n,218,95)
        strength=mathn(nt,'MULTIPLY',strength,intensity,471,230)
        put(nt,e.inputs[1],strength)
        b=Batch();b.poly(m,[(-width*.5,0,-height*.5),(width*.5,0,-height*.5),(width*.5,0,height*.5),(-width*.5,0,height*.5)])
        o=b.done(name);o.location=p
        o.visible_glossy=o.visible_shadow=o.visible_diffuse=o.visible_transmission=o.visible_volume_scatter=False
        return o
    glow('伞灯 / 前向散射',(6.951,-12.641,5.378),4.2,4.2,(.46,.81,1.),.42)
    glow('伞灯 / 雨柱',(6.946,-12.69,2.122),10.42,6.628,(.51,.88,1.),.355,'cone')
    glow('门口暖雾',(-.2,-4.682,2.28),9.4,6.7,(1.,.453,.137),.126)
    glow('门厅 / 灯下雨帘',(0,-4.364,1.48),9.8,4.1,(1.,.511,.114),.19,'cone')
    glow('廊灯 / 雨柱',(-13.11,-.74,5.65),9.35,3.55,(.4,.88,1.),.257,'cone')
    glow('廊灯 / 光晕',(-13.11,-.8,6.94),8,6,(.4,.88,1.),.139)
    glow('廊灯 / 光晕 东',(13.04,-.81,3.251),9,5.8,(.4,.88,1.),.121)
    glow('贴地水气 · 西',(-8.11,-5.815,.56),19.47,4.81,(.29,.65,1.),.063,'mist')
    glow('贴地水气 · 东',(7.05,-6.29,.47),18.31,4.5,(.3,.643,1.),.054,'mist')
    glow('远处的雾气 · 西',(-11.04,-8.09,4.741),16.01,14.34,(.26,.68,1.),.07,'mist')
    glow('远处的雾气 · 东',(11.12,-4.13,6.1),18.45,15.92,(.26,.562,1.),.051,'mist')
    s.view_layers[0].use_pass_mist=True
    ms=s.world.mist_settings
    ms.start=4;ms.depth=41;ms.falloff='LINEAR'
    nt,rl,out=bx_light.comp_tree(s,reset=True)
    rl.location=(-980,228)
    add=node(nt,'ShaderNodeMix',-637,228)
    add.data_type='RGBA';add.blend_type='ADD'
    put(nt,add.inputs[0],rl.outputs['Mist'])
    put(nt,add.inputs[6],rl.outputs['Image'])
    add.inputs[7].default_value=(.0085,.022,.036,1.)
    add.label='雨幕 · 空气透视'
    fx=bx_light.comp_finish(s,source=add.outputs[2],bloom=.49,threshold=.474,bloom_size=.72,vignette=.39,feather=.59,contrast=.022,color_boost=.041,quality='Medium')
    out.location=(623,120)
    s.render.compositor_device='CPU'
    s.view_settings.exposure=.16
    log('finish',bx_light.color_audit(s))


def storm():
    section('07  /  阵雨 · 飞溅')
    # A raindrop at terminal velocity integrates along its path for a 155 degree shutter.
    # Sparse, tapered strips cover a continuous frustum. No looping or respawn in camera.
    m=emit('风雨 · 逆光边缘',(.665,.832,1.),1.)
    nt=m.node_tree
    e=next(n for n in nt.nodes if n.type=='EMISSION');e.location=(1100,120)
    nt.nodes['Material Output'].location=(1350,120)
    p=pos(nt,-1790,0)
    dist=node(nt,'ShaderNodeCameraData',-1310,625).outputs['View Distance']
    scatter=ramp(nt,dist,[(0,0),(1.58,.009),(3.19,.069),(10.5,.421),(18,.62),(27,.533),(43,.062)],-710,730)
    # Spill from the lamps gives sheets of rain different visibility in world space
    def field(at,size,x,y):
        d=node(nt,'ShaderNodeVectorMath',x,y);d.operation='DISTANCE'
        put(nt,d.inputs[0],p);d.inputs[1].default_value=at
        return mathn(nt,'DIVIDE',d.outputs['Value'],size,x+212,y)
    a=field((6.95,-12.86,4.661),5.2,-1520,412)
    b=field((0,-4.789,2.46),4.77,-1520,156)
    c=field((-9.77,-7.7,5.15),6.61,-1520,-130)
    a=mathn(nt,'MINIMUM',a,c,-865,273)
    brill=ramp(nt,a,[(.01,1.32),(.28,.84),(.51,.426),(.95,.19)],-620,282)
    amber=ramp(nt,b,[(0,(.81,.39,.148)),(.48,(.386,.17,.056)),(.99,0.)],-626,36)
    v=node(nt,'ShaderNodeVectorMath',-243,257);v.operation='ADD'
    put(nt,v.inputs[0],mulv(nt,brill,(.49,.804,1.),-472,517))
    put(nt,v.inputs[1],amber)
    put(nt,e.inputs['Color'],v.outputs[0])
    # transparent line with fading edges lets the deep background stay visible
    put(nt,e.inputs['Strength'],scatter)
    add=node(nt,'ShaderNodeAddShader',1274,196);e.location=(949,263)
    tr=node(nt,'ShaderNodeBsdfTransparent',947,0)
    put(nt,add.inputs[0],e.outputs[0]);put(nt,add.inputs[1],tr.outputs[0]);nt.nodes['Material Output'].location=(1530,160)
    put(nt,nt.nodes['Material Output'].inputs[0],add.outputs[0])
    def noShadow(o):
        o.visible_diffuse=o.visible_glossy=o.visible_shadow=o.visible_volume_scatter=o.visible_transmission=False
    for i,(speed,wind,count,radius) in enumerate([(8.7,1.46,30900,.0068),(7.2,1.25,47900,.00485),(6.85,.84,23400,.00391)]):
        d=Batch()
        for j in range(count):
            y=U(-29.7,-.89)
            w=min(23,1.8+(31+y)*.89)
            z=U(.0,speed*(END/24)+16.2)
            x=U(-w-2.1,w+.98)-(z-6.8)*wind/speed-1.
            q=V((x,y,z));half=U(.0055,.0134)
            v=V((wind*U(.69,1.32),0,-speed))*half
            r=V((U(.27,1.24)*radius,.0,0))
            d.poly(m,[q-v,q-r,q+v,q+r])
        o=d.done('0%d  /  斜雨  %.1f m·s⁻¹'%(i+1,speed));noShadow(o)
        keyed(o,'location',[(1,(0,0,0)),(END,(wind*(END-1)/24,0,-speed*(END-1)/24))]);linear(o)
        o.display_type='BOUNDS'
    # Water crowns and spray. Each batch independently resets after dropping below the court.
    cold1=emit('水花 · 路灯',(.54,.746,1.),.392)
    cold2=emit('水花 · 雨影',(.40,.61,.79),.168)
    warm1=emit('水花 · 橙黄',(1.,.61,.275),.419)
    for i in range(21):
        b=Batch()
        for j in range(108):
            y=U(-26,-5.49)
            x=U(-12.5,12.5)
            if j<33:x=U(-4.,3.8);y=U(-20.04,-5.54)
            shade=warm1 if abs(x+.72)<U(.25,1.31) else pick([cold1,cold2,cold2])
            r=U(.021,.067)
            for k in range(R.randint(4,8)):
                a=U(-pi,pi)
                d=V((cos(a),sin(a),0))
                p=V((x,y,.002))+d*r*U(.25,.74)
                v=d*r*U(.18,.74)+Z*U(.007,.047)
                b.poly(shade,[p-X*.0054,p+X*.0073,p+v])
                q=p+v*U(1.11,1.56)
                b.poly(shade,[q-X*.004,q+X*.006,q+Z*.0125])
        o=b.done('涟漪飞溅 %02d'%i);noShadow(o)
        seq=23+i%3*4
        keyed(o,'location',[(i+f,(0,0,z)) for f,z in ((0,-.09),(1,-.024),(2,.002),(3,-.003),(5,-.037),(6,-.086),(seq,-.09))])
        linear(o,True)
        o.display_type='WIRE'
    # Muted lightning in cloud, then the weak fluorescent in the west gallery cuts out.
    pairs=[(1,1.),(64,1.),(73,1.02),(80,1.37),(83,2.25),(85,2.04),(87,1.72),(91,2.19),(94,1.79),(104,1.16),(113,1.048),(135,1.),(END,1.)]
    for lamp in bpy.data.lights:
        if lamp.name.startswith(('高窗','楼后','操场尽头')):
            keyed(lamp,'energy',[(f,lamp.energy*k) for f,k in pairs])
    bg=s.world.node_tree.nodes['Background']
    keyed(bg.inputs[1],'default_value',[(f,.285*(k**1.52)) for f,k in pairs])
    linear(s.world.node_tree)
    lamp=next(o.data for o in s.objects if o.type=='LIGHT' and '教室' in o.name and o.location.x<0)
    blink=[(1,1.),(113,1.),(115,.25),(117,.93),(121,.74),(124,.09),(126,.52),(128,.04),(133,.03),(134,.371),(137,.025),(143,.0),(END,.0)]
    keyed(lamp,'energy',[(f,135*k) for f,k in blink])
    tungsten=bpy.data.lights['雨棚 · 残灯']
    keyed(tungsten,'energy',[(1,192),(153,192),(159,187),(161,146),(164,182),(170,176),(174,193),(END,192)])
    log('weather',len(coll.objects))


def movement():
    section('07  /  阵雨 · 飞溅')
    # Cold drips under the broken gutters, with timing offset from the main rain.
    clear=emit('高檐 · 滴水',(.405,.741,1.),.184)
    rainlit=emit('雨棚 · 水珠',(1.,.658,.318),.427)
    for k in range(6):
        b=Batch()
        for x,y,z in [(-3.38,-4.53,3.654),(-3.211,-4.53,3.66),(2.252,-4.53,3.635),(2.359,-4.53,3.622),(3.59,-4.53,3.63),(-6.17,-.67,7.365),(5.339,-.74,7.353),(-6.19,-.67,7.365),(11.117,-.651,7.28)]:
            for i in range(R.randint(2,10)):
                p=V((x+U(-.071,.061),y+U(-.049,.051),z-U(.0,1.24)))
                q=p+V((.012,-.004,-U(.041,.237)))
                b.poly(rainlit if y<-2 else clear,[p,q-X*.0061,q+X*.0056])
        o=b.done('雨棚滴水  / %02d'%k)
        o.visible_diffuse=o.visible_shadow=o.visible_glossy=False
        keyed(o,'location',[(k*3+i,(i*.006,0,.5-.074*i-.0083*i*i)) for i in (0,4,8,12,16,20,24)])
        linear(o,True)
    for obj in list(s.objects):
        if obj.type!='MESH' or not obj.name.startswith(('樟树叶','爬山虎','细叶芒')):continue
        n=len(obj.data.vertices)
        pos=np.empty((n,3),np.float32);obj.data.vertices.foreach_get('co',pos.ravel())
        obj.shape_key_add(name='静止')
        x,y,z=pos.T
        if obj.name.startswith('樟树叶'):amp=np.clip(z*.013,0,.11)
        elif obj.name.startswith('细叶芒'):amp=np.minimum(z*z*.124,.046)
        else:amp=.021
        for j in (0,1):
            phase=(x*.51+y*.35+z*.64)+1.57*j
            sk=obj.shape_key_add(name=('阵风','细颤')[j])
            sk.slider_min=-1.
            v=pos.copy()
            v[:,0]+=amp*(.764*np.cos(phase)+.16*np.sin(phase*5.28))
            v[:,1]+=amp*.17*np.cos(phase*4.29)
            v[:,2]+=amp*.26*np.sin(phase*3.49)
            sk.data.foreach_set('co',v.ravel())
            keyed(sk,'value',[(i,float(.58*sin(i*.114+1.57*j)+.213*sin(.342*i+j)+.181*cos(i*.061))) for i in range(1,END+4,3)])
    # The failing corridor tube and its halo dim together.
    west=fluor.copy();west.name='西廊 · 熄灭的灯管'
    rail=next(o for o in s.objects if o.name.startswith('02F  /  阳台'))
    for slot in rail.material_slots:
        if slot.material==fluor:slot.material=west
    for m,base in [(west,6.),(bpy.data.materials['廊灯 / 光晕'],.139),(bpy.data.materials['廊灯 / 雨柱'],.257)]:
        if m==west:ip=next(n for n in m.node_tree.nodes if n.type=='EMISSION').inputs[1]
        else:ip=next(n for n in m.node_tree.nodes if n.type=='MATH' and abs(n.location.x-471)<1).inputs[1]
        keyed(ip,'default_value',[(f,base*k) for f,k in [(1,1.),(113,1.),(115,.25),(117,.93),(121,.74),(124,.09),(126,.52),(128,.04),(133,.03),(134,.371),(137,.025),(143,0.),(END,0.)]])
    log('motion complete')

def detail():
    wetcourt();props();garden();wear();atmosphere();storm();movement()
run()
