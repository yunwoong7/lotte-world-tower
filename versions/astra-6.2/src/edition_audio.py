"""Prepare the 104-second, eight-frame edition and its three new sound sequences."""
import hashlib
import json
from pathlib import Path
import tempfile
import wave

import numpy as np

from extended_sound import RATE, SPF, TAU, metal_contact, noise, place, shape, stroke
from rise_audio import NAME, read_pcm

ROOT=Path(__file__).resolve().parents[1]
BACKUP=ROOT/"build/rise-previous-release"
OUTPUT=ROOT/"build/edition-audio"/NAME
FRAMES=2504
# Exclusive ending frames, one-based, in the locked 2072-frame program.
CUTS=(788,1284,1614)
INSERT_FRAMES=144


def make_insert(section,rng):
    t=np.arange(INSERT_FRAMES*SPF,dtype=np.float64)/RATE
    bus=np.zeros((len(t),2),np.float32)
    # Each microphone position retains the wind while close work occupies a discrete stereo position.
    for side,phase in ((-.83,.4),(.85,2.1)):
        band=((55,430),(76,1080),(88,1240))[section]
        breath=.74+.15*np.cos(t*.82+phase)+.11*np.cos(t*1.39+phase)
        place(bus,0,(.023,.034,.025)[section]*breath*noise(len(t),*band,rng),side)
    harmony=shape(t,(0,.30),(.6,.80),(3.5,1),(5.7,.72),(6,.38))
    for i,pitch in enumerate((55.,82.4069,110.,164.8138,220.)):
        phase=TAU*pitch*t+.14*np.sin(t*.52+i*1.6)
        presence=(.0055,.0067,.0110)[section]*harmony/(1+.43*i)
        place(bus,0,presence*(np.sin(phase)+.15*np.sin(2*phase+.28)),-.47+i*.23)
    if section==0:
        # The supported driver approaches (2366), seats (2402), turns (2405–2444)
        # and pulls free of the nut (2451–2467). Let the clamped steel damp the releases.
        stroke(bus,(2366-2353)/24,.58,197,1010,.024,-.43,rng)
        metal_contact(bus,(2402-2353)/24,184,.053,-.25,.43,rng)
        powered=shape(t,(0,0),(2.16,0),(2.33,.50),(2.76,.86),(3.38,.74),(3.72,.32),(3.83,0),(6,0))
        rotation=.73+.12*np.sin(t*49.2)+.15*np.sin(t*73.4+.52*np.sin(t*7.6))
        place(bus,0,powered*rotation*(.032*noise(len(t),165,1100,rng)+.009*np.sin(TAU*83.1*t)),-.1)
        metal_contact(bus,(2444-2353)/24,136,.054,.01,.45,rng)
        stroke(bus,(2451-2353)/24,.51,316,1260,.028,.12,rng)
        metal_contact(bus,(2467-2353)/24,262,.026,.16,.26,rng)
    elif section==1:
        # At the hollow steel node, a grazing resonance shifts as the lens moves inside.
        cavity=shape(t,(0,.18),(.77,.46),(1.8,.92),(3.1,1),(4.40,.63),(5.77,.13),(6,.10))
        place(bus,0,cavity*(.035*noise(len(t),154,212,rng)+.017*noise(len(t),332,492,rng)),.14)
        place(bus,0,cavity*.008*np.sin(TAU*87.2*t+.15*np.sin(t*1.4)),-.32)
        stroke(bus,1.69,.49,222,940,.021,-.33,rng)
        stroke(bus,2.94,.31,557,1470,.023,.11,rng)
        stroke(bus,4.22,.53,175,690,.017,.38,rng)
    else:
        # The panel has already been seated. A socket applies its last torque,
        # then releases. Passing the glazing leaves the near hardware behind.
        stroke(bus,(2646-2641)/24,.67,225,1090,.032,-.31,rng)
        metal_contact(bus,(2665-2641)/24,202,.056,-.25,.38,rng)
        stroke(bus,(2669-2641)/24,.40,470,1510,.027,-.21,rng)
        metal_contact(bus,(2675-2641)/24,315,.031,-.17,.25,rng)
        outside=shape(t,(0,0),(1.38,.02),(2.87,.41),(4.35,.94),(6,.93))
        for pan in (-.77,.72):
            place(bus,0,outside*.015*noise(len(t),95,1080,rng),pan)
    return bus


def build():
    prev=read_pcm(BACKUP/NAME)
    if len(prev)!=2072*SPF:raise ValueError("The unchanged master must be 2072 frames")
    rng=np.random.default_rng(201704032504)
    pieces=[]
    start=0
    for i,cut in enumerate(CUTS):
        c=cut*SPF
        pieces.append(prev[start:c])
        b=make_insert(i,rng)
        # The added piece reflects adjacent real ambience around each cut. Blending is confined
        # to the insert, so every sample of the approved 2072-frame mix is preserved.
        for incoming,duration in ((True,.30),(False,.36)):
            n=round(duration*RATE)
            w=np.sin(np.linspace(0,np.pi/2,n,dtype=np.float32))[:,None]**2
            if incoming: b[:n]=(prev[c-n:c][::-1].astype(np.float32)/32768)*(1-w)+b[:n]*w
            else: b[-n:]=b[-n:]*(1-w)+(prev[c:c+n][::-1].astype(np.float32)/32768)*w
        if np.abs(b).max()>.95:raise ValueError("Clipped camera insert")
        pieces.append(np.rint(32768*b).astype("<i2"))
        start=c
    pieces.append(prev[start:])
    mixed=np.concatenate(pieces)
    if len(mixed)!=FRAMES*SPF:raise ValueError("Incorrect final sample count")
    boundaries=(0,*CUTS,2072)
    locks=[]
    for i,(a,b) in enumerate(zip(boundaries,boundaries[1:])):
        pos=(a+i*INSERT_FRAMES)*SPF
        lock=mixed[pos:pos+(b-a)*SPF]
        if not np.array_equal(lock,prev[a*SPF:b*SPF]):raise ValueError("Original PCM changed")
        locks.append({"original_program_frames":[a+1,b],"edition_program_frames":[a+1+i*INSERT_FRAMES,b+i*INSERT_FRAMES],
                      "pcm_sha256":hashlib.sha256(lock.tobytes()).hexdigest()})
    OUTPUT.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUTPUT.parent) as tmp:
        work=Path(tmp)/NAME
        with wave.open(str(work),"wb") as w:
            w.setparams((2,2,RATE,0,"NONE","not compressed"))
            w.writeframes(mixed.tobytes())
        if not np.array_equal(read_pcm(work),mixed):raise ValueError("Unable to verify PCM")
        work.replace(OUTPUT)
    result={"program_frames":FRAMES,"samples_per_channel":len(mixed),"sample_rate":RATE,
            "sha256":hashlib.sha256(OUTPUT.read_bytes()).hexdigest(),"locked_sections":locks}
    (OUTPUT.parent/"mix.json").write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result))


if __name__=="__main__":
    build()
