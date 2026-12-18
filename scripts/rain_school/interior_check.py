"""Checks for the packed timeline and all four live camera cuts."""
import bpy,sys,json,os
from pathlib import Path
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
import numpy as np
s=bpy.context.scene
root=Path(__file__).resolve().parents[2]
base=root/'output'/'雨停以前'
dev=base/'室内篇制作'
for sk in ('expert','animation','lighting-rendering'):
    sys.path.append(str(root/'vendor/blender'/('scenario-blender-'+sk)/'scripts'))
import bx_audit as audit,bx_light as light,bx_anim as anim
assert (s.frame_start,s.frame_end,s.render.fps)==(1,552,24)
assert len(s.timeline_markers)==4
assert (s.render.resolution_x,s.render.resolution_y)==(1920,864)
if 'packed' in sys.argv:
    strips=list(s.sequence_editor.strips)
    assert len(strips)==1 and strips[0].sound.packed_file and not strips[0].mute
    assert strips[0].frame_final_duration==552 and strips[0].frame_final_start==1
    photos=[im for im in bpy.data.images if im.source=='FILE' and im.users and im.type=='IMAGE']
    assert len(photos)==5 and all(im.packed_file for im in photos)
    assert not [lib.name for lib in bpy.data.libraries if lib.users]
    print('PACKED',len(photos),strips[0].sound.name,flush=True)
    lighting=light.analyse(str(base/'雨停以前_教室.png'),exr=str(dev/'初三二班_线性.exr'))
    print('LIGHT',lighting['mean_luma'],lighting['crush_pct'],lighting['clip_pct'],lighting['value_range'],light.verdict(lighting))
    light.value_study(str(base/'雨停以前_教室.png'),str(dev/'明暗检查.png'),width=450)
assert all(all(l.is_valid for l in tree.links) for tree in [s.compositing_node_group]+[m.node_tree for m in bpy.data.materials if m.node_tree])
shots=[]
geo={}
for i,(fr0,fr1,prefix,look) in enumerate([(1,216,'A1',(0,-4.4,4.)),(217,336,'02',(0,22.178,1.721)),(337,480,'03',(0,10.59,1.94)),(481,552,'04',(-2.131,5.823,.836))]):
    frames=list(range(fr0,fr1+1))
    p=[]
    for fr in frames:
        s.frame_set(fr)
        assert s.camera.name.startswith(prefix),s.camera.name
        x,y,z=world_to_camera_view(s,s.camera,Vector(look))
        assert .05<x<.95 and .05<y<.95 and z>0,(fr,x,y,z)
        p.append(tuple(s.camera.matrix_world.translation))
        if fr in [fr0,fr1]:
            visible=[o for o in s.objects if o.type=='MESH' and not o.hide_render]
            assert all(len(o.data.polygons) and np.allclose(o.scale,(1,1,1)) for o in visible)
            assert all(not o.hide_viewport for o in visible)
            names=[o.name for o in visible]
            assert any(n.startswith(['篮球架','穿堂门','黑板 | 白灰','纸飞机 | 作业纸'][i]) for n in names)
            assert not any(n.startswith(['穿堂门','黑板 | 白灰','篮球架','穿堂门'][i]) for n in names)
            print(fr,s.camera.name,len(visible),flush=True)
    v=np.linalg.norm(np.diff(p,axis=0),axis=1)
    assert min(v)>.0002 and np.abs(np.diff(v)).max()<.003
    shots.append({'name':s.camera.name,'lens':s.camera.data.lens,'duration':len(p)/24,'distance':round(float(v.sum()),4),'peak':round(float(v.max()),5)})
    if i==1:parts=['过道 | 墙边的椅子','旧式吊灯 2']
    elif i==2:parts=['特写 | 窗边课桌','03 | 教室挂钟','吊扇 | 风带动的叶片']
    elif i==3:parts=['半截橡皮','蓝漆铅笔','纸飞机 | 作业纸折翼']
    else:parts=[]
    for part in parts:
        o=next((o for o in visible if o.name.startswith(part)),None)
        if o:
            # Local origin avoids cancellation in the volume of submillimetre parts far from zero.
            orig=o.location.copy()
            center=sum((o.matrix_world @ Vector(c) for c in o.bound_box),Vector())/8
            try:
                o.location=orig-center
                gate=audit.deliverable([o],profile='render',eps=1e-6)
            finally:
                o.location=orig
                bpy.context.view_layer.update()
            geo[o.name]=dict(status=gate['pass'],errors=gate['errors'],warnings=gate['warnings'])
            print(part,gate['errors'],gate['warnings'][:2],flush=True)
print('RESULT',json.dumps(shots,ensure_ascii=False),flush=True)
(dev/'镜头检查.json').write_text(json.dumps(dict(pos=shots,geometry=geo),ensure_ascii=False,indent=2))

