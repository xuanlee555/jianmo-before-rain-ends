"""Finish editorial markers, embedded frame references, stereo master and timeline for the user."""
from pathlib import Path
import bpy,sys,json,os,time
s=bpy.context.scene
base=Path(__file__).resolve().parents[2]/'output'/'雨停以前'
dev=base/'室内篇制作'
seq=dev/'镜头'
bpy.context.preferences.filepaths.save_version=0
def gpu():
    p=bpy.context.preferences.addons['cycles'].preferences
    if any(d.type=='METAL' for d in p.get_devices_for_type('METAL')):
        p.compute_device_type='METAL'
        for d in p.devices:d.use=d.type=='METAL'
        s.cycles.device='GPU';s.cycles.denoising_use_gpu=True
        s.render.compositor_device='GPU'
    else:
        s.cycles.device='CPU';s.cycles.denoising_use_gpu=False
        s.render.compositor_device='CPU'
def highres(f,target):
    gpu()
    s.frame_set(f)
    s.render.resolution_x=2560;s.render.resolution_y=1152;s.render.resolution_percentage=100
    s.cycles.samples=36
    s.render.use_sequencer=False
    s.render.image_settings.media_type='IMAGE'
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_depth='8'
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.compression=24
    s.render.filepath=str(target)
    bpy.ops.render.render(write_still=True)
    s.render.image_settings.file_format='OPEN_EXR'
    s.render.image_settings.color_depth='16'
    bpy.data.images['Render Result'].save_render(str(dev/'初三二班_线性.exr'),scene=s)
def picture(path,name):
    image=bpy.data.images.load(str(path),check_existing=True)
    image.name=name;image.use_fake_user=True
    if not image.packed_file:image.pack()
    image.filepath='//'+str(path.relative_to(base))
    return image
start=time.monotonic()
assert s.frame_end==552
hero=base/'雨停以前_教室.png'
if 'cover' in sys.argv:
    highres(int(os.getenv('COVER','417')),hero)
if 'pack' in sys.argv:
    ed=s.sequence_editor or s.sequence_editor_create()
    for st in list(ed.strips):ed.strips.remove(st)
    snd=ed.strips.new_sound('雨停以前 | 门外、走廊、窗边',str(dev/'楼内外环境声.wav'),channel=1,frame_start=1)
    snd.sound.pack()
    snd.sound.filepath='//室内篇制作/楼内外环境声.wav'
    snd.show_waveform=True
    s.sync_mode='AUDIO_SYNC'
    refs=[picture(seq/'内_0252.png','03  /  西廊 · 雨声入楼'),picture(hero,'04  /  初三二班 · 明天见'),picture(seq/'内_0528.png','05  /  窗边 · 纸飞机')]
    for area in (a for screen in bpy.data.screens for a in screen.areas):
        if area.type=='IMAGE_EDITOR' and area.spaces.active.image and area.spaces.active.image.name.startswith('01  /'):
            area.spaces.active.image=refs[1]
    s.render.resolution_x=1920;s.render.resolution_y=864;s.render.resolution_percentage=100
    s.render.use_sequencer=True
    s.render.use_persistent_data=True
    s.render.use_file_extension=True
    s.render.image_settings.media_type='VIDEO'
    s.render.image_settings.file_format='FFMPEG'
    enc=s.render.ffmpeg
    enc.format='MPEG4';enc.codec='H264';enc.constant_rate_factor='HIGH'
    enc.audio_codec='AAC';enc.audio_bitrate=256;enc.audio_mixrate=48000;enc.audio_channels='STEREO'
    s.render.filepath='//再渲染/室内外版_'
    s.cycles.samples=10
    s.render.use_motion_blur=False
    s.frame_set(337);bpy.context.view_layer.update()
    s['片名']='雨停以前 · 室内外完整版'
    s['场景']='明德中学的操场、西廊、初三二班和窗边课桌'
    s['摄影']='4 个机位 · 24 / 25 / 24.8 / 51 mm'
    s['声音']='完整 23 秒立体声 · 48 kHz'
    for c in bpy.data.collections:
        if c.name[:2].isdigit():c.color_tag='COLOR_%02d'%((int(c.name[:2])+2)%8+1)
    for obj in s.objects:
        if obj.type=='MESH' and not obj.visible_shadow and not obj.visible_diffuse:obj.hide_select=True
    for obj in bpy.context.selected_objects:obj.select_set(False)
    bpy.context.view_layer.objects.active=s.camera
    s.camera.select_set(True)
    for area in bpy.context.screen.areas:
        if area.type=='VIEW_3D':
            space=area.spaces.active
            space.use_local_camera=False
            space.camera=s.camera
            space.overlay.show_overlays=False
            space.shading.type='SOLID'
            space.shading.color_type='MATERIAL'
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_camera_zoom=9
        elif area.type=='DOPESHEET_EDITOR':
            area.spaces.active.show_region_ui=False
    text=bpy.data.texts.get('读我 · 雨停以前') or bpy.data.texts.new('读我 · 雨停以前')
    text.clear()
    text.write("""雨停以前  /  明德中学

本版包含 4 个镜头，共 23 秒。打开工程时停在第 337 帧的教室，按 Shift + 左方向键回到全片开头。
时间轴有绑定到摄影机的切换标记。拖动时间轴可以查看每段布景和运镜。

第 1 至 216 帧      从积水球场推向灯下的门厅     24 mm
第 217 至 336 帧    沿西廊经过教室和公告栏       25 mm
第 337 至 480 帧    由后排推向黑板和讲台        24.8 mm
第 481 至 552 帧    窗边课桌上的纸飞机           51 mm

操场、走廊和教室是按机位搭建的独立布景。物体的视口和渲染可见性随时间切换。
教室全景与纸飞机使用同一套几何和灯光。窗帘用形态键驱动，吊扇、落雨和相机都有关键帧。
工作区“镜头”用于检查几何，按 F12 可查看材质、灯光和合成。
工作区“剧照”可从图像菜单切换到内嵌的五张参考图。
完整声音已打包在序列编辑器的第一轨。文字均已转为网格。

Cycles  /  24 fps  /  1920 × 864  /  立体声 48 kHz
默认视频输出到“再渲染”文件夹。交付版 MP4 用逐帧渲染的 PNG 合成，另加细微胶片颗粒。
""")
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(base/'雨停以前_室内外完整版.blend'),compress=True)
    print('RESULT',json.dumps({'cameras':len(s.timeline_markers),'objects':len(s.objects),'frames':s.frame_end,'elapsed':round(time.monotonic()-start,2)}),flush=True)

