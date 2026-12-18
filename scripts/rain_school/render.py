"""Render all 216 camera samples directly in Cycles with a resumable image sequence."""
import bpy, os, time, json, sys
from pathlib import Path
s=bpy.context.scene
t0=time.monotonic()
home=Path(bpy.data.filepath).parent
seq=home/'制作'/'镜头'
seq.mkdir(exist_ok=True,parents=True)
p=bpy.context.preferences.addons['cycles'].preferences
isGPU=any(d.type=='METAL' for d in p.get_devices_for_type('METAL'))
if isGPU:
    p.compute_device_type='METAL'
    for d in p.devices:d.use=d.type=='METAL'
    s.cycles.device='GPU'
    s.cycles.denoising_use_gpu=True
    s.render.compositor_device='GPU'
s.render.use_persistent_data=True
s.render.image_settings.media_type='IMAGE'
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_depth='8'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=16
s.render.engine='CYCLES'
s.render.use_sequencer=False
s.render.resolution_x=1920;s.render.resolution_y=864;s.render.resolution_percentage=100
s.cycles.samples=10
s.cycles.use_animated_seed=False
s.render.use_motion_blur=False
print('START',s.cycles.device,s.cycles.samples,s.render.resolution_x,len(s.objects),flush=True)
def render():
    priority=[1,44,82,116,154,185,216]
    frames=list(dict.fromkeys(priority+list(range(1,217))))
    for i,f in enumerate(frames):
        target=seq/('雨_%04d.png'%f)
        if target.exists() and target.stat().st_size>90000:continue
        part=target.with_suffix('.part.png')
        t=time.monotonic()
        s.frame_set(f);s.render.filepath=str(part)
        bpy.ops.render.render(write_still=True)
        assert part.stat().st_size>90000
        part.replace(target)
        print('FRAME %03d %03d/216  %.2fs  %.1fs elapsed'%(f,i+1,time.monotonic()-t,time.monotonic()-t0),flush=True)
    print('RESULT',json.dumps({'frames':len(list(seq.glob('雨_????.png'))),'seconds':round(time.monotonic()-t0,2)}),flush=True)
render()
