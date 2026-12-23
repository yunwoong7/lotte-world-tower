"""Extend the documentary's locked 48 kHz PCM around a 32-second construction sequence."""
import hashlib
import json
from pathlib import Path
import tempfile
import wave

import numpy as np

from extended_sound import RATE, SPF, TAU, metal_contact, noise, passby, place, shape, stroke

ROOT = Path(__file__).resolve().parents[1]
BACKUP = ROOT/"build/craft-previous-release"
NAME = "Seoul 555 - Documentary.wav"
OUTPUT = ROOT/"build/rise-audio"/NAME
FIRST, LAST = 1585, 2352
PREFIX, OLD_END = 368,648
NEW_FRAMES = LAST-FIRST+1
PROGRAM = 1584-(OLD_END-PREFIX)+NEW_FRAMES


def read_pcm(path):
    with wave.open(str(path)) as f:
        if (f.getframerate(), f.getnchannels(), f.getsampwidth()) != (RATE,2,2):
            raise ValueError(f"Expected stereo 48 kHz 16-bit PCM in {path}")
        return np.frombuffer(f.readframes(f.getnframes()),"<i2").reshape(-1,2)


def sec(frame):
    return (frame-FIRST)/24


def env(t, *points):
    return shape(t,*[(sec(f),v) for f,v in points])


def rotor(bus, t, low, high, amp, pan, rng, level):
    frequency = low+(high-low)*level + .19*np.sin(t*4.8) + .11*np.cos(t*8.52)
    phase = np.cumsum(frequency*(TAU/RATE))
    vibration = np.sin(phase) + .27*np.sin(2*phase+.45) + .12*np.cos(4*phase+.65)
    winding = (.68+.16*np.cos(t*5.5+.3*np.sin(t*3.8)))*noise(len(t),78,440,rng)
    place(bus,0,amp*level*(vibration+.46*winding),pan)


def chapter():
    rng=np.random.default_rng(55520142015)
    t=np.arange(NEW_FRAMES*SPF,dtype=np.float64)/RATE
    s=np.zeros((len(t),2),dtype=np.float32)
    # Ground-level traffic falls away as the view moves into the core and over the deck.
    street=env(t,(1585,1),(1642,.94),(1677,.55),(1755,.35),(1902,.27),(2042,.24),(2200,.33),(2352,.38))
    height=env(t,(1585,.20),(1698,.35),(1769,.50),(1842,.57),(1992,.46),(2092,.44),(2204,.70),(2295,1),(2352,.83))
    for pan, q in ((-.88,.38),(.82,2.3)):
        gust=.76+.12*np.cos(t*.74+q)+.10*np.sin(t*1.84+q)
        traffic=noise(len(t),43,204,rng)+.24*noise(len(t),230,840,rng)
        place(s,0,.024*street*traffic+.028*height*gust*noise(len(t),75,1090,rng),pan)
    passby(s,.08,3.45,.038,-.65,rng)
    # Quiet open fifths continue the original score underneath the independent machine layers.
    harmony=env(t,(1585,.37),(1681,.56),(1844,.44),(1990,.63),(2120,.58),(2198,.71),(2283,.91),(2352,.62))
    for i,pitch in enumerate((55.,82.4069,110.,164.8138,220.)):
        phase=TAU*pitch*t+.15*np.sin(.49*t+i*.82)
        mod=.80+.17*np.sin(.41*t+i*.72)
        place(s,0,(.0065/(1+.37*i))*harmony*mod*(np.sin(phase)+.19*np.sin(2*phase+.71)),-.52+.23*i)
    # Hydraulic climbing strokes and alternating ratchet catches match the photographed positions.
    lift=env(t,(1585,0),(1659,0),(1683,.15),(1705,.68),(1743,.84),(1786,.70),(1803,.16),(1823,0),(2352,0))
    rotor(s,t,47.5,53.0,.030,-.29,rng,lift)
    for i,(jack,catch) in enumerate(zip((1684,1703,1722,1741,1760,1779),
                                        (1697,1716,1735,1754,1773,1792),strict=True)):
        stroke(s,sec(jack),.53,115+7*i,650+48*i,.033+.003*(i%3),-.37+i*.074,rng)
        metal_contact(s,sec(catch),174+(i*19)%44,.050+.004*(i%2),-.31+i*.073,.32+.035*(i%3),rng)
    metal_contact(s,sec(1798),274,.038,.13,.34,rng)
    metal_contact(s,sec(1809),111,.094,.15,.86,rng)
    # The hoist pitches up under strain and drops in level once the beam rests on its seats.
    winch=env(t,(1585,0),(1827,0),(1837,.74),(1855,.91),(1887,.67),(1931,.63),
                (1961,.41),(1966,.33),(1977,.13),(1991,0),(2352,0))
    rotor(s,t,61.2,69.0,.029,.32,rng,winch)
    cable=noise(len(t),610,1840,rng)*(.72+.22*np.sin(t*17+.56*np.sin(t*6.3)))
    place(s,0,.011*winch*cable,.47)
    for frame,hz,gain,pan,ring in ((1852,213,.048,.31,.56),(1931,247,.029,-.03,.48),
                                     (1961,193,.052,-.12,.54),(1966,93,.107,.03,1.04)):
        metal_contact(s,sec(frame),hz,gain,pan,ring,rng)
    stroke(s,sec(1977),.54,310,1280,.037,-.27,rng)
    # Deck corrugation, binding wire and the concrete hose occupy different depths and pitches.
    for f,duration,lo,hi,gain,pan in ((2011,.51,123,817,.041,-.49),(2025,.37,730,3100,.048,-.33),
               (2039,.43,510,2110,.036,-.19),(2054,.49,280,1500,.035,.23)):
        stroke(s,sec(f),duration,lo,hi,gain,pan,rng)
    for f,hz,gain,pan,ring in ((2023,136,.050,-.44,.56),(2033,282,.058,-.21,.39),(2050,241,.042,.19,.43)):
        metal_contact(s,sec(f),hz,gain,pan,ring,rng)
    pump=env(t,(1585,0),(2051,0),(2068,.16),(2087,.78),(2116,.94),(2153,.90),(2179,.69),(2198,.18),(2219,0),(2352,0))
    rotor(s,t,40.0,43.3,.035,.16,rng,pump)
    wet=env(t,(1585,0),(2075,0),(2088,.34),(2115,.94),(2135,1),(2160,.90),(2184,.41),(2192,0),(2352,0))
    flow=.79+.13*np.sin(t*14.5+.64*np.sin(t*3.2))+.06*np.cos(t*7.7)
    slurry=flow*(.057*noise(len(t),63,492,rng)+.015*noise(len(t),391,1440,rng))
    place(s,0,wet*slurry,-.22)
    # Distant deck work and broad city air lead back to the original 107F camera.
    metal_contact(s,sec(2221),111,.035,.51,.95,rng)
    stroke(s,sec(2270),.88,95,730,.022,-.52,rng)
    metal_contact(s,sec(2313),194,.024,-.38,.64,rng)
    return s


