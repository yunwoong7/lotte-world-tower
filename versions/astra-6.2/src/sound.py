"""Original 48 kHz stereo film sound. Values describe the mix and picture timing."""
from pathlib import Path
from math import pi
import sys,wave
import numpy as np

RATE=48000
FPS=24
SECS=48
N=RATE*SECS
rng=np.random.default_rng(5552017)
mix=np.zeros((N,2),dtype='f')
t=np.arange(N,dtype='f')/RATE

def band(n,lo,hi):
    hz=np.fft.rfftfreq(n,1/RATE);hz[0]=.01
    shape=1/np.sqrt((1+(lo/hz)**6)*(1+(hz/hi)**8))
    shape[0]=0
    b=np.fft.irfft(np.fft.rfft(rng.normal(size=n))*shape,n).astype('f')
    return b/(np.sqrt(np.mean(b*b))+1.e-12)

def env(x,knots):
    return np.interp(x,*zip(*knots)).astype('f')

def put(at,a,pan=0):
    i=round(at*RATE);l=min(len(a),N-i)
    if l<=0:return
    g=(pan+1)*pi/4
    mix[i:i+l,0]+=a[:l]*np.cos(g)
    mix[i:i+l,1]+=a[:l]*np.sin(g)

def f(n):
    return (n-1)/FPS

def metal(at,fund,power,pan,tail=.65):
    u=np.arange(int(tail*RATE),dtype='f')/RATE
    a=np.zeros_like(u)
    for freq,dec,k in ((1,.10,.30),(1.62,.16,.46),(2.74,.13,.32),(4.25,.10,.22),(5.76,.08,.13)):
        a+=k*np.sin(2*pi*fund*freq*u)*np.exp(-u/dec)
    a=(a+.19*band(len(u),620,3800)*np.exp(-u/.014))*(1-np.exp(-u/.0014))*power
    put(at,a,pan);put(at+.091,a*.15,-pan);put(at+.235,a*.055,pan*.7)

def transient(at,lo,hi,amp,dec,pan):
    u=np.arange(int(RATE*dec*6),dtype='f')/RATE
    a=band(len(u),lo,hi)*np.exp(-u/dec)*(1-np.exp(-u/.009))*amp
    put(at,a,pan)

def sustained(start,end,lower,upper,amplitude,pan):
    n=int((end-start)*RATE);u=np.arange(n,dtype='f')/RATE
    contour=env(u,[(0,0),(.46,1),(end-start-.50,.87),(end-start,0)])
    put(start,band(n,lower,upper)*contour*amplitude,pan)

def resonant_distance(frame,power,pan,delay):
    at=f(frame)+delay
    u=np.arange(round(RATE*2.5),dtype='f')/RATE
    low=band(len(u),26,160)
    middle=band(len(u),140,880)
    texture=band(len(u),750,3700)
    ic=(1-np.exp(-u/.012))
    s=(low*.74*np.exp(-u/.45)+middle*.40*np.exp(-u/.20)+texture*.16*np.exp(-u/.067))*ic
    s+=.10*np.sin(2*pi*(47*u+3.2*(1-np.exp(-u*9))))*np.exp(-u/.59)
    put(at,power*s,pan)
    put(at+.21,power*s*.22,-pan*.8)
    put(at+.39,power*s*.12,pan*.42)
    put(at+.64,power*s*.07,-pan*.48)
    tail=rng.uniform(.08,.18,8)
    for n,v in enumerate(tail):
        transient(at+.06*n+v,1500+rng.uniform(-180,500),3900,.008*power/.26,.04,rng.uniform(-.85,.85))

