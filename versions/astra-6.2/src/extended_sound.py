"""Mix the documentary's rebar macro, crown pullback and moving lakeshore epilogue.

Run python src/extended_sound.py from any directory, with NumPy installed.
"""
from pathlib import Path
import tempfile
import wave

import numpy as np

if __package__:
    from .edit import CODA_FRAMES, FPS, INSERTS, PROGRAM_FRAMES, SOURCE_FRAMES, program_frame
else:
    from edit import CODA_FRAMES, FPS, INSERTS, PROGRAM_FRAMES, SOURCE_FRAMES, program_frame


ROOT = Path(__file__).resolve().parents[1]
RATE = 48000
SPF = RATE // FPS
PAN = np.pi / 4
TAU = 2 * np.pi


def noise(n, low, high, rng):
    frequencies = np.fft.rfftfreq(n, 1 / RATE)
    frequencies[0] = .5
    gain = 1 / np.sqrt((1 + (low / frequencies) ** 6) * (1 + (frequencies / high) ** 8))
    gain[0] = 0
    signal = np.fft.irfft(np.fft.rfft(rng.standard_normal(n)) * gain, n)
    return (signal / np.sqrt(np.mean(signal * signal))).astype(np.float32)


def place(stereo, at, signal, pan):
    first = round(at * RATE)
    length = min(len(signal), len(stereo) - first)
    angle = (pan + 1) * PAN
    stereo[first:first + length] += signal[:length, None] * np.array((np.cos(angle), np.sin(angle)))


def shape(t, *points):
    x, y = zip(*points)
    return np.interp(t, x, y).astype(np.float32)


def stroke(stereo, at, duration, low, high, scale, pan, rng):
    t = np.arange(round(duration * RATE)) / RATE
    gesture = np.sin(np.pi * t / duration) ** .85
    grain = .52 + .37 * np.cos((13 + 7 * t) * t + .8) + .10 * np.sin(49 * t)
    place(stereo, at, scale * noise(len(t), low, high, rng) * gesture * grain, pan)


def passby(stereo, at, duration, scale, pan, rng):
    # One road vehicle approaches, passes the microphone axis and recedes.
    t = np.arange(round(duration * RATE)) / RATE
    phase = t / duration
    near = np.exp(-((phase - .53) / .25) ** 2) * np.sin(np.pi * phase) ** .8
    pitch = 47 + 6.5 * np.tanh((.51 - phase) * 5)
    vibration = np.sin(np.cumsum(TAU * pitch / RATE))
    tires = .61 * noise(len(t), 145, 760, rng) + .22 * noise(len(t), 480, 1400, rng)
    signal = scale * near * (tires + .29 * vibration)
    # Arrival and exit take different paths through the stereo field.
    place(stereo, at, signal * (1 - phase), pan)
    place(stereo, at, signal * phase, -pan * .73)


def metal_contact(stereo, at, pitch, level, pan, ring, rng):
    t = np.arange(round(RATE * ring)) / RATE
    attack = 1 - np.exp(-t / .0019)
    contact = noise(len(t), 720, 3950, rng) * np.exp(-t / .018) * .64
    for multiple, gain, decay in ((1, .76, .37), (2.37, .37, .23), (3.16, .27, .12), (5.71, .15, .08)):
        contact += gain * np.sin(TAU * pitch * multiple * t) * np.exp(-t / (decay * ring))
    signal = level * contact * attack * np.minimum(1, (ring - t) / .07)
    place(stereo, at, signal, pan)
    place(stereo, at + .073, signal * .13, -.44 * pan)
    place(stereo, at + .224, signal * .048, .66 * pan)


def foundation(frames, rng):
    t = np.arange(frames * SPF) / RATE
    bus = np.zeros((len(t), 2), dtype=np.float32)
    # At bar height the ties and ribbed steel are close; the pit and pump open up as the lens retreats.
    widen = shape(t, (0, .25), (1.6, .3), (4.9, .87), (7, 1))
    for pan, phase in ((-.78, .5), (.83, 2.8)):
        draft = .78 + .13 * np.sin(t * 1.15 + phase) + .09 * np.cos(t * 2.31 + phase)
        place(bus, 0, (.020 + .012 * widen) * draft * noise(len(t), 53, 660, rng), pan)
    pitch = 41.6 + .58 * np.sin(t * 2.6) + .19 * np.sin(t * 8.2)
    motor_phase = np.cumsum(TAU * pitch / RATE)
    uneven = .79 + .10 * np.sin(t * 6.17) + .09 * np.sin(t * 11.39 + 1.6)
    pump = uneven * (np.sin(motor_phase) + .29 * np.sin(2 * motor_phase + .3)
                     + .16 * np.sin(3 * motor_phase + .7))
    place(bus, 0, pump * (.024 + .019 * widen), .24)
    # A binding tool twists for 16 frames, opens through frame 23 and lifts clear by frame 38.
    stroke(bus, .085, .54, 620, 2640, .048, -.57, rng)
    metal_contact(bus, .42, 166, .036, -.54, .43, rng)
    metal_contact(bus, .74, 284, .078, -.51, .40, rng)
    stroke(bus, .98, .43, 500, 1810, .034, -.38, rng)
    stroke(bus, 2.13, .31, 500, 1880, .041, .03, rng)
    metal_contact(bus, 2.52, 192, .061, .15, .88, rng)
    # A muted formwork movement farther across the pit.
    stroke(bus, 4.10, .72, 75, 620, .044, .52, rng)
    metal_contact(bus, 5.07, 88, .048, .45, 1.0, rng)
    passby(bus, 2.0, 4.77, .027, -.55, rng)
    return bus


