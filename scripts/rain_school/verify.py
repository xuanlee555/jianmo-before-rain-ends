"""Read back the saved .blend and verify the shot plus resource packing."""
from pathlib import Path
import bpy, json, math, sys
import numpy as np
root=Path(__file__).resolve().parents[2]
sys.dont_write_bytecode=True
sys.path.append(str(root/'vendor/blender/scenario-blender-lighting-rendering/scripts'))
import bx_light as bl
s=bpy.context.scene
base=root/'output'/'雨停以前';log=base/'制作'
assert (s.frame_start,s.frame_end,s.render.fps)==(1,216,24)
assert s.camera and s.camera.data.lens==24
assert len(s.objects)>=121
assert (s.render.resolution_x,s.render.resolution_y)==(1920,864)
assert s.render.ffmpeg.audio_codec=='AAC' and s.render.ffmpeg.codec=='H264'
assert s.compositing_node_group and s.render.use_compositing
assert not [lib.name for lib in bpy.data.libraries if lib.users]
strips=list(s.sequence_editor.strips)
assert len(strips)==1 and strips[0].type=='SOUND'
assert strips[0].frame_final_duration==216 and strips[0].frame_final_start==1
assert strips[0].sound.packed_file and not strips[0].mute
files=[im for im in bpy.data.images if im.source=='FILE' and im.users>0 and im.type=='IMAGE']
for im in files:
    assert im.packed_file,im.name
assert len(files)>=2
assert all(all(l.is_valid for l in tree.links) for tree in [s.compositing_node_group]+[m.node_tree for m in bpy.data.materials if m.node_tree])
samples=[]
for frame in range(1,217):
    s.frame_set(frame)
    samples.append([*s.camera.matrix_world.translation,*s.camera.rotation_euler])
p=np.array(samples)
moves=np.linalg.norm(np.diff(p[:,:3],axis=0),axis=1)
assert np.all(np.diff(p[:,1])>0)
assert min(moves)>0 and max(moves)<.06
assert np.max(np.abs(np.diff(p[:,3:],axis=0)))<.0005
s.frame_set(1)
stills=base/'雨停以前_剧照.png';master=log/'F020_线性.exr'
rep=bl.analyse(str(stills),exr=str(master))
bl.value_study(str(stills),str(log/'亮度层次.png'),width=524)
print('light verdict',bl.verdict(rep))
summary=dict(fps=s.render.fps,frames=216,camera_travel_m=round(float(sum(moves)),3),objects=len(s.objects),
    images=[(im.name,list(im.size)) for im in files],sound=strips[0].sound.name,
    lights=rep,verdict=bl.verdict(rep),color=bl.color_audit())
print('RESULT',json.dumps(summary,ensure_ascii=False),flush=True)
(log/'交付检查.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False))

