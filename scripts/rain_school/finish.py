"""Encode the Blender frame sequence and its stereo soundscape. Requires FFmpeg + FFprobe."""
from pathlib import Path
import argparse,subprocess,json,math
from statistics import median

home=Path(__file__).resolve().parents[2]/'output'/'雨停以前'
work=home/'制作'
seq=work/'镜头'
wav=work/'雨声与远雷_48k.wav'
color='scale=out_color_matrix=bt709:in_range=full:out_range=tv:flags=full_chroma_int+accurate_rnd,setsar=1,format=yuv420p'
parser=argparse.ArgumentParser()
parser.add_argument('--test',action='store_true')
args=parser.parse_args()
count=24 if args.test else 216
name='一秒压片测试' if args.test else '雨停以前'
target=(work if args.test else home)/(name+'.mp4')
partial=work/(name+'.part.mp4')
def run(cmd):
    subprocess.run(cmd,check=True)
def read(cmd):
    return subprocess.check_output(cmd,encoding='utf-8')
def media(path):
    return json.loads(read(['ffprobe','-v','error','-count_frames','-show_streams','-show_format','-print_format','json',path]))
for f in range(1,count+1):
    pic=seq/f'雨_{f:04d}.png'
    assert pic.stat().st_size>90000
    with pic.open('rb') as h:
        data=h.read(24)
        assert data[:8]==b'\x89PNG\r\n\x1a\n'
        assert (int.from_bytes(data[16:20]),int.from_bytes(data[20:24]))==(1920,864)
dur=str(count/24)
run(['ffmpeg','-nostdin','-v','error','-y','-xerror','-framerate','24','-start_number','1','-threads','3','-i',seq/'雨_%04d.png','-i',wav,'-map','0:v','-map','1:a','-t',dur,'-filter_threads','3','-vf',color+',noise=c0s=3:c0f=t+u:c0_seed=118','-c:v','libx264','-threads','4','-crf','14','-preset','slow','-tune','film','-profile:v','high','-level:v','4.1','-maxrate','47M','-bufsize','58M','-g','48','-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-color_range','tv','-video_track_timescale','24000','-c:a','aac','-b:a','256k','-ar','48000','-ac','2','-metadata','title=雨停以前','-metadata','comment=明德中学 · 一镜，九秒。','-movflags','+faststart',partial])
report=media(partial)
v=next(t for t in report['streams'] if t['codec_type']=='video')
a=next(t for t in report['streams'] if t['codec_type']=='audio')
assert v['nb_read_frames']==str(count) and (v['width'],v['height'])==(1920,864)
assert v['avg_frame_rate']=='24/1' and a['sample_rate']=='48000' and a['channels']==2
assert all(abs(float(t['duration'])-float(dur))<.024 for t in (v,a))
run(['ffmpeg','-v','error','-xerror','-i',partial,'-f','null','-'])
# Detect duplicate frames, exposure spikes and dropped frames on decoded data.
stats=work/(name+'-luma.log')
run(['ffmpeg','-v','error','-xerror','-i',partial,'-vf','signalstats,metadata=mode=print:file='+str(stats),'-an','-f','null','-'])
def vals(field):
    return [float(line.split('=')[1]) for line in stats.read_text().splitlines() if field+'=' in line]
means=vals('YAVG');diff=vals('YDIF')[1:]
assert len(diff)==count-1 and min(diff)>.04
assert min(means)>24 and max(means)<140
checks={'total_frames':count,'min_avg_max_luma':[min(means),sum(means)/len(means),max(means)],
        'min_med_max_frame_difference':[min(diff),median(diff),max(diff)],
        'change_over_2x_median':[(i+2,k) for i,k in enumerate(diff) if k>median(diff)*2.0]}
print(json.dumps(checks,indent=2))
report['format']['filename']=str(target)
(work/(name+'-verify.json')).write_text(json.dumps(dict(probe=report,metrics=checks),indent=2,ensure_ascii=False))
partial.replace(target)
print('RESULT',target,round(target.stat().st_size/2**20,2),'MiB')