def crown(frames, rng):
    t = np.arange(frames * SPF) / RATE
    bus = np.zeros((len(t), 2), dtype=np.float32)
    # The open tube starts close to the lens. Its cavity tone gives way to free air over the crown.
    pullback = shape(t, (0, 0), (1.4, .08), (2.8, .34), (4.25, .73), (5.8, .96), (7, 1))
    for pan, phase in ((-.91, 1.1), (.84, 3.7)):
        air = .66 + .12 * np.sin(t * 1.22 + phase) + .15 * np.sin(t * 2.06 + phase)
        place(bus, 0, air * (.022 + .042 * pullback) * noise(len(t), 67, 1260, rng), pan)
    cavity = (.047 * noise(len(t), 157, 240, rng) + .022 * noise(len(t), 375, 510, rng))
    place(bus, 0, cavity * (1 - pullback) ** 1.4, -.37)
    metal_contact(bus, .38, 226, .055, -.41, 1.44, rng)
    stroke(bus, 1.26, .55, 380, 1270, .036, -.18, rng)
    metal_contact(bus, 2.36, 116, .065, .30, .93, rng)
    metal_contact(bus, 2.69, 137, .033, .34, .74, rng)
    bearing = shape(t, (0, 0), (1.9, .04), (3.38, .66), (4.16, .81), (5.2, .42), (7, .13))
    phase = np.cumsum(TAU * (55.4 + 1.8 * np.sin(t * .99)) / RATE)
    place(bus, 0, bearing * (.029 * np.sin(phase) + .013 * np.sin(phase * 3.05)
                              + .020 * noise(len(t), 130, 780, rng)), -.20)
    return bus


def construction_bed(source, rng):
    # At the existing cuts, vary the distance of the continuous ground-level site bed.
    t = np.arange(len(source)) / RATE
    sky = shape(t, (0,.58), (4,.55), (7,.21), (10,.70), (15,.58), (19,.72), (23,.49),
                (25,.17), (28,.48), (32,.35), (36,.08), (38,0), (48,0))
    for pan, phase in ((-.70,.4), (.91,2.9)):
        fluctuate = .72 + .17 * np.cos(t * .73 + phase) + .08 * np.sin(t * 1.9 + phase)
        place(source, 0, .021 * fluctuate * sky * noise(len(t), 61, 360, rng), pan)
    passby(source, .0, 3.8, .026, -.62, rng)
    passby(source, 9.6, 4.7, .035, .50, rng)
    passby(source, 18.6, 4.4, .029, -.57, rng)
    stroke(source, 13.4, .39, 98, 520, .026, -.45, rng)
    # High deck, viewed beside the ironworker. A gust catches workwear above the traffic.
    high_deck = shape(t, (0,0), (19.90,0), (20.31,.76), (21.47,.53), (22.83,1), (23.81,0), (48,0))
    place(source, 0, high_deck * .032 * noise(len(t), 88, 1330, rng), -.78)
    place(source, 0, high_deck * .023 * noise(len(t), 190, 1620, rng), .56)
    stroke(source, 20.98, .34, 290, 1740, .025, -.21, rng)
    metal_contact(source, 21.7, 107, .027, .51, .64, rng)
    stroke(source, 22.74, .50, 195, 1130, .024, .08, rng)
    stroke(source, 30.4, .52, 210, 1160, .027, -.29, rng)


def concrete_pour(mix):
    # Eight frames of pump prelap carry the camera across the cut. Coordinates below are
    # seconds relative to native frame 103, when the material first leaves the outlet.
    rng = np.random.default_rng(20110604555)
    prelap, visible, tail = 8 / FPS, 98 / FPS, 4 / FPS
    duration = prelap + visible + tail
    t = np.arange(round(RATE * duration)) / RATE - prelap
    motor_level = shape(t, (-prelap, 0), (-.16, .45), (0, .88), (.40, 1),
                        (1.10, .86), (1.53, .44), (visible, .50), (visible + tail, 0))
    phase = np.cumsum(TAU * (42.2 + .39 * np.sin(3.3 * t) + .20 * np.sin(8.25 * t)) / RATE)
    pump = motor_level * (.030 * np.sin(phase) + .010 * np.sin(2 * phase + .7)
                          + .022 * noise(len(t), 52, 240, rng))
    stream_level = shape(t, (-prelap, 0), (0, .03), (.08, .72), (.25, 1),
                         (1.04, .95), (1.47, .47), (visible - .08, .56), (visible, .50),
                         (visible + tail, 0))
    flow = .84 + .08 * np.sin(15.6 * t + .32 * np.sin(4.9 * t)) + .06 * np.sin(7.1 * t + 2)
    falling = flow * stream_level * (.030 * noise(len(t), 135, 740, rng) + .011 * noise(len(t), 500, 1600, rng))
    landing = (110 - 103) / FPS
    contact_level = shape(t, (-prelap, 0), (landing - .028, 0), (landing + .025, .81),
                          (landing + .13, 1), (1.13, .88), (1.60, .46),
                          (visible - .05, .58), (visible, .55), (visible + tail, 0))
    wet = flow * contact_level * (.057 * noise(len(t), 62, 340, rng) + .027 * noise(len(t), 205, 870, rng))
    at = (program_frame(103) - 1) / FPS - prelap
    place(mix, at, pump, -.21)
    place(mix, at, falling, -.34)
    place(mix, at, wet, -.04)
    place(mix, at + .056, .11 * wet, .28)


