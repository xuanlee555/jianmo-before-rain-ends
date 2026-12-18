"""Final 23 second master from the original and new Cycles frames. No frame interpolation."""
from pathlib import Path
import subprocess as sp
import os,sys,json,statistics
work=Path(__file__).resolve().parents[2]/'output'/'雨停以前'
dev=work/'室内篇制作'
outside=work/'制作'/'镜头'
inside=dev/'镜头'
master=work/'雨停以前_室内外完整版.mp4'
focus=work/'雨停以前_室内段落.mp4'
snd=dev/'楼内外环境声.wav'
def run(args):
    return sp.run(['ffmpeg','-y','-v','error','-nostdin','-xerror',*args],check=True)
def verify(path,n):
    data=json.loads(sp.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-of','json',path]))
    video,audio=data['streams'][:2]
    assert int(video['nb_read_frames'])==n and video['avg_frame_rate']=='24/1'
    assert (video['width'],video['height'])==(1920,864)
    assert audio['channels']==2 and audio['sample_rate']=='48000'
    assert all(abs(float(t['duration'])-n/24)<.024 for t in (video,audio))
    statfile=dev/(path.stem+'_逐帧.log')
    run(['-i',path,'-filter_threads','2','-vf','signalstats,metadata=mode=print:file='+str(statfile),'-af','anull','-f','null','-'])
    lines=statfile.read_text().splitlines()
    def key(k):return [float(x.split('=')[-1]) for x in lines if k+'=' in x]
    means=key('YAVG');delta=key('YDIF')[1:]
    assert len(means)==n and min(means)>20 and max(means)<155
    assert min(delta)>.012
    v={'frames':n,'duration':float(video['duration']),'luma':[min(means),max(means)],'delta_min_mean_max':[min(delta),statistics.mean(delta),max(delta)],'largest_changes':sorted([(round(d,3),k+2) for k,d in enumerate(delta)],reverse=True)[:7]}
    print(path.name,v,flush=True)
    (dev/(path.stem+'检查.json')).write_text(json.dumps({'probe':data,'decoded':v},indent=2,ensure_ascii=False))
for j in range(1,553):
    frame=outside/f'雨_{j:04d}.png' if j<=216 else inside/f'内_{j:04d}.png'
    with frame.open('rb') as fp:
        b=fp.read(24)
        assert b[:8]==b'\x89PNG\r\n\x1a\n' and (int.from_bytes(b[16:20]),int.from_bytes(b[20:24]))==(1920,864),frame
print('INPUT 552 OK',flush=True)
if 'copy' not in sys.argv:
    tmp=dev/'完整影片_编码.mp4'
    filters='[0:v]trim=end_frame=216,setpts=PTS-STARTPTS[o];[1:v]trim=end_frame=336,setpts=PTS-STARTPTS[i];[o][i]concat=n=2:v=1:a=0,scale=out_color_matrix=bt709:in_range=full:out_range=tv:flags=full_chroma_int+accurate_rnd,setsar=1,format=yuv420p,noise=c0s=3:c0f=t+u:c0_seed=118[film]'
    run(['-framerate','24','-start_number','1','-threads','3','-i',outside/'雨_%04d.png',
         '-framerate','24','-start_number','217','-threads','3','-i',inside/'内_%04d.png','-i',snd,
         '-filter_complex_threads','3','-filter_complex',filters,'-map','[film]','-map','2:a',
         '-r','24','-fps_mode','cfr','-t','23','-c:v','libx264','-threads','5','-crf','15','-preset','medium','-tune','film',
         '-profile:v','high','-level:v','4.1','-maxrate','46M','-bufsize','56M','-g','48','-force_key_frames','9,14,20',
         '-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-video_track_timescale','24000',
         '-c:a','aac','-b:a','256k','-ar','48000','-ac','2','-metadata','title=雨停以前 · 室内外完整版',
         '-metadata','comment=操场 / 西廊 / 初三二班 / 纸飞机','-movflags','+faststart',tmp])
    verify(tmp,552)
    tmp.replace(master)
tmp=dev/'楼内_编码.mp4'
run(['-ss','9','-i',master,'-ss','9','-i',snd,'-map','0:v','-map','1:a','-t','14','-c:v','copy',
     '-af','afade=t=in:st=0:d=0.105','-c:a','aac','-b:a','256k','-ar','48000','-ac','2','-metadata','title=雨停以前 · 室内段落',
     '-movflags','+faststart',tmp])
verify(tmp,336)
tmp.replace(focus)
print('RESULT',master,focus,flush=True)

