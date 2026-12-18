"""Rain at an empty school. All sound made for this shot. Run using Blender's bundled Python."""
from pathlib import Path
import math, wave
import numpy as np

DURATION=9
RATE=48000
TOTAL=RATE*DURATION
out=Path(__file__).resolve().parents[2]/'output'/'雨停以前'
work=out/'制作'
T=np.arange(TOTAL,dtype=np.float64)/RATE
TAU=math.tau
rng=np.random.default_rng(222670126)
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

# Wind behind the walls, distant sheets of rain and leafy flutter.
gust=.92+.093*smooth(.47)+.019*smooth(3.9)+.21*np.exp(-((T-3.41)/.82)**2)-.08*np.exp(-((T-5.38)/1.17)**2)
air=stereo(48,245,.786,3,-.38)*(.32+.032*smooth(.95)+.07*smooth(2.8))
air+=stereo(210,580,.53,2,-.9)*(.235+.054*smooth(1.94))
air+=stereo(370,4910,.47,2,-.61)*.353
air+=stereo(2500,9810,.16,4,-.92)*(.107+.023*smooth(2.08)+.009*smooth(7.31))
air*=gust
# Thousands of little rain strikes on pavement, roots and leaves.
patter=np.zeros_like(air)
for distance,count,level,bandwidth in [(0,29530,.15,(380,9300)),(1,6430,.24,(750,13700)),(2,774,.315,(630,11500))]:
    layer=np.zeros_like(air)
    # short clusters of adjacent impacts
    for j in range(count):
        at=rnd(-.1,DURATION);pan=rnd(-.97,.97)
        tau=math.exp(rnd(-6.38,-4.24))
        n=int(tau*3.87*RATE)
        t=np.arange(n)/RATE
        wet=rnd(.1,1.)
        sig=rng.normal(size=n)
        sig[1:]+=sig[:-1]*wet
        sig*=np.exp(-t/tau)*(1.-np.exp(-t/rnd(.000125,.00135)))
        gain=level*(.077+rng.random()**5)*(.66+tau*47)
        lay(layer,sig,at,pan,gain)
        if j%6==0:lay(layer,sig,at+rnd(.0024,.0132),pan+rnd(-.23,.23),gain*rnd(.12,.67))
    for ch in layer:
        ch[:]=band(ch,*bandwidth,2,-.25)
    patter+=layer
patter=normalized(patter)*.418*gust
# A few nearer, distinct beads striking shallow water. Bubble resonances rise on collapse.
close=np.zeros_like(air)
for i in range(416):
    at=rnd(-.10,9)
    pitch=rnd(920,4700)
    tau=rnd(.0024,.009)
    pan=rnd(-.965,.965)
    t=np.arange(int(RATE*.094))/RATE
    burst=(rng.normal(size=len(t))*.91+np.sin(TAU*pitch*t*(1+t*4))*np.exp(-t*95)*1.13)*np.exp(-t/(tau*.74))
    bubble=np.sin(TAU*pitch*(t+t*t*rnd(4.3,9.)))*np.exp(-t/tau)
    sig=(1-np.exp(-t/.0003))*(burst+bubble*.7)
    lay(close,sig,at,pan,rnd(.061,.36))
for i,(t0,pan) in enumerate([(0.28,-.82),(.91,.58),(1.686,-.43),(2.294,.87),(2.55,-.27),(3.82,.57),(5.456,-.74),(6.268,.53),(6.989,-.39),(7.61,.75),(7.729,.68),(8.54,-.622)]):
    t=np.arange(int(RATE*.22))/RATE
    f=rnd(570,1580)
    sig=bed(590,6400,2,0,len(t))*expenv(t,0,.0003,.008)
    sig+=np.sin(TAU*f*(t+t**2*3.92))*expenv(t,.0033,.0006,.011)*1.39
    sig+=np.sin(TAU*f*1.85*t)*expenv(t,.002,.00035,.008)*.42
    sig+=bed(700,9800,2,0,len(t))*expenv(t,.0068,.001,.018)*.37
    lay(close,sig,t0,pan,rnd(.7,1.09))
    lay(close,sig,t0+rnd(.02,.044),pan,.142)