def match_edges(bed, before, after):
    # Reflected room tone gives sample-continuous joins without moving a picture-synced event.
    n = round(.085 * RATE)
    w = np.sin(np.linspace(0, np.pi / 2, n, dtype=np.float32))[:, None] ** 2
    bed[:n] = before[-n:][::-1] * (1 - w) + bed[:n] * w
    bed[-n:] = bed[-n:] * (1 - w) + after[:n][::-1] * w


def shoreline(frames, rng):
    # A single stereo perspective spans opening eve, the last flash and the moving lake epilogue.
    t = np.arange(frames * SPF) / RATE
    duration = len(t) / RATE
    bus = np.zeros((len(t), 2), dtype=np.float32)
    for pan, phase in ((-.90, .4), (.86, 2.7)):
        breeze = .68 + .13 * np.sin(t * .89 + phase) + .11 * np.sin(t * 1.76 + phase)
        place(bus, 0, .018 * breeze * noise(len(t), 65, 1100, rng), pan)
    for at, width, pan, gain in ((.35,.74,-.69,.016),(1.87,1.07,.43,.018),
                                 (4.01,.87,-.52,.016),(5.77,.96,.65,.017),
                                 (8.47,1.05,-.58,.020),(10.94,.80,.41,.026),
                                 (12.44,1.16,-.68,.025),(14.05,.86,.25,.015)):
        if at < duration:
            stroke(bus, at, width, 210, 1850, gain, pan, rng)
    passby(bus, .06, 5.4, .026, .53, rng)
    passby(bus, 7.25, 6.5, .028, -.67, rng)
    # The last reflection reaches the shore after the high, bright trails have subsided.
    last_reflection = shape(t, (0, 0), (8.8, 0), (10.6, .20), (11.4, .47), (12.2, .26),
                            (13.6, .07), (duration, 0))
    for pan in (-.73, .64):
        place(bus, 0, .064 * last_reflection * noise(len(t), 35, 205, rng), pan)
    taper = shape(t, (0, 0), (.86, .76), (2.2, 1), (duration - 2.40, 1),
                  (duration - .66, .46), (duration, 0))
    return bus * taper[:, None]


def build():
    with wave.open(str(ROOT / "Seoul 555.wav"), "rb") as src:
        if (src.getnchannels(), src.getsampwidth(), src.getframerate(), src.getnframes()) != (2, 2, RATE, SOURCE_FRAMES * SPF):
            raise ValueError("Expected the native 48-second stereo 48 kHz PCM mix")
        source = np.frombuffer(src.readframes(src.getnframes()), dtype="<i2").reshape(-1, 2).astype(np.float32) / 32768
    rng = np.random.default_rng(20170403555)
    construction_bed(source, rng)
    sections = []
    start = 0
    for (after_frame, _, frame_length), design in zip(INSERTS, (foundation, crown), strict=True):
        cut = after_frame * SPF
        new = design(frame_length, rng)
        match_edges(new, source[:cut], source[cut:])
        sections.extend([source[start:cut], new])
        start = cut
    sections.extend([source[start:], np.zeros((CODA_FRAMES * SPF, 2), dtype=np.float32)])
    mix = np.concatenate(sections)
    concrete_pour(mix)
    tail = shoreline(SOURCE_FRAMES - 883 + CODA_FRAMES, rng)
    mix[-len(tail):] += tail
    mix[-1] = 0
    if len(mix) != PROGRAM_FRAMES * SPF or np.max(np.abs(mix)) >= 1:
        raise ValueError("Unexpected mix length or level")
    dst = ROOT / "Seoul 555 - Documentary.wav"
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        staged = Path(temp) / dst.name
        with wave.open(str(staged), "wb") as out:
            out.setnchannels(2)
            out.setsampwidth(2)
            out.setframerate(RATE)
            out.writeframes(np.rint(mix * 32768).astype("<i2").tobytes())
        staged.replace(dst)
    print(f"{dst.name} | {len(mix) / RATE:g} s | {RATE} Hz stereo | {np.max(np.abs(mix)):.4f} peak")


if __name__ == "__main__":
    build()