def sound(path):
    # A single unbroken lakeside ambience crosses the construction and opening-day edits.
    near=env(t,[(0,.53),(3,.59),(4,.15),(7.9,.16),(8.6,.48),(15,.67),(20,.28),(24,.28),(29,.61),(34,.79),(38,.9),(47,1),(48,.7)])
    for side in (-1,1):
        gust=.68+.16*np.sin(t*(.72+side*.041))+.11*np.cos(t*(1.53+side*.12))
        mix[:,(side+1)//2]+=near*gust*(band(N,49,340)*.032+band(N,240,1360)*.014)
    low=band(N,37,138)
    traffic=env(t,[(0,.65),(4,.71),(8,.25),(17,.64),(25,.80),(32,.64),(37,.44),(45,.22),(48,.21)])
    put(0,.039*traffic*low+.010*traffic*band(N,140,460),.07)
    # Close steel, wet concrete delivery and engine rotation are acoustic reconstructions.
    for fr,base in [(21,161),(52,94),(80,141),(107,263),(118,289),(131,205),(146,233),(158,191)]:
        metal(f(fr),base,.09 if fr<103 else .145, -.45+.65*(fr%8)/8)
    pump_start,pump_end=f(128),f(198)
    u=np.arange(int((pump_end-pump_start)*RATE))/RATE
    gate=np.sin(pi*u/(pump_end-pump_start))**.6
    s=gate*(band(len(u),55,230)*.10+band(len(u),335,1700)*.043)
    s+=gate*.045*np.sin(2*pi*41*u+.21*np.sin(2*pi*2.15*u))
    put(pump_start,s,-.3)
    for fr in (212,235,259,286,312,331,349,366,389,408,426,453,470,496,527,547,578,589,614,641,660,685,717,735,756):
        close=572<=fr<=628
        metal(f(fr),rng.uniform(175,278) if close else rng.uniform(85,170),(.18 if close else .07)*rng.uniform(.75,1.08),rng.uniform(-.58,.62))
    sustained(f(310),f(372),90,1000,.032,.38)
    sustained(f(571),f(618),520,2200,.025,-.40)
    sustained(f(700),f(770),140,710,.023,.2)
    # A pentatonic harmonic bed below the site noise widens gradually over the city.
    music=env(t,[(0,0),(2,.035),(8,.11),(17,.23),(23,.14),(29,.30),(33,.43),(37,.67),(44,.48),(47,.48),(48,0)])
    for j,pitch in enumerate((55,82.4069,110,164.8138,220,277.1826)):
        mod=.80+.18*np.sin(t*.48+j)
        v=music*mod*(.030/(1+j*.34))*(np.sin(2*pi*pitch*t+.26*np.sin(t*.44+j))+.24*np.sin(2*pi*2*pitch*t+.7))
        put(0,v,-.54+j*.21)
    sustained(f(838),f(945),220,1450,.011,-.16)
    # Arrival delays and independent stereo returns place the digital finale across the lake.
    for frame,pow,pan,delay in ((909,.118,-.38,.55),(925,.113,.31,.54),(945,.16,-.10,.52),(973,.14,.23,.55),(989,.15,-.31,.56),
          (1008,.182,.40,.66),(1016,.148,-.29,.70),(1034,.26,-.22,.75),(1045,.167,.43,.72),
          (1052,.234,-.49,.77),(1063,.27,.26,.72),(1070,.31,-.26,.79),(1083,.23,.36,.72),(1091,.225,.05,.75)):
        resonant_distance(frame,pow,pan,delay)
    # Two quiet metallic notes give the final picture an audible cadence, with a tail over the title.
    for st,note,pn in [(f(816),369.994,-.23),(f(880),277.183,.23),(f(1121),220,-.16)]:
        u=np.arange(2*RATE)/RATE
        z=(1-np.exp(-u/.064))*np.exp(-u/.73)*(.62*np.sin(2*pi*note*u)+.18*np.sin(2*pi*2.01*note*u)+.07*np.sin(2*pi*3.02*note*u))
        put(st,.034*z,pn)
    fade=env(t,[(0,0),(.12,1),(46.8,1),(47.62,.69),(48,0)])
    mix[:]=np.tanh(mix*fade[:,None]*1.6)
    mix[:]*=.845/max(np.abs(mix).max(),.001)
    mix[0]=0;mix[-1]=0
    p=Path(path);p.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(p),'wb') as w:
        w.setnchannels(2);w.setsampwidth(2);w.setframerate(RATE)
        w.writeframes(np.rint(mix*32767).astype('<i2').tobytes())
    print('48 kHz stereo,',N,'samples per channel',p)
if __name__=='__main__':sound(sys.argv[1] if len(sys.argv)>1 else 'Seoul 555.wav')
