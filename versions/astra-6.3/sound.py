"""Stereo location bed and machinery automation. No dialogue or reused programme mix."""
from programme import *
import numpy as np, subprocess as sp, wave
S=48000
rng=np.random.default_rng(5552010)
n=91*S;pi=np.pi
def clock(d):return np.arange(round(d*S))/S
def norm(y):return y/max(.000001,np.mean(y*y)**.5)
def read(file):
    return np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',str(file),'-af','highpass=f=48,lowpass=f=14800','-ar',str(S),'-ac','2','-f','f32le','-']),'<f4').reshape(-1,2)
raw=read(stills/'Construction.ogg')
mix=np.zeros((n,2));t=clock(91)
def env(t,p):return np.interp(t,*zip(*p))
bed=env(t,[(0,0),(.56,.068),(3.9,.07),(5,.087),(9,.072),(13,.063),(14,.04),(17.8,.04),(19,.06),(21,.047),(22,.028),(24,.046),(32,.064),(37,.061),(38,.017),(43,.021),(44,.042),(48,.029),(51,.021),(54,.022),(55,.056),(58,.014),(61,.015),(66,.021),(69,.037),(70,.012),(74,.011),(78,.008),(83,0)])
mix+=norm(raw[13*S:104*S])*bed[:,None]
def put(a,y,p=0):
    i=round(a*S);m=min(n-i,len(y))
    if m<1:return
    pan=p if np.isscalar(p) else p[:m]
    mix[i:i+m,0]+=np.sqrt((1-pan)*.5)*y[:m]
    mix[i:i+m,1]+=np.sqrt((1+pan)*.5)*y[:m]
def noise(d,l):
    m=round(d*S);w=rng.normal(size=m);x=w.cumsum()
    return norm(x-np.roll(x,l))
def air(a,d,level,k,p):
    u=clock(d)
    put(a,noise(d,k)*level*np.sin(pi*u/d)**1.6,p)
def motor(a,d,base,v,pan,fade):
    u=clock(d);rpm=base*(1+.16*np.sin(2*pi*1.13*u)+.023*np.sin(2*pi*13.2*u)+.31*np.sin(pi*u/d))
    phase=rpm.cumsum()*2*pi/S
    y=sum(np.sin(k*phase+1.2*k)/k**1.16 for k in [1,2,3,4,5,6,9,13,17])
    y+=.31*noise(d,52)+.14*noise(d,4)
    put(a,y*v*env(u,fade),np.linspace(pan[0],pan[1],len(u)))
def impact(a,amp,p):
    u=clock(1.52)
    y=sum(np.sin(2*pi*f*u)*np.exp(-u*(4+i*2))*.77**i for i,f in enumerate((93,178,411,911,1502,2623,4881)))
    put(a,amp*(y+.92*noise(1.52,6)*np.exp(-34*u))*np.minimum(1,550*u),p)
def blast(a,amp,p):
    u=clock(2.58)
    w=noise(2.58,391)*.84+noise(2.58,39)*.28+noise(2.58,3)*.12
    put(a,w*amp*np.exp(-3.16*u)*np.minimum(1,129*u),p)
    for j in range(32):
        u=clock(.086)
        put(a+.16+1.31*rng.random(),noise(.086,4)*amp*.17*np.exp(-u*76),rng.uniform(-.84,.84))
for a in range(0,86,6):
    air(a,11,.018 if a<34 else .034,473,-.74);air(a+1,10,.012,91,.77)
motor(0,9.3,48,.071,(-.62,.19),[(0,0),(1,.47),(3.81,.66),(4.16,1),(6.7,1),(9.3,0)])
for a in (4.25,6.58,8.57,28.3,29.5,31.2,44.36,47.15,67.11):
    air(a,1.29,.052,10,.33)
motor(8.18,5.32,72,.093,(-.83,.94),[(0,0),(.65,.3),(2.51,1.2),(4.56,.36),(5.32,0)])
for a in np.arange(1.55,4.1,.96):
    u=clock(.41);put(a,.029*np.sin(2*pi*1101*u)*env(u,[(0,0),(.023,1),(.38,1),(.41,0)]),.52)
for a in np.arange(13.02,18.12,.23):
    air(a,.43,.055,29,.24)
    air(a+.065,.34,.024,5,-.34)
for a in [4.93,7.82,10.25,18.26,24.37,26.47,28.63,31.68,32.43,35.29,36.36,36.52,42.12,44.38,47.49,47.61,55,57.13,63.27,66.4,69.62,71]:
    impact(a,.128 if a in [36.36,47.49,69.62] else .046,rng.uniform(-.7,.7))
# Restrained sustained tones appear as the camera rises from the deck.
for j,ch in enumerate([(38,45,50),(34,41,48),(36,43,50),(38,45,53),(31,43,46),(34,41,53),(36,43,52),(38,45,52),(41,48,53),(36,43,52),(38,45,50),(38,50,57)]):
    for k,note in enumerate(ch):
        u=clock(10.5);f=440*2**((note-69)/12)
        ph=2*pi*f*(u+.00076*np.sin(1.81*u))
        w=np.sin(ph)+.41*np.sin(2*ph)+.19*np.sin(3*ph)+.082*np.sin(7*ph)
        put(19.6+j*5.6+k*.163,.022*w*np.sin(pi*u/10.5)**1.47,(k-1)*.55)
for a,p in [(85.17,.33),(85.91,-.33),(86.76,.11),(87.55,.43),(88.19,-.41),(88.87,-.16),(89.36,.24),(89.66,.07)]:blast(a,.174,p)
mix*=np.clip((91-t)/2.2,0,1)[:,None]
mix=np.tanh(mix*1.29)*.84
with wave.open(str(film/'Jamsil.wav'),'wb') as out:
    out.setparams((2,2,S,n,'NONE',''));out.writeframes((mix*32767).astype('<i2').tobytes())