for ch in close:ch[:]=band(ch,220,11900,3,-.21)
close=normalized(close)*.169
# Flecks on the hollow steel frame to camera left. A barely audible ballast fails on the west side.
steel=np.zeros_like(air)
for j in range(162):
    at=rnd(-.12,9.)
    left=bool(rng.integers(2))
    pan=(-.68-at*.043 if left else .49+at*.052)
    t=np.arange(int(RATE*.19))/RATE
    base=rnd(.98,1.013)*(428.2 if left else 623.14)
    sig=bed(1300,9250,3,.1,len(t))*expenv(t,0,.00029,.0045)*.61
    for partial,tau,gain in ((1,.043,.47),(1.8,.025,.3),(2.134,.021,.313),(3.27,.017,.25),(5.21,.013,.19),(6.442,.008,.112)):
        sig+=np.sin(TAU*base*partial*t)*expenv(t,0,.00054,tau)*gain
    strength=(.22+rng.random()**3)*(.85 if left else .66)
    if left:strength*=math.exp(-max(0.,at-2)*.835)
    else:strength*=.58+.52*at/9.
    lay(steel,sig,at,pan,strength*.631)
points=[(1,1.),(113,1.),(115,.25),(117,.93),(121,.74),(124,.09),(126,.52),(128,.04),(133,.03),(134,.371),(137,.025),(143,.0),(216,.0)]
env=np.interp(T,[(f-1)/24+.058 for f,g in points],[g for f,g in points])
hum=(np.sin(TAU*100*T)+.34*np.sin(TAU*200*T)+.094*np.sin(TAU*350*T)+.286*np.sin(TAU*300*T))*env
lay(steel,hum,0,-.57,.055)
for frame in (114,117,123,126,134,137):
    t=np.arange(int(RATE*.21))/RATE
    sig=bed(109,2900,2,-.15,len(t))*expenv(t,0,.00039,.021)+np.sin(2*np.pi*413*t)*expenv(t,.004,.00089,.039)
    lay(steel,sig,(frame-1)/24+.079,-.64,rnd(.23,.385))
# Soft rolling thunder across the school, the sound arrives after the light at frame 83.
thunder=np.zeros_like(air)
t=4.438
for j in range(13):
    at=t+(.0 if j==0 else rnd(.077,1.776))
    f=rnd(56.,126.)
    a=rnd(.01,.178)
    span=rnd(.244,.89)
    sig=(bed(28,f,3,-.48)+bed(71,179,2,-.15)*.49+bed(164,530,3,-.75)*.152)
    sig*=expenv(T,at,a,span)*(.94+.12*smooth(18))
    sig=np.tanh(sig*1.29)
    lay(thunder,sig,0,rnd(-.44,.59),rnd(.33,.91))
for j in range(3):
    at=t+[.013,.247,.46][j]
    sig=(bed(69,311,3,-.83)+bed(435,1378,2,-.49)*.11)*expenv(T,at,.006,.24)
    lay(thunder,sig,0,.19-.13*j,.495-j*.099)
thunder+=stereo(30,76,.92,3,-.083)*expenv(T,t+.08,.22,1.76)*1.286
thunder+=stereo(52,153,.78,3,-.16)*expenv(T,t+.6,.52,1.585)*.864
thunder+=reflect(thunder,2.84)*.36
thunder*=1.045
rain=air+patter+close+steel
rain+=reflect(patter*.68+close+steel,.987)*.377
rain+=reflect(air,.632)*.245
final=rain*(.95-.113*np.exp(-((T-5.4)/1.38)**2))+thunder
for ch in final:ch[:]=band(ch,28,15300,4)
fade=np.sin(.5*np.pi*np.minimum(1,T/.155))*np.sin(.5*np.pi*np.clip((DURATION-T)/.41,0,1))
final=np.tanh(final*.095)*.987*fade
def save(path,stereo):
    with wave.open(str(path),'wb') as f:
        f.setnchannels(2);f.setsampwidth(2);f.setframerate(RATE)
        f.writeframes(np.clip(stereo.T*32767.,-32767,32767).astype('<i2').tobytes())
    print(path,'dB peak / RMS',np.round(20*np.log10([np.max(abs(stereo)),np.mean(stereo**2)**.5]),3))
save(work/'雨声与远雷_48k.wav',final)

