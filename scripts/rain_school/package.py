"""Final shot setup. Append and pack the two review stills and the stereo mix in the shot file."""
import bpy, sys, os, json, time
from pathlib import Path
from mathutils import Vector
s=bpy.context.scene
root=Path(__file__).resolve().parents[2]
work=root/'output'/'雨停以前'
dev=work/'制作'
bpy.context.preferences.filepaths.save_version=0
s.frame_set(1)
bpy.context.view_layer.update()

def setup_gpu():
    prefs=bpy.context.preferences.addons['cycles'].preferences
    ok=any(d.type=='METAL' for d in prefs.get_devices_for_type('METAL'))
    if ok:
        prefs.compute_device_type='METAL'
        for d in prefs.devices:d.use=d.type=='METAL'
        s.cycles.device='GPU';s.cycles.denoising_use_gpu=True
        s.render.compositor_device='GPU'
    return ok
def still(frame=20):
    s.frame_set(frame)
    s.render.use_sequencer=False
    s.render.image_settings.media_type='IMAGE'
    s.render.resolution_x=2880
    s.render.resolution_y=1296
    s.render.resolution_percentage=100
    s.cycles.samples=48
    s.render.image_settings.file_format='PNG'
    s.render.image_settings.color_depth='8'
    s.render.image_settings.color_mode='RGB'
    s.render.image_settings.compression=29
    s.render.filepath=str(work/'雨停以前_剧照.png')
    bpy.ops.render.render(write_still=True)
    s.render.image_settings.file_format='OPEN_EXR'
    s.render.image_settings.color_depth='16'
    s.render.image_settings.exr_codec='ZIP'
    bpy.data.images['Render Result'].save_render(str(dev/'F020_线性.exr'),scene=s)
    s.frame_set(1)
    print('HERO',s.render.filepath,flush=True)
def add_image(path,name):
    im=bpy.data.images.load(str(path),check_existing=True)
    im.name=name
    im.use_fake_user=True
    if not im.packed_file:im.pack()
    im.filepath='//'+str(path.relative_to(work))
    return im
