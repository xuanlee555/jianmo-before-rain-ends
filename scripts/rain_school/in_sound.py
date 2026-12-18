"""Rain at an empty school. All sound made for this shot. Run using Blender's bundled Python."""
from pathlib import Path
import math, wave
import numpy as np

DURATION=23
RATE=48000
TOTAL=RATE*DURATION
out=Path(__file__).resolve().parents[2]/'output'/'雨停以前'
work=out/'制作'
T=np.arange(TOTAL,dtype=np.float64)/RATE
TAU=math.tau
rng=np.random.default_rng(9981464)
rnd=rng.uniform
def normalized(x):
    return x/np.sqrt(np.mean(x*x)+1.e-16)
def band(sig,lo,hi,order=3,tilt=.0):
    spec=np.fft.rfft(sig)
    f=np.fft.rfftfreq(len(sig),1/RATE)
    f[0]=.01
    spec/=np.sqrt((1+(lo/f)**(order*2))*(1+(f/hi)**(order*2)))
    if tilt:spec*=(f/lo)**tilt
    return np.fft.irfft(spec,len(sig))
def bed(lo,hi,order=3,tilt=0.,n=TOTAL):
    return normalized(band(rng.normal(size=n),lo,hi,order,tilt))
def stereo(lo,hi,cor=.5,order=3,tilt=0.):
    mid=bed(lo,hi,order,tilt)
    return np.stack([math.sqrt(cor)*mid+math.sqrt(1-cor)*bed(lo,hi,order,tilt) for j in range(2)])
def smooth(f):
    c=max(5,int((DURATION+1)*f));u=T*(c-1)/DURATION
    k=u.astype(int);x=u-k
    x=x*x*(3-2*x)
    v=rng.normal(size=c)
    return v[k]*(1-x)+v[k+1]*x
def lay(buf,sig,at,pan,vol,delay=0.00039):
    pan=min(max(pan,-1),1)
    for side,c in enumerate((-1,1)):
        n=int(RATE*(at+max(0,-c*pan*delay)))
        l=max(n,0);r=min(TOTAL,n+len(sig))
        if r>l:buf[side,l:r]+=vol*math.sqrt(.5+.5*pan*c)*sig[l-n:r-n]
def expenv(t,start,attack,decay):
    t=np.maximum(0,t-start)
    return (1-np.exp(-t/attack))*np.exp(-t/decay)
def reflect(sig,decay=.43):
    tail=int((decay+.6)*RATE)
    t=np.arange(tail)/RATE
    result=np.zeros_like(sig)
    for ch in range(2):
        n=bed(79,3300,3,-.24,tail)*np.exp(-6.19*t/decay)*np.minimum(1,np.maximum(0,(t-.029)*65))
        ir=n/np.sqrt(np.sum(n*n))*.55
        for t0,v in ((.014,.26),(.039,-.163),(.066,.144),(.092,.115),(.141,-.103)):
            ir[int((t0+rnd(-.002,.002))*RATE)]+=v
        length=1<<int(math.ceil(math.log2(TOTAL+len(ir))))
        result[ch]=np.fft.irfft(np.fft.rfft(sig[ch]*.81+sig[1-ch]*.19,length)*np.fft.rfft(ir,length),length)[:TOTAL]
    return result


with wave.open(str(work/'雨声与远雷_48k.wav'),'rb') as w:
    assert w.getframerate()==RATE and w.getnchannels()==2
    old=np.frombuffer(w.readframes(w.getnframes()),dtype='<i2').reshape((-1,2)).T/32768
def s_curve(t,at,l):
    v=np.clip((t-at)/l,0,1)
    return v*v*(3-2*v)
# Sound perspective goes from the tiled passage, to the classroom, to the open window.
entrance=np.sin(s_curve(T,8.592,.409)*np.pi*.5)
room=s_curve(T,13.82,.412)
near=s_curve(T,19.791,.612)
gust=.89+.077*smooth(1.1)+.052*smooth(3.2)+.166*np.exp(-((T-17.133)/1.31)**2)
body=stereo(63,290,.72,3,-.59)*.022+stereo(260,1480,.48,3,-.39)*.023+stereo(1410,3310,.28,2,-.49)*.011
body*=gust*(1-room*.281+near*.196)
body+=stereo(41,111,.89,4,-.49)*(.019+.0031*smooth(1.84))
# Old glass and perforated windows on the left side.
window=stereo(661,6138,.27,3,-.471)*.021+stereo(4022,9383,.128,3,-.864)*.005
rains=np.zeros_like(window)
for j in range(16026):
    at=rnd(8.04,23.30)
    n=int(RATE*.034)
    t=np.arange(n)/RATE
    tap=expenv(t,0,.000207,rnd(.0021,.0059))*rng.normal(size=n)
    tap[1:]+=.7*tap[:-1]
    lay(rains,tap,at,rnd(-1,.9),rnd(.03,1)**2.6)
