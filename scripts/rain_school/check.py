from pathlib import Path
import bpy,json,sys,numpy as np
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parents[2]
home=root/'output'/'雨停以前'
dev=home/'制作'
sys.dont_write_bytecode=True
for sk in ('expert','lighting-rendering','animation'):
    sys.path.append(str(root/'vendor/blender'/('scenario-blender-'+sk)/'scripts'))
import bx_light as BL, bx_anim as A,bx_audit as BA
s=bpy.context.scene
def check():
    rpt={}
    cam=s.camera
    scans=[o for o in s.objects if o.type=='MESH']
    assert all(len(o.data.polygons) and all(abs(v-1.)<1.e-4 for v in o.scale) for o in scans)
    assert all(np.isfinite(np.array(o.matrix_world)).all() for o in scans)
    assert all(not n.node_tree or all(l.is_valid for l in n.node_tree.links) for n in bpy.data.materials)
    print('geo',sum(len(o.data.vertices) for o in scans),sum(len(o.data.polygons) for o in scans))
    print('color',BL.color_audit())
    key='tests'
    for o in scans:
        if o.name.startswith(('篮球架','东操场','操场','停在','宣传栏','主体 ')):
            # The net cord radius is 5 mm. Verify signed volumes in local space,
            # as float32 world-space triple products cancel at 18 m from the origin.
            old=o.location.copy()
            try:
                if o.name.startswith('篮球架'):o.location=(0,0,0)
                rep=BA.deliverable([o],profile='render',eps=.00005)
            finally:
                o.location=old
                bpy.context.view_layer.update()
            print(o.name,rep['pass'],rep['errors'][:4],rep['warnings'][:2],flush=True)
            rpt[o.name]=rep
    fr=list(range(s.frame_start,s.frame_end+1))
    camtrack=[];focus=[];euler=[]
    for f in fr:
        s.frame_set(f)
        camtrack.append(cam.matrix_world.translation.copy());euler.append(tuple(cam.rotation_euler))
        hit=world_to_camera_view(s,cam,Vector((0,-4.42,4.01)))
        assert 0.1<hit.x<.9 and .08<hit.y<.92
        focus.append([hit.x*1920,hit.y*864])
    s.frame_set(1)
    r=A.motion_report(camtrack,fr)
    print(A.format_report(r))
    print('nameplate start',focus[0],'end',focus[-1])
    print('max turn',np.abs(np.diff(euler,axis=0)).max())
    print('duration',len(fr)/s.render.fps)
    assert np.all(np.diff(np.array(camtrack)[:,1])>0)
    for name in ('look_001','look_216'):
        path=dev/(name+'.png')
        if not path.exists():continue
        rep=BL.analyse(str(path))
        print(rep['value_range'],rep['crush_pct'],rep['clip_pct'],rep['vignette_ratio'],BL.verdict(rep))
        BL.value_study(str(path),str(dev/(name+'V.png')))
    (dev/'check.json').write_text(json.dumps(rpt,indent=2,ensure_ascii=False))
    print('RESULT ok',flush=True)
check()