def pack():
    ed=s.sequence_editor or s.sequence_editor_create()
    if not list(ed.strips):
        track=ed.strips.new_sound('操场的雨声与远雷  /  48 kHz',str(dev/'雨声与远雷_48k.wav'),channel=1,frame_start=1)
        track.sound.pack()
        track.sound.filepath='//制作/雨声与远雷_48k.wav'
        track.show_waveform=True
    assert ed.strips[0].sound.packed_file
    s.sync_mode='AUDIO_SYNC'
    shot=add_image(work/'雨停以前_剧照.png','01  /  操场 · 第 20 帧')
    end=add_image(dev/'镜头/雨_0216.png','02  /  入口 · 第 216 帧')
    s.render.resolution_x=1920;s.render.resolution_y=864;s.render.resolution_percentage=100
    s.render.use_sequencer=True
    s.render.use_persistent_data=True
    s.render.use_file_extension=True
    s.render.image_settings.media_type='VIDEO'
    s.render.image_settings.file_format='FFMPEG'
    s.render.ffmpeg.format='MPEG4'
    s.render.ffmpeg.codec='H264'
    s.render.ffmpeg.constant_rate_factor='HIGH'
    s.render.ffmpeg.audio_codec='AAC'
    s.render.ffmpeg.audio_bitrate=256
    s.render.ffmpeg.audio_mixrate=48000
    s.render.ffmpeg.audio_channels='STEREO'
    s.render.filepath='//再渲染/雨停以前_'
    s.cycles.samples=10
    s.cycles.use_animated_seed=False
    s.cycles.preview_samples=12
    s.render.use_motion_blur=False
    s.view_settings.look='AgX - Medium High Contrast'
    s.world.color=(.013,.042,.071)
    # Display emissive fog cards and large rain meshes as wire in solid mode.
    for o in s.objects:
        if o.type=='MESH' and not o.visible_shadow and not o.visible_diffuse:
            o.display_type='WIRE' if not o.name.startswith(('01  /  斜雨','02  /  斜雨','03  /  斜雨')) else 'BOUNDS'
            o.hide_select=True
    for c in bpy.data.collections:
        if c.name[:2].isdigit():
            c.color_tag='COLOR_%02d'%((int(c.name[:2])+2)%8+1)
    s.frame_set(1)
    s.camera.select_set(True);bpy.context.view_layer.objects.active=s.camera
    for screen in bpy.data.screens:
        for a in screen.areas:
            sp=a.spaces.active
            if a.type=='VIEW_3D':
                sp.clip_end=500.;sp.clip_start=.075
                sp.region_3d.view_distance=29.
                sp.region_3d.view_location=Vector((0,-4.8,5))
                sp.region_3d.view_rotation=s.camera.rotation_euler.to_quaternion()
                if screen==bpy.context.window.screen:
                    sp.region_3d.view_perspective='CAMERA'
                    sp.overlay.show_overlays=False
                    sp.show_gizmo=False
                    sp.shading.type='SOLID'
                    sp.shading.color_type='MATERIAL'
                    sp.shading.light='STUDIO'
                    sp.shading.background_type='WORLD'
                    sp.shading.show_cavity=True
                    sp.shading.cavity_type='WORLD'
                    sp.region_3d.view_camera_zoom=9
            if a.type=='IMAGE_EDITOR' and screen.name.startswith('Rendering'):
                sp.image=shot
                sp.show_region_ui=False
            if a.type=='PROPERTIES' and screen==bpy.context.window.screen:sp.context='OUTPUT'
    for name,title in [('Rendering','剧照'),('Layout','镜头'),('Modeling','场景')]:
        w=bpy.data.workspaces.get(name)
        if w:w.name=title
    seg=s.compositing_node_group
    seg.name='雨停以前 · 雾、晕光与暗角'
    s['片名']='雨停以前'
    s['场景']='虚构的明德中学，三层教学楼与旧篮球场'
    s['摄影']='24 mm · T2.8 · 单镜头 · 实际轨迹 9.69 米'
    s['声音']='雨幕、树叶、金属滴水和远雷，立体声 48 kHz'
    notes=bpy.data.texts.get('读我 · 雨停以前') or bpy.data.texts.new('读我 · 雨停以前')
    notes.clear()
    notes.write("""雨停以前
明德中学是为本镜头设计的虚构校园。

镜头从篮球场推向门厅。学校的钟停在三点五十三分。
24 fps  /  第 1 至 216 帧  /  9 秒  /  1920 × 864
摄影机固定 24 mm 焦距，沿地面向前 9.55 米，并向右移动 1.62 米。
第 83 帧附近云层变亮，第 114 至 143 帧西廊灯管闪烁后熄灭。

“镜头”工作区从相机视角打开，实体模式便于检查几何和运镜。
“场景”工作区可自由环看，“剧照”工作区包含开场和收尾参考图。
按 F12 查看材质、雨丝、水面、灯光与合成效果。
场景按这个机位搭建，楼内只有镜头涉及的门厅、走廊和部分陈设。

声音已经打包在视频序列编辑器第一轨，可直接预览。
材质为程序节点，中文字已转为网格。所有场景资产均包含在此文件内。
工程默认以 Cycles 渲染，视频输出到工程旁的“再渲染”文件夹。
交付的 MP4 由逐帧 PNG 和原始 WAV 合成，并添加了轻微的胶片颗粒。""")
    bpy.ops.wm.save_as_mainfile(filepath=str(work/'雨停以前.blend'),compress=True)
    print('PACKED',ed.strips[0].frame_final_duration,flush=True)
def main():
    t=time.monotonic()
    setup_gpu()
    if 'reuse' not in sys.argv:still()
    pack()
    print('RESULT',json.dumps(dict(objects=len(s.objects),motion=s.frame_end,elapsed=round(time.monotonic()-t,2))))
main()