for ch in rains:ch[:]=normalized(band(ch,361,6577,2,-.238))*.012
window+=rains
window*=gust*(1-room*.398+near*.65)
window[0]*=1.11;window[1]*=.728
# Natural drips with a short pitched bubble, a split impact and a long diffuse decay.
drip=np.zeros_like(body)
for j in range(292):
    at=rnd(8.21,23.42);p=rnd(-1,.9)
    h=rnd(850,3510)
    t=np.arange(5920)/RATE
    sig=bed(345,5600,2,-.17,len(t))*expenv(t,.00001,.00022,.0048)
    sig+=.54*np.sin(TAU*h*(t+rnd(2.1,6.1)*t*t))*expenv(t,.00211,.00054,.00831)
    lay(drip,sig,at,p,rnd(.001,.025))
for at,p,vol in [(8.989,.73,.14),(9.721,-.578,.236),(9.803,-.516,.067),(10.583,.484,.122),(11.355,-.367,.164),(12.502,.512,.179),(13.726,.342,.082),(14.856,-.77,.138),(16.791,-.608,.183),(17.136,-.48,.071),(19.313,-.728,.116),(20.308,-.751,.147),(21.578,-.465,.163),(22.523,-.855,.088)]:
    h=rnd(552,1044);t=np.arange(12050)/RATE
    sig=bed(320,5230,2,-.46,len(t))*expenv(t,0,.00038,.0057)
    sig+=np.sin(TAU*h*(t+4*t*t))*expenv(t,.00308,.000768,.0163)*1.43
    sig+=np.sin(TAU*h*2.1*(t+1.81*t*t))*expenv(t,.00247,.000531,.0095)*.69
    sig+=bed(1101,6364,2,-.32,len(t))*expenv(t,.013,.002,.0124)*.375
    lay(drip,sig,at,p,vol)
    lay(drip,sig,at+rnd(.059,.105),-p,.156*vol)
# The old mechanical window frame occasionally responds to the wind.
metal=np.zeros_like(body)
for at,pan,freq,dur in [(10.251,.38,347,.44),(13.157,.726,259,.302),(16.519,-.716,403,.593),(18.044,.154,389,.219)]:
    t=np.arange(int(RATE*dur*2))/RATE
    vib=.011*np.sin(TAU*t*5.6)+.007*np.sin(TAU*t*12.9)+.036*t
    yh=TAU*np.cumsum(freq*(1+vib))/RATE
    sig=sum(k*np.sin(yh*i) for k,i in [(1,1),(.383,2.04),(.184,3.6),(.254,.506)])
    sig*=expenv(t,.001,dur*.134,dur*.416)*(.82+.13*np.sin(TAU*t*16))
    lay(metal,sig,at,pan,.0242)
for at in (12.17,15.6,17.47,20.977,21.149):
    t=np.arange(int(RATE*.604))/RATE
    sig=bed(1180,4410,2,-.29,len(t))*expenv(t,.001,.039,.096)
    sig*=.65+.27*np.sin(TAU*22.8*t)
    lay(metal,sig,at,-.41,.022)
hum=.004*np.sin(TAU*100*T)+.00181*np.sin(TAU*200*T)+.00107*np.sin(TAU*300*T)
body+=hum*(1.-room*.77)
distant=stereo(33,107,.87,3,-.267)*expenv(T,15.882,.424,2.26)*.098
distant+=stereo(76,211,.68,3,-.817)*expenv(T,16.564,.193,1.721)*.044
inner=body+window+metal+drip+distant
inner+=reflect(drip+metal,.967)*.59+reflect(window,1.31)*.264
inner+=reflect(drip+metal,2.676)*(.59-.32*room)
inner*=entrance*np.cos(s_curve(T,22.478,.522)*np.pi*.5)
final=inner.copy();final[:,:old.shape[1]]+=old
final=np.clip(final,-.965,.965)
path=out/'室内篇制作'/'楼内外环境声.wav'
with wave.open(str(path),'wb') as w:
    w.setnchannels(2);w.setsampwidth(2);w.setframerate(RATE)
    w.writeframes((final.T*32767.).astype('<i2').tobytes())
for a,b in [(0,9),(9,14),(14,20),(20,23)]:
    v=final[:,a*RATE:b*RATE]
    print(a,b,'peak/RMS',20*np.log10([np.max(abs(v)),np.mean(v**2)**.5]))