def build():
    previous=read_pcm(BACKUP/NAME)
    if len(previous)!=1584*SPF:
        raise ValueError("The baseline must be the locked 66-second mix")
    new=chapter()
    a,b=PREFIX*SPF,OLD_END*SPF
    # Only inside the inserted chapter, use real adjacent samples from the superseded
    # interval to keep musical phase, room tone and waveform slope across both cuts.
    for side,seconds in (("in",.46),("out",.57)):
        n=round(seconds*RATE)
        u=np.linspace(0,1,n,dtype=np.float32)[:,None]
        w=np.sin(np.pi*u/2)**2
        if side=="in":
            new[:n]=(previous[a:a+n].astype(np.float32)/32768)*(1-w)+new[:n]*w
        else:
            new[-n:]=new[-n:]*(1-w)+(previous[b-n:b].astype(np.float32)/32768)*w
    if np.abs(new).max()>=.96:
        raise ValueError("Clipping in the new chapter")
    fixed=np.rint(new*32768).astype("<i2")
    mix=np.concatenate((previous[:a],fixed,previous[b:]))
    if len(mix)!=PROGRAM*SPF or not np.array_equal(mix[:a],previous[:a]) or not np.array_equal(mix[-len(previous[b:]):],previous[b:]):
        raise ValueError("A locked sample or the chapter length changed")
    OUTPUT.parent.mkdir(exist_ok=True,parents=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT.parent) as temp:
        staged=Path(temp)/NAME
        with wave.open(str(staged),"wb") as dst:
            dst.setparams((2,2,RATE,0,"NONE","not compressed"))
            dst.writeframes(mix.tobytes())
        if not np.array_equal(mix,read_pcm(staged)):
            raise ValueError("PCM write verification failed")
        staged.replace(OUTPUT)
    sha=hashlib.sha256(OUTPUT.read_bytes()).hexdigest()
    audit={"program_frames":PROGRAM,"samples_per_channel":len(mix),"sample_rate":RATE,"sha256":sha,
           "unchanged_prefix_samples_per_channel":a,"unchanged_suffix_samples_per_channel":len(previous)-b,
           "chapter_peak_dbfs":round(float(20*np.log10(np.abs(new).max())),3),
           "chapter_rms_dbfs":round(float(20*np.log10(np.sqrt(np.mean(new*new)))),3)}
    (OUTPUT.parent/"mix.json").write_text(json.dumps(audit,indent=2)+"\n")
    print(json.dumps(audit))


if __name__=="__main__":
    build()
