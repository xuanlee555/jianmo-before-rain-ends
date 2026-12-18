"""Inspect or render the interior cameras in the long version."""
import bpy,sys,os,json,time
from pathlib import Path
s=bpy.context.scene
dev=Path(__file__).resolve().parents[2]/'output'/'雨停以前'/'室内篇制作'
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
full='render' in args
if not ('test' in args or full):raise SystemExit(0)
p=bpy.context.preferences.addons['cycles'].preferences
if any(d.type=='METAL' for d in p.get_devices_for_type('METAL')):
    p.compute_device_type='METAL'
    for d in p.devices:d.use=d.type=='METAL'
    s.cycles.device='GPU';s.cycles.denoising_use_gpu=True
    s.render.compositor_device='GPU'
else:s.cycles.device='CPU';s.render.compositor_device='CPU';s.cycles.denoising_use_gpu=False
s.render.use_persistent_data=True
s.render.use_sequencer=False
s.render.image_settings.media_type='IMAGE'
s.render.image_settings.file_format='PNG'
s.render.image_settings.color_mode='RGB'
s.render.image_settings.compression=12
s.render.resolution_x=int(os.getenv('RES','1920' if full else '1000'))
s.render.resolution_y=round(s.render.resolution_x*.45);s.render.resolution_percentage=100
s.cycles.samples=int(os.getenv('SAMPLES','10' if full else '6'))
s.cycles.use_animated_seed=False
s.cycles.use_adaptive_sampling=False
s.cycles.max_bounces=3
s.cycles.diffuse_bounces=1
tag=os.getenv('TAG','probe')
if full:
    start=int(os.getenv('START','217'));end=int(os.getenv('END','552'))
    frames=[f for f in dict.fromkeys([217,277,336,337,405,480,481,516,552]+list(range(start,end+1))) if start<=f<=end]
else:frames=list(map(int,os.getenv('FRAMES','217,275,336').split(',')))
print('BEGIN',s.cycles.device,s.render.resolution_x,s.cycles.samples,flush=True)
beg=time.monotonic()
for i,f in enumerate(frames):
    target=dev/'镜头'/f'内_{f:04d}.png' if full else dev/(tag+'_%d.png'%f)
    if full and target.is_file() and target.stat().st_size>90000:continue
    part=target.with_suffix('.part.png')
    t=time.monotonic()
    s.frame_set(f);bpy.context.view_layer.update()
    s.render.filepath=str(part)
    print('AT',f,s.camera.name,len(bpy.context.visible_objects),flush=True)
    bpy.ops.render.render(write_still=True)
    part.replace(target)
    print('FRAME %03d %03d/%03d  %.2fs  %.1fs elapsed'%(f,i+1,len(frames),time.monotonic()-t,time.monotonic()-beg),flush=True)
print('RESULT',json.dumps({'seconds':round(time.monotonic()-beg,2),'frames':len(frames)}),flush=True)
