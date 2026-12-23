"""소리. 녹음도 기존 음원도 쓰지 않고 파이썬으로 처음부터 합성한다.

모든 컷이 초 단위로 끊기므로 60 bpm이면 컷마다 박자에 떨어진다. 망치·펌프·렌치 같은 현장 소리가 타악기 노릇을 하고,
피아노와 현은 그 위에 얇게 얹힌다. 불꽃 소리는 카메라가 탑에서 620 m 떨어져 있으므로 빛보다 1.8초쯤 늦게 도착한다.

    python score.py "film/한 층씩.wav"      (numpy, scipy 필요. --stems를 붙이면 현장음, 곡, 불꽃을 따로도 쓴다)
"""
import math, sys
from pathlib import Path
import numpy as np
from cut import END as PICTURE, SHOTS
from scipy import signal
from scipy.io import wavfile

SR, END = 48000, 106.0; N = int(SR * END); rng = np.random.default_rng(20170403)
GAIN = 1.6                                                                                    # 마지막 음량 맞춤 (dB)
CUT = {**{k: t for k, _, t, _ in SHOTS}, "end": PICTURE}


# ── 연장 ─────────────────────────────────────────────────────────────────
def tt(d): return np.arange(int(SR * d)) / SR
def _f(x, k, f, o): return signal.sosfilt(signal.butter(o, f, k, fs=SR, output="sos"), x, axis=-1)
def lp(x, f, o=2): return _f(x, "low", f, o)
def hp(x, f, o=2): return _f(x, "high", f, o)
def bp(x, a, b, o=2): return _f(x, "band", (a, b), o)


def noise(d, slope=0.0, ch=2):
    """slope: 옥타브마다 dB (0 흰, −3 분홍, −6 갈색)."""
    n = int(SR * d); X = np.fft.rfft(rng.standard_normal((ch, n))); f = np.maximum(np.fft.rfftfreq(n, 1 / SR), 18.0); y = np.fft.irfft(X * (f / 1000) ** (slope / 6.02), n); y /= y.std(); return y if ch > 1 else y[0]


def curve(d, *p): return np.interp(tt(d), [a for a, _ in p], [b for _, b in p])


def slow(d, rate, a=0.0, b=1.0):
    """느리게 흔들리는 무작위 곡선."""
    k = int(d * rate) + 5; q = rng.random(k); x = tt(d) * rate + 1; i = x.astype(int); u = x - i; u = u * u * (3 - 2 * u); return a + (b - a) * (q[i] * (1 - u) + q[i + 1] * u)


def fade(x, a=.05, b=.05):
    n = x.shape[-1]; e = np.ones(n); i, j = min(int(a * SR), n), min(int(b * SR), n)
    if i: e[:i] *= np.sin(np.linspace(0, np.pi / 2, i)) ** 2
    if j: e[-j:] *= np.cos(np.linspace(0, np.pi / 2, j)) ** 2
    return x * e


class Bus:
    def __init__(s): s.x = np.zeros((2, N))
    def put(s, x, t, g=1.0, pan=0.0):
        x = np.atleast_2d(x)
        if len(x) == 1: a = (pan + 1) * math.pi / 4; x = np.vstack([x[0] * math.cos(a), x[0] * math.sin(a)]) * 1.414
        i = int(round(t * SR)); k = max(-i, 0); j = min(i + x.shape[1], N)
        if j > max(i, 0): s.x[:, max(i, 0):j] += g * x[:, k:j - i]
        return s


def hall(rt=3.4, pre=.018, dark=.55, seed=1):
    """대역마다 잦아드는 시간이 다른 잔향."""
    r = np.random.default_rng(seed); n = int(SR * rt * 1.35); t = np.arange(n) / SR; o = np.zeros((2, n)); w = r.standard_normal((2, n))
    for a, b, k in ((60, 180, 1.05), (180, 420, 1.12), (420, 1000, 1.0), (1000, 2200, .82), (2200, 4800, dark), (4800, 11000, dark * .5)): o += bp(w, a, b, 2) * np.exp(-6.91 * t / (rt * k)) * (1 if a < 2000 else .8)
    o *= np.clip(t / .05, 0, 1) ** .5; o = np.pad(o, ((0, 0), (int(pre * SR), 0))); return o / np.sqrt((o ** 2).sum(1, keepdims=True))


def rev(x, ir): return signal.fftconvolve(x, ir, axes=-1)[:, :x.shape[1]]


# ── 악기 ─────────────────────────────────────────────────────────────────
_pn = {}
def piano(m, v=.5, d=7.0):
    """펠트를 덧댄 피아노: 비조화 부분음, 세 줄의 맥놀이, 해머와 건반의 둔한 소리."""
    key = (m, round(v, 1))
    if key not in _pn:
        r = np.random.default_rng(m * 7); f = 440 * 2 ** ((m - 69) / 12); t = tt(d); y = np.zeros((2, len(t))); B = 3.2e-4 * 2 ** ((m - 60) / 14)
        for k in range(1, min(int(7000 / f), 26) + 1):
            fk = f * k * math.sqrt(1 + B * k * k); a = abs(math.sin(math.pi * k * .118)) / k ** .9 * math.exp(-fk / (620 + 2300 * v)); tau = 5.2 * (262 / f) ** .5 / (1 + .10 * k + (fk / 2600) ** 1.4)
            if a < 2e-4: continue
            e = .62 * np.exp(-t / (tau * .22)) + .38 * np.exp(-t / tau)
            for c, s in ((-.55, .5), (.1, 1.0), (.62, .5)): p = r.random() * 6.28; q = r.uniform(-.35, .35); w = np.sin(2 * np.pi * fk * (1 + c * 5.78e-4 * (1 + .3 * r.random())) * t + p) * e * a * s; y += np.vstack([w * (1 - q), w * (1 + q)])
        h = lp(noise(.12, -3, 1), 500 + 900 * v) * np.exp(-tt(.12) / .014) * .10 * (1 + v); y[:, :len(h)] += h; y *= np.clip(t / (.0045 - .002 * v), 0, 1); _pn[key] = fade(y, 0, .8) / np.abs(y).max()
    return _pn[key] * v


def saw(f, p0):
    ph = (np.cumsum(f) / SR + p0) % 1.0; dt = f / SR; y = 2 * ph - 1; a = ph < dt; q = ph[a] / dt[a]; y[a] -= q + q - q * q - 1; b = ph > 1 - dt; q = (ph[b] - 1) / dt[b]; y[b] -= q * q + q + q + 1; return y


def strings(notes, d, v=.5, att=.9, rel=1.4, bright=.45, players=6, vib=.0022, swell=None, solo=False):
    """여러 연주자의 활: 조금씩 어긋난 음정과 떨림, 울림통, 활이 줄에 스치는 소리."""
    n = int(SR * (d + rel)); t = np.arange(n) / SR; o = np.zeros((2, n)); e = np.clip(t / att, 0, 1); e = e * e * (3 - 2 * e) * np.clip((d + rel - t) / rel, 0, 1) ** 1.6
    if swell is not None: e = e * np.interp(t, [a for a, _ in swell], [b for _, b in swell])
    for m in notes:
        f = 440 * 2 ** ((m - 69) / 12)
        for k in range(players):
            r = rng.random(6); fv = 4.7 + 1.1 * r[0]; w = 1 + (r[1] - .5) * (.0016 if solo else .0052) + vib * np.sin(2 * np.pi * fv * t + r[2] * 6.28) * np.clip((t - .25) / .7, 0, 1) + .0009 * np.sin(2 * np.pi * (.3 + r[3]) * t + r[4] * 6.28); x = saw(f * w, r[5]) * (1 + .10 * np.sin(2 * np.pi * (.5 + r[0]) * t + r[1] * 9)); a = (r[2] * 1.7 - .85) * math.pi / 4 + math.pi / 4; o += np.vstack([x * math.cos(a), x * math.sin(a)])
    c = 500 + 3300 * bright; o = lp(o, c, 2); y = o * .55
    for fc, q, g in ((285, 3.0, .55), (460, 4.0, .50), (780, 4.0, .34), (1350, 3.5, .26), (2500, 3.0, .16)): b, a = signal.iirpeak(fc, q, fs=SR); y += g * signal.lfilter(b, a, o, axis=-1)
    y += bp(noise(n / SR + 1e-6, -2)[:, :n], 1800, 5200, 1) * .022 * np.sqrt(len(notes) * players) * (bright + .3); return hp(y, 55) * e * v / math.sqrt(len(notes) * players)


def drone(ms, d, v=.5, a=1.5, r=1.5):
    t = tt(d); y = np.zeros((2, len(t)))
    for m in ms:
        f = 440 * 2 ** ((m - 69) / 12)
        for k, g in ((1, 1.0), (2, .34), (3, .12), (4, .05)):
            for c in (-.3, .33): p, q = rng.random(2); y += np.vstack([np.sin(2 * np.pi * (f * k + c * .5) * t + p * 6.28), np.sin(2 * np.pi * (f * k + c * .5) * t + q * 6.28)]) * g
    return fade(np.tanh(y * .3) * slow(d, .4, .75, 1.0), a, r) * v


def boom(v=1.0, f=46, d=1.6):
    t = tt(d); p = np.cumsum(f + 75 * np.exp(-t / .028)) / SR; return (np.sin(2 * np.pi * p) * np.exp(-t / .38) + lp(noise(d, 0, 1), 380) * np.exp(-t / .05) * .5) * np.clip(t / .002, 0, 1) * v


# ── 현장 ─────────────────────────────────────────────────────────────────
MODE = dict(bar=(1, 2.756, 5.404, 8.933, 13.34), plate=(1, 1.52, 2.03, 2.71, 3.38, 4.12, 5.25, 6.6), pipe=(1, 2.68, 5.12, 8.05, 11.4), beam=(1, 1.34, 2.09, 2.92, 4.3, 5.9, 8.2))


def strike(f, kind="bar", d=.8, hard=.6, v=1.0):
    """쇠를 때리는 소리. f: 가장 낮은 떨림(Hz), d: 울림이 남는 시간."""
    t = tt(min(d * 4, 5)); y = np.zeros(len(t))
    for k, m in enumerate(MODE[kind]):
        fk = f * m * rng.uniform(.99, 1.01)
        if fk < 15000: y += rng.uniform(.5, 1) * (hard ** (k * .55)) * np.exp(-t / (d / (1 + .55 * k))) * np.sin(2 * np.pi * fk * t + rng.random() * 6.28)
    c = hp(noise(.03, 0, 1), 1200) * np.exp(-tt(.03) / .0028) * hard; y[:len(c)] += c * .9; return y / 2.2 * v


def knock(f=230, v=1.0, d=.055):
    """나무나 거푸집을 두드리는 둔한 소리."""
    t = tt(.4); y = sum(g * np.exp(-t / (d / (1 + .5 * i))) * np.sin(2 * np.pi * f * m * rng.uniform(.97, 1.03) * t) for i, (m, g) in enumerate(((1, 1), (1.63, .7), (2.4, .5), (3.7, .3)))); return (y + lp(noise(.4, 0, 1), 2400) * np.exp(-t / .006) * .9) * .5 * v


def wind(d, v=1.0, body=1.0, air=1.0, rate=.45, whistle=0.0):
    b = noise(d, -3); o = np.zeros_like(b)
    for c in np.geomspace(120, 4200, 9): o += bp(b, c * .68, c * 1.45, 1) * slow(d, rate, .05, 1.0) ** 1.7 * (body if c < 400 else air) * (300 / max(c, 170)) ** .5
    for f in (418, 631, 902, 1270) if whistle else (): g = slow(d, .8, -.6, 1.0); o += bp(b, f * .985, f * 1.015, 1) * np.clip(g, 0, 1) ** 2 * whistle * 3.2
    return o * v * .5


def city(d, v=1.0, hiss=1.0):
    """먼 도로의 웅웅거림."""
    x = noise(d, -5); o = lp(x, 260) * slow(d, .3, .7, 1.0) + bp(noise(d, -3), 260, 1300, 1) * slow(d, .5, .25, .7) * .55 * hiss; return o * v * .5


def diesel(d, rpm=1150, v=1.0, load=.5, cyl=6):
    n = int(SR * d); f = rpm / 60 * cyl / 2 * (1 + .012 * (slow(d, 3) - .5) + .02 * (slow(d, .5) - .5)); p = np.cumsum(f) / SR; k = p.astype(int) % cyl; amp = rng.uniform(.75, 1.15, cyl)[k]; u = p % 1.0; x = amp * np.exp(-u * (7 - 3 * load)) * np.sin(2 * np.pi * u * 2.6); x = np.tanh(x * (1.5 + 2 * load)); w = noise(d, -3, 1); x = lp(x, 420) + bp(x, 420, 1500) * (.35 + .4 * load) + bp(w, 300, 2600, 1) * .10 * (.4 + np.exp(-u * 5)); return hp(x, 38) * v


def beeper(d, v=1.0, f=1245, period=1.0, off=0.0):
    t = tt(d); on = ((t - off) % period) < period * .46; e = lp(on.astype(float), 90); return (np.sin(2 * np.pi * f * t) + .3 * np.sin(2 * np.pi * f * 2 * t) + .12 * np.sin(2 * np.pi * f * 3 * t)) * e * v


def grains(d, rate, lo, hi, ln=(.008, .05), v=1.0, ch=2):
    """잘게 튀는 소리의 무리: 흙탕물, 자갈, 불티."""
    n = int(SR * d); o = np.zeros((ch, n)); r = np.asarray(rate) if np.ndim(rate) else np.full(n, rate); k = rng.poisson(r.mean() * d); c = np.cumsum(r); i = np.searchsorted(c, rng.random(k) * c[-1]); bank = [bp(noise(.12, 0, 1), f / 1.35, f * 1.35, 1) for f in np.geomspace(lo, hi, 14)]
    for a in i:
        L = int(rng.uniform(*ln) * SR); L = min(L, n - a, 5700); b = bank[rng.integers(14)][:L] * np.exp(-np.arange(L) / (L * .3)) * rng.uniform(.2, 1) ** 2; q = rng.random()
        if ch == 2: o[0, a:a + L] += b * (1 - .8 * q); o[1, a:a + L] += b * (.2 + .8 * q)
        else: o[0, a:a + L] += b
    return o * v


def pump(d, T=1.0, v=1.0, off=0.0):
    """콘크리트 펌프: 피스톤이 바뀔 때마다 밸브가 덜컥하고, 관을 따라 콘크리트가 밀려간다."""
    B = np.zeros(int(SR * d) + SR)
    for t0 in np.arange(off, d, T):
        i = int(t0 * SR); c = strike(92, "beam", .10, .5) * .9 + 0; B[i:i + len(c)] += c[:len(B) - i]; h = bp(noise(.22, 0, 1), 900, 4200, 1) * np.exp(-tt(.22) / .05) * .16; j = i + int(.07 * SR); B[j:j + len(h)] += h[:max(len(B) - j, 0)]; k = knock(74, .9, .10); B[i:i + len(k)] += k[:len(B) - i]
    B = B[:int(SR * d)]; t = tt(d); s = np.abs(np.sin(np.pi * (t - off) / T)) ** .6; return (B + lp(noise(d, -4, 1), 420) * s * .42) * v


def poker(d, on, v=1.0):
    """봉 진동기: 콘크리트에 넣으면 소리가 묵직하게 잠긴다."""
    t = tt(d); f = 196 * (1 - .06 * on) * (1 + .01 * (slow(d, 6) - .5)); x = saw(f, 0) * (1 + .25 * np.sin(2 * np.pi * 13 * t)); a, b = bp(x, 180, 1900, 1), lp(x, 420); return (a * (1 - on) * .55 + b * on * 1.1 + bp(noise(d, -2, 1), 200, 1200, 1) * .12) * v


def motor(d, f, v=1.0, gear=15.7, lo=.5):
    """전동 모터: f는 시간에 따른 돌림 수(Hz)."""
    p = np.cumsum(np.broadcast_to(f, int(SR * d))) / SR; x = np.sin(2 * np.pi * p) * lo + .5 * np.sin(4 * np.pi * p + 1) + .32 * np.sin(6 * np.pi * p) + .20 * np.sin(2 * np.pi * p * gear) * (1 + .4 * np.sin(2 * np.pi * p / 3)) + .10 * np.sin(2 * np.pi * p * gear * 2.01); return np.tanh(x * 1.3) * v


def arc(t, seed=2):
    """gear.arc와 같은 식. 화면의 불빛과 소리가 함께 떨린다."""
    r = np.random.default_rng(int(t * 48) * 7 + seed).random(3); on = 0.0 if math.sin(t * 1.9 + seed) > .93 else 1.0; return on * (.55 + .45 * r[0]) * (1.0 if r[1] > .06 else .15)


def weld(d, off=.35, v=1.0):
    n = int(SR * d); k = np.arange(0, d + .03, 1 / 48); a = np.interp(tt(d), k, [arc(q + off) for q in k]); t = tt(d); z = (rng.random((2, n)) < 700 * a / SR) * rng.standard_normal((2, n)) * 9 + (rng.random((1, n)) < 260 * a / SR) * rng.standard_normal((1, n)) * 14; c = bp(z, 900, 8500, 1); h = bp(noise(d, 0), 1500, 7000, 1) * .20 * a; b = lp(np.abs(np.sin(2 * np.pi * 60 * t)) ** .4 - .7, 1400) * a * .5; return (c + h + b) * v


VOW = np.array([(730, 1100, 2450), (300, 2200, 2950), (430, 1000, 2350), (330, 900, 2250), (520, 1750, 2500), (560, 1300, 2450)])


def radio(d, seed=0, v=1.0, f0=128):
    """무전기 너머의 웅얼거림: 말뜻은 없고 말의 가락만 있다. 앞뒤로 잡음이 열리고 닫힌다."""
    r = np.random.default_rng(seed); t = tt(d); n = len(t); S = [.10]
    while S[-1] < d - .22: S.append(S[-1] + r.uniform(.11, .24) + (r.random() < .12) * r.uniform(.12, .25))
    S = np.array(S); K = VOW[r.integers(0, 6, len(S))] * r.uniform(.94, 1.06, (len(S), 1)); F = np.stack([np.interp(t, S, K[:, i]) for i in range(3)]); p = f0 * (1.18 - .28 * t / d) * (1 + .05 * np.sin(2 * np.pi * 2.1 * t + r.random() * 6) + .03 * slow(d, 7)); ph = np.cumsum(p) / SR; e = np.zeros(n)
    for a, b in zip(S[:-1], S[1:]): u = (t - a) / min(b - a, .22); e = np.maximum(e, np.where((u > 0) & (u < 1), np.sin(np.pi * np.clip(u, 0, 1)) ** .55, 0))
    x = np.zeros(n)
    for k in range(2, 22): f = k * p; g = sum(w / (1 + ((f - F[i]) / b) ** 2) for i, (w, b) in enumerate(((1, 90), (.6, 120), (.35, 170)))); x += g * np.sin(2 * np.pi * k * ph)
    c = np.zeros(n)
    for a in S[r.random(len(S)) < .5]: i = int(a * SR); L = max(min(int(.045 * SR), n - i), 0); c[i:i + L] += r.standard_normal(L) * np.hanning(L) * .8
    y = bp(np.tanh((x * e + c) * 1.6), 480, 2600, 3) + bp(r.standard_normal(n), 700, 3000, 1) * .07; q = np.ones(n); L = int(.05 * SR); q[:L] = 2.4; q[-int(.09 * SR):] = 2.8; y = y + bp(r.standard_normal(n), 900, 3600, 1) * .16 * (q - 1); return fade(np.tanh(y * 1.4), .004, .012) * v


def bird(kind, v=1.0):
    if kind == 0: S = [(rng.uniform(3300, 4100), rng.uniform(2500, 3100), rng.uniform(.05, .09), rng.uniform(.10, .2)) for _ in range(rng.integers(3, 8))]        # 참새
    else: S = [(rng.uniform(2300, 2700), rng.uniform(3000, 3500), rng.uniform(.14, .24), rng.uniform(.10, .2)) for _ in range(rng.integers(2, 4))]              # 직박구리
    o = []
    for a, b, d, g in S: t = tt(d); u = t / d; f = a + (b - a) * u ** (.6 if kind else 1.5) + 180 * np.sin(2 * np.pi * (34 if kind else 60) * t); p = 2 * np.pi * np.cumsum(f) / SR; o += [(np.sin(p) + .22 * np.sin(2 * p) * (kind == 0)) * np.sin(np.pi * u) ** .7, np.zeros(int(g * SR))]
    return np.concatenate(o) * v


def step(v=1.0, metal=.5): return knock(rng.uniform(80, 110), .8 * v, .05) + np.pad(strike(rng.uniform(260, 420), "plate", .09, .35, metal * .5 * v), (0, SR))[:int(SR * .4)]


def squeak(d, a, b, v=1.0):
    """고무 개스킷이 유리틀에 눌리며 내는 소리."""
    t = tt(d); f = a + (b - a) * (t / d) ** 1.4 + 26 * np.sin(2 * np.pi * 19 * t); y = saw(f * 1.0, 0); return fade(bp(y, a * .9, b * 3.2, 1) * slow(d, 30, .2, 1) ** 1.5, .03, .06) * v


# ── 불꽃 ─────────────────────────────────────────────────────────────────
def shell(size, dist, seed):
    """멀리서 듣는 폭발 하나: 첫 파열음, 낮은 울림, 건물과 물에 부딪혀 돌아오는 소리."""
    r = np.random.default_rng(seed); d = 3.6; t = tt(d); far = 620 / dist; w = r.standard_normal(len(t)); c = lp(w, 2600 * far) * (np.exp(-t / .016) * 1.0 + .42 * np.exp(-t / .13)); p = np.cumsum(38 + 60 * np.exp(-t / .03)) / SR; y = (c * 1.1 + np.sin(2 * np.pi * p) * np.exp(-t / (.16 + .16 * size)) * 1.25 + lp(w, 170) * np.exp(-t / .42) * .55) * size; o = np.vstack([y, y])
    for k in range(11): a = r.uniform(.16, 2.1); g = .34 * np.exp(-a / .85) * r.uniform(.4, 1); i = int(a * SR); q = lp(y, r.uniform(420, 1100)) * g; z = r.random(); o[0, i:] += q[:-i] * (1 - .8 * z); o[1, i:] += q[:-i] * (.2 + .8 * z)
    return o * far


def fireworks(bus, t0, eye=620.0):
    """fire.opening과 같은 박자표. 소리는 거리만큼 늦다."""
    c = lambda z, d=0: math.hypot(math.hypot(eye, d * .7), z - 180) / 343; r = np.random.default_rng(11)
    for lap in range(2):
        for i in range(11):
            for j in range(6): z = 180 + i * 32; t = t0 + .25 + lap * 2.05 + i * .11 + j * .05; q = lp(noise(.5, 0, 1), 1500) * np.exp(-tt(.5) / .035) + np.sin(2 * np.pi * 62 * tt(.5)) * np.exp(-tt(.5) / .06); bus.put(q, t + c(z), .20 * r.uniform(.6, 1), r.uniform(-.35, .35))
    for i in range(26):
        t = t0 + 1.5 + i * .165 + r.normal(0, .04); z, d = r.uniform(290, 640), r.uniform(-120, 120); k = c(z, d); bus.put(shell(r.uniform(.55, .95), k * 343, i), t + k, .62)
        if i % 3 == 0: bus.put(fade(grains(1.3, 170, 1800, 6500, (.002, .007), .8), .2, .7), t + k + .35, .55)
    for t, s in ((2.3, 1.1), (4.65, 1.7), (4.85, 1.2)): k = c(556); bus.put(shell(s, k * 343, int(t * 100)), t0 + t + k, .85); bus.put(fade(grains(2.4, 260, 1500, 6000, (.002, .008), .8), .3, 1.6), t0 + t + k + .4, .5)


# ── 장면마다의 소리 ──────────────────────────────────────────────────────
def lev(x, db): return x * (10 ** (db / 20) / (np.sqrt((x ** 2).mean()) + 1e-12))                     # 이어지는 소리: 평균 크기로 맞춘다
def pk(x, db): return x * (10 ** (db / 20) / (np.abs(x).max() + 1e-12))                               # 부딪히는 소리: 봉우리로 맞춘다


def flap(d, rate=9.0):
    """안전망과 깃발이 바람에 펄럭이는 소리."""
    p = np.cumsum(rate * (.6 + .9 * slow(d, 1.7))) / SR; return bp(noise(d, -2), 160, 1500, 1) * np.abs(np.sin(np.pi * p)) ** 7 * slow(d, .9) ** 2


def field():
    A, W = Bus(), Bus(); C = CUT                                                            # A: 가까운 소리(짧은 잔향), W: 멀거나 넓은 소리
    def amb(x, t, db, a=.12, b=.12): A.put(fade(lev(x, db), a, b), t - a / 2)
    def hit(x, t, db, pan=0.0): A.put(pk(x, db), t, 1, pan)
    def far(x, t, db, pan=0.0): W.put(pk(x, db), t, 1, pan)
    # 1. 새벽 구덩이
    amb(city(5.2), 0, -33, 1.4, .3); amb(wind(5.2, 1, .7, .5), 0, -38, 1.6, .3); far(lp(diesel(4.0, 900, 1, .3), 700) * curve(4.0, (0, 0), (1.5, .5), (4, 1)), 1.1, -27, -.35); far(beeper(3.0) * curve(3.0, (0, .3), (3, 1)), 2.0, -37, .45)
    for t in (.5, 1.15, 1.9, 2.7, 3.3, 4.1): far(bird(int(rng.random() < .35)), t + rng.uniform(-.1, .1), rng.uniform(-36, -29), rng.uniform(-.8, .8))
    for t in (2.6, 3.5, 4.4): far(strike(rng.uniform(300, 600), "bar", .4, .5), t, -31, rng.uniform(-.5, .5))
    # 2. 매트 타설: 펌프 네 대, 레미콘, 진동기
    amb(city(8.2), 5, -35); A.put(lev(fade(diesel(8.2, 1240, 1, .6), .15, .2), -31), 4.95, 1, -.5); A.put(lev(fade(diesel(8.2, 1020, 1, .4), .15, .2), -33), 4.95, 1, .6); hit(pump(8.0, 1.0), 5, -13, -.35); hit(pump(8.0, 1.0, 1, .5), 5, -18, .55)
    amb(grains(8.1, 95, 260, 1900, (.012, .06)), 5, -29); amb(bp(noise(8.1, -2), 250, 2200, 1) * slow(8.1, 1.2, .3, .8), 5, -34); A.put(lev(poker(7.6, np.clip(np.sin(tt(7.6) * 1.15) * 3, 0, 1)), -31), 5.3, 1, .25)
    for t in (6.4, 8.7, 10.9, 12.2): hit(strike(rng.uniform(420, 760), "bar", .35, .6), t + rng.uniform(-.1, .1), -19, rng.uniform(-.7, .7))
    hit(radio(1.15, 3), 7.6, -25, .5); hit(radio(.75, 4, 1, 112), 9.2, -27, -.6)
    # 3. 땅 위로: 빨리 감은 겨울과 봄
    amb(city(6.2), 13, -35); amb(wind(6.2, 1, .7, 1.0, 1.6) * curve(6.2, (0, 1), (2.4, 1), (4, .5), (6.2, .4)), 13, -31); lapse(A, 13, 19, .85, 5)
    for t in (16.6, 17.2, 17.9, 18.5): far(bird(int(rng.random() < .4)), t, -31, rng.uniform(-.8, .8))
    # 4. 34층 코어 타설
    amb(wind(6.2, 1, .8, .8), 19, -33); amb(city(6.2), 19, -38); hit(pump(6.0, 1.0), 19, -15, -.2); amb(grains(6.1, 150, 220, 1700, (.012, .07)), 19, -26); amb(bp(noise(6.1, -2), 220, 2400, 1) * slow(6.1, 2.2, .35, .9), 19, -30); A.put(lev(poker(5.9, np.clip(np.sin(tt(5.9) * 1.5 + .6) * 2.5 + .6, 0, 1)), -28), 19.05, 1, .35)
    for t in (19.7, 20.5, 21.25, 22.0, 22.75, 23.5, 24.25): hit(strike(rng.uniform(900, 1500), "bar", .16, .7), t, -20, .55)
    for i in range(10): hit(step(1, .35), 19.3 + i * .56, -21, -.6 + i * .12)
    hit(strike(310, "bar", .7, .5), 22.55, -18, -.4); hit(radio(.95, 7), 20.9, -23, -.5)
    # 5. 크라운과 함께: 낮에서 밤으로, 다시 낮으로
    amb(wind(10.2, 1, .8, 1.0, 1.4), 25, -31); amb(city(10.2), 25, -38); lapse(A, 25, 35, 1.0, 8); m = motor(9.6, 96 * (1 + .2 * slow(9.6, .5)), 1, 9.3); A.put(lev(lp(m, 1400) * slow(9.6, 1.0, .1, 1) ** 2, -34), 25.2, 1, .3)
    # 6. 70층 철골 보
    amb(wind(7.2, 1, .9, .8, .5, .20), 35, -28); amb(flap(7.2), 35, -36); f = 118 * (1 - .22 * np.clip(tt(6.9) / 6.9, 0, 1) ** 1.5) * (1 + .02 * slow(6.9, 4)); A.put(lev(bp(motor(6.9, f, 1, 11.2), 100, 2600, 1) * curve(6.9, (0, 1), (5.4, .8), (6.9, .35)), -30), 35, 1, .25)
    for t, f, d in ((35.9, 168, 1.1), (37.6, 141, 1.5), (39.4, 183, 1.0), (40.8, 152, 1.3)): groan(A, t, f, d, -22)
    for t in (36.6, 38.15, 40.1): hit(strike(rng.uniform(240, 330), "beam", .5, .45), t, -19, rng.uniform(-.4, .4))
    hit(radio(1.25, 11), 36.9, -20, -.35); hit(radio(.7, 12, 1, 140), 39.9, -21, -.35); hit(strike(128, "beam", 1.1, .42), 41.55, -14, .1)
    # 7. 볼트와 용접
    amb(wind(6.2, 1, .9, .5, .5), 42, -32); amb(city(6.2), 42, -37); wrench(A, 42.0, 2.45, -15); wrench(A, 45.1, 2.75, -15, cut=48.0); A.put(lev(fade(weld(6.0), .01, .05), -25), 42)
    # 8. 구름 위의 해돋이
    amb(wind(7.2, 1, .7, .45, .28), 48, -34, .5, .2); hit(strike(1650, "pipe", .12, .4), 49.4, -29, .3); hit(strike(1480, "pipe", .10, .4), 52.35, -30, -.2)
    for i in range(9): hit(step(1, .25), 48.7 + i * .60, -31 + i * .8, .75 - i * .03)
    # 9. A형 프레임
    amb(wind(7.2, 1, .9, 1.0, .6, .30), 55, -26); amb(flap(7.2, 11), 55, -34); f = 104 * (1 - .15 * tt(6.9) / 6.9) * (1 + .02 * slow(6.9, 4)); A.put(lev(bp(motor(6.9, f, 1, 12.1), 90, 2400, 1), -32), 55, 1, .1)
    for t, f, d in ((56.1, 122, 1.4), (58.3, 156, 1.1), (60.4, 134, 1.4)): groan(A, t, f, d, -21)
    hit(radio(1.05, 17), 56.6, -21, .4); hit(radio(.8, 18, 1, 118), 59.6, -22, .4); hit(strike(98, "beam", 1.5, .45), 60.9, -12, 0); hit(knock(82, 1, .12), 60.9, -12); hit(strike(1120, "bar", .25, .6), 58.0, -22, -.5)
    # 10. 하늘로
    amb(wind(7.2, 1, .7, 1.1, 1.8, .15), 62, -29, .12, .02); lapse(A, 62, 69, 1.05, 14, True)
    for t in (67.2, 67.7, 68.2): far(bird(int(rng.random() < .4)), t, -31, rng.uniform(-.8, .8))
    # 11. 555 m: 소리가 뚝 끊기고 바람만
    amb(wind(6.2, 1, 1.1, .75, .42, .55), 69, -23, .03, .25); amb(flap(6.2, 12), 69, -32, .03, .25); wrench(A, 70.2, 1.5, -27); hit(radio(.9, 23), 73.1, -26, -.4)
    # 12. 마지막 유리
    amb(wind(8.2, 1, .8, .55, .4), 75, -33); amb(city(8.2), 75, -40); A.put(lev(bp(motor(5.9, 142 * (1 + .02 * slow(5.9, 4)), 1, 13.1), 120, 2200, 1) * curve(5.9, (0, 1), (4.6, .8), (5.9, .2)), -35), 75, 1, .2)
    hit(squeak(.55, 520, 760), 79.35, -29, -.1); hit(squeak(.42, 610, 900), 80.35, -28, .1); hit(knock(96, 1, .11), 81.0, -9); hit(strike(640, "plate", .07, .35), 81.0, -16); hit(strike(1900, "plate", .05, .5), 81.03, -23, .2); hit(strike(2300, "bar", .06, .6), 81.62, -25, -.2)
    hit(radio(1.1, 29), 76.4, -22, -.5); hit(radio(.65, 30), 81.95, -23, -.5)
    # 13. 이음선
    amb(wind(5.2, 1, .8, .9, .5, .10), 83, -31); amb(city(5.2), 83, -36)
    # 14. 불을 켠다
    amb(city(17.5), 88, -31, .3, 3.0); amb(wind(17.5, 1, .7, .4), 88, -37, .3, 3.0)
    for k in range(3): far(bp(noise(3.4, -2), 300, 1500, 1) * np.sin(np.pi * tt(3.4) / 3.4) ** 2, 88.6 + k * 2.6, -33, (-.7, .6, -.2)[k])
    F = Bus(); fireworks(F, C["s14"] + 8.5); return A.x, W.x, F.x


def groan(bus, t, f, d, v):
    """무게가 실린 쇠와 와이어가 우는 소리."""
    u = tt(d); w = f * (1 + .10 * np.sin(np.pi * u / d) + .02 * slow(d, 9)); y = saw(w, 0) * slow(d, 26, .1, 1) ** 2; bus.put(pk(fade(bp(y, f * 1.5, f * 9, 1) + .35 * bp(y, f * 11, f * 17, 1), .15, .35), v), t, 1, rng.uniform(-.4, .4))


def wrench(bus, t, d, v=-15, cut=None):
    """전동 렌치: 헛돌다 힘을 받으며 느려지고, 조임이 끝나면 핀이 딱 끊어진다. 돌림 소리의 높이는 F#."""
    u = tt(d + .35); f = np.interp(u, [0, .09, .5, d * .8, d, d + .35], [40, 196, 185, 172, 150, 30]); e = np.interp(u, [0, .05, d, d + .06, d + .35], [0, 1, 1, .45, 0]); x = motor(d + .35, f, 1, 15.7) * e; y = bp(x, 150, 5200, 1) + .35 * bp(x, 2300, 4200, 1)
    if cut: n = int((cut - t) * SR); y = fade(y[:n], 0, .04)
    bus.put(pk(y, v - 4), t, 1, -.25)
    if not cut or t + d < cut: bus.put(pk(strike(1720, "bar", .07, .8), v + 1), t + d, 1, -.25); bus.put(pk(knock(150, 1, .05), v + 1), t + d, 1, -.25)


def lapse(bus, a, b, v, seed, up=False):
    """빨리 감은 현장: 망치와 렌치와 자재 소리가 열여섯째 음표로 이어져 박자가 된다."""
    r = np.random.default_rng(seed); n = int(round((b - a) * 4)); P = (1, .25, .55, .3, .8, .25, .6, .35)
    for i in range(n):
        t = a + i * .25 + r.normal(0, .004); g = P[i % 8] * r.uniform(.7, 1) * (.6 + .4 * i / n); k = r.integers(0, 6); p = r.uniform(-.75, .75)
        x = pk(strike(r.choice([740, 988, 1175, 1480]) * r.uniform(.995, 1.005), "bar", .14, .6), -15) if k < 3 else pk(knock(r.uniform(170, 320), 1.0), -11) if k < 5 else pk(strike(r.uniform(330, 520), "plate", .16, .4), -14)
        bus.put(x, t, g * v, p)
        if i % 8 == 0: bus.put(pk(strike(r.choice([147, 165, 196]), "beam", .55, .45), -13), t, v, p * .4)
        if i % 4 == 2 and r.random() < .6: L = int(.16 * SR); bus.put(pk(motor(.16, np.linspace(120, 230, L), 1, 15.7) * np.hanning(L), -25), t, v, -p)
    for j in range(int((b - a) / 2)): d = 1.9; x = noise(d, -2); u = tt(d) / d; f = [bp(x, c, c * 1.8, 1) * np.exp(-((u - q) / .22) ** 2) for c, q in ((280, .2), (560, .42), (1100, .62), (2100, .8))]; bus.put(pk(sum(f) * np.sin(np.pi * u), -22), a + j * 2 + .05, v)


# ── 곡 ───────────────────────────────────────────────────────────────────
def music():
    M = Bus(); D = Bus(); p = lambda t, m, v=.4, pan=0: M.put(piano(m, v), t + rng.normal(0, .006), .42, pan)
    S = lambda t, notes, d, v=.4, **k: M.put(strings(notes, d, v, **k), t, .50)
    def arp(a, b, notes, step=.25, v=.24, v1=None, pat=None):
        n = int(round((b - a) / step)); pat = pat or [0, 2, 1, 3, 2, 4, 3, 5]
        for i in range(n): k = pat[i % len(pat)]; w = v + ((v1 or v) - v) * i / max(n - 1, 1); p(a + i * step, notes[k % len(notes)] + 12 * (k // len(notes)), w * (1.12 if i % 4 == 0 else .82 if i % 2 else .95) * rng.uniform(.9, 1.08), .25 * math.sin(i * .7))
    def ost(a, b, notes, v=.3, v1=None, step=.5):
        n = int(round((b - a) / step))
        for i in range(n): w = v + ((v1 or v) - v) * i / max(n - 1, 1); M.put(strings(notes, step * .55, w * (1.15 if i % 4 == 0 else .85), att=.035, rel=.16, bright=.40, players=5), a + i * step, .55)
    # 1. 새벽
    D.put(drone((38, 45), 6.5, .34, 2.6, 1.2), 0); p(1, 50, .26); p(1, 81, .30, .2); p(2, 76, .26, -.1); p(3, 78, .30, .1); p(4, 74, .26); S(2, (57, 62), 3.0, .16, att=1.8, bright=.2)
    # 2. 밤의 타설: Bm → G
    D.put(drone((35, 42), 4.6, .40, .4, .6), 5); D.put(drone((31, 43), 4.6, .40, .4, .8), 9); S(5, (47, 54, 61, 62), 4, .26, bright=.25); S(9, (43, 50, 54, 59), 4, .28, bright=.28); ost(5, 13, (35, 47), .22, .30)
    for t, m in ((5, 66), (6.5, 73), (7.5, 74), (9, 71), (10.5, 69), (11.5, 66), (12.5, 64)): p(t, m, .34, .1)
    p(5, 35, .42); p(9, 31, .42)
    # 3. 땅 위로: D/F# → G
    D.put(drone((42, 54), 3.3, .22, .2, .4), 13); D.put(drone((43, 55), 3.3, .22, .2, .4), 16); arp(13, 16, (54, 57, 62, 64, 69, 74), .25, .22, .30); arp(16, 19, (55, 59, 62, 69, 71, 74), .25, .28, .36); S(13, (54, 62, 69), 3, .24, bright=.35); S(16, (55, 62, 71), 3, .30, bright=.4); [M.put(boom(.5), t, .5) for t in (13, 16)]; p(13, 42, .40); p(16, 43, .42)
    # 4. 아침의 타설: A/C# → Bm7
    D.put(drone((37, 49), 3.3, .24, .2, .4), 19); D.put(drone((35, 47), 3.3, .24, .2, .5), 22); S(19, (49, 57, 64, 69), 3, .30, bright=.42); S(22, (47, 57, 62, 66), 3, .30, bright=.42); arp(19, 22, (57, 61, 64, 69), .5, .26); arp(22, 25, (59, 62, 66, 69), .5, .26, .34)
    for t, m in ((19, 76), (20.5, 73), (22, 74), (23.5, 69), (24.5, 66)): p(t, m, .38, .15)
    # 5. 크라운과 함께: G → A → Bm → D/F#, 커진다
    for i, (t, lo, hi, ar) in enumerate(((25, 31, (55, 62, 71), (55, 59, 62, 69, 71, 74)), (27.5, 33, (57, 64, 73), (57, 61, 64, 69, 73, 76)), (30, 35, (59, 66, 74), (59, 62, 66, 71, 74, 78)), (32.5, 30, (54, 62, 69, 78), (54, 62, 66, 69, 74, 81)))):
        D.put(drone((lo, lo + 12), 2.8, .28 + .04 * i, .15, .35), t); S(t, hi, 2.5, .32 + .06 * i, att=.4, rel=.7, bright=.42 + .06 * i); arp(t, t + 2.5, ar, .25, .26 + .04 * i, .30 + .04 * i); ost(t, t + 2.5, (lo + 12,), .26 + .04 * i); M.put(boom(.6 + .08 * i), t, .55); p(t, lo, .5); p(t, lo + 12, .45)
        if i: M.put(boom(.42), t + 1.5, .5)
    # 6. 노을: Em9 → Cmaj7
    M.put(boom(.8), 35, .55); D.put(drone((28, 40), 3.8, .30, .1, .5), 35); D.put(drone((36, 48), 3.8, .30, .2, .6), 38.5); S(35, (52, 59, 62, 67), 3.5, .34, bright=.42); S(38.5, (48, 55, 64, 71), 3.5, .34, bright=.40)
    line(M, ((35, 59, 1.5), (36.5, 62, 1.0), (37.5, 66, 1.0), (38.5, 64, 1.5), (40, 67, 1.0), (41, 64, 1.0)), .46)
    for t, m in ((35, 40), (36, 71), (37, 74), (38.5, 36), (39.5, 71), (40.5, 76)): p(t, m, .34, .2)
    # 7. 밤의 볼트: Bm → F#m
    D.put(drone((35, 47), 3.3, .30, .2, .4), 42); D.put(drone((30, 42), 3.3, .32, .2, .8), 45); ost(42, 45, (47, 54), .22, .26); ost(45, 48, (42, 54), .26, .20); S(42, (54, 62), 3, .20, bright=.25); S(45, (54, 61), 3, .20, bright=.22); p(42, 35, .42); p(45, 30, .42)
    for t, m in ((42.5, 66), (43.5, 69), (44.5, 66), (45.5, 64), (46.5, 61)): p(t, m, .28, -.1)
    # 8. 해돋이: Gmaj9 → D/F#
    S(48, (55, 62, 66, 69), 3.5, .26, att=1.3, bright=.30); S(51.5, (54, 62, 69, 76), 3.8, .28, att=1.2, bright=.34); D.put(drone((43,), 3.9, .22, .8, .6), 48); D.put(drone((42,), 4.0, .22, .6, .8), 51.5); p(48, 43, .34); p(51.5, 42, .34)
    for t, m, v in ((48.5, 74, .38), (49, 76, .36), (49.5, 78, .42), (50.5, 81, .46), (51.5, 83, .42), (52, 81, .40), (52.5, 78, .38), (53.5, 76, .36), (54, 74, .34)): p(t, m, v, .1)
    # 9. A형 프레임: Bm7 → A/C#
    D.put(drone((35, 47), 3.8, .30, .2, .4), 55); D.put(drone((37, 49), 3.8, .32, .2, .4), 58.5); ost(55, 58.5, (47, 54), .28, .34); ost(58.5, 62, (49, 57), .32, .42); S(55, (57, 62, 66), 3.5, .28, bright=.4); S(58.5, (57, 64, 69), 3.5, .34, bright=.46); M.put(boom(.6), 55, .5); M.put(boom(.7), 58.5, .5); line(M, ((55, 66, 1.5), (56.5, 69, 1.0), (57.5, 71, 1.0), (58.5, 73, 1.5), (60, 76, 1.0), (61, 73, 1.0)), .42); p(55, 35, .44); p(58.5, 37, .46)
    # 10. 하늘로: D → A/C# → Bm7 → G, 가장 크게 올라갔다가 뚝
    for i, (t, d, lo, hi, ar) in enumerate(((62, 2, 38, (62, 69, 78), (62, 66, 69, 74, 78, 81)), (64, 2, 37, (61, 69, 76), (61, 64, 69, 73, 76, 81)), (66, 1.5, 35, (62, 69, 74, 78), (59, 66, 69, 74, 78, 83)), (67.5, 1.5, 31, (59, 67, 74, 81), (62, 67, 71, 74, 79, 86)))):
        D.put(drone((lo, lo + 12), d + .2, .34, .1, .15), t); S(t, hi, d, .42 + .05 * i, att=.25, rel=.25 if i == 3 else .5, bright=.52 + .05 * i); arp(t, t + d, ar, .25, .32 + .03 * i, .36 + .03 * i); ost(t, t + d, (lo + 12, lo + 19), .34 + .03 * i); M.put(boom(.85), t, .6); p(t, lo, .55); p(t, lo + 12, .5)
        if d == 2: M.put(boom(.5), t + 1, .5)
    # 11. 정적
    D.put(drone((26, 38), 6.0, .20, .4, 1.6), 69); S(69.2, (86, 93), 5.2, .10, att=2.0, rel=1.4, bright=.5, vib=.001, players=4); p(71, 76, .30, -.2); p(73, 69, .28, .2)
    # 12. 마지막 유리: G → Asus → (유리가 앉는 81초) D
    D.put(drone((43, 50), 3.3, .22, .5, .4), 75); D.put(drone((45, 52), 3.3, .22, .2, .4), 78); D.put(drone((38, 50), 2.6, .28, .1, .6), 81); arp(75, 78, (55, 62, 69, 71, 74), .5, .28, .30, [0, 1, 2, 3, 4, 3]); arp(78, 81, (57, 62, 64, 69, 74), .5, .30, .34, [0, 1, 2, 3, 4, 3]); S(75, (59, 62, 69), 3, .24, bright=.35); S(78, (57, 62, 64), 3, .26, bright=.38, swell=((0, 1), (3, 1.3))); S(81, (54, 62, 69, 74), 2, .34, att=.25, bright=.45)
    for m, v in ((38, .45), (50, .42), (62, .40), (69, .42), (76, .46), (78, .46)): p(81, m, v)
    p(82, 74, .34, .2)
    # 13. 이음선: Bm9 → A/C#
    D.put(drone((35, 47), 2.8, .30, .2, .3), 83); D.put(drone((37, 49), 2.8, .32, .2, .5), 85.5); S(83, (59, 66, 73, 74), 2.5, .36, att=.5, bright=.48); S(85.5, (61, 69, 76), 2.5, .40, att=.4, rel=1.8, bright=.52, swell=((0, .9), (2.5, 1.2))); arp(83, 85.5, (59, 66, 69, 73, 74, 78), .25, .26, .32); arp(85.5, 88, (61, 64, 69, 73, 76, 81), .25, .32, .36); M.put(boom(.6), 83, .5); p(83, 35, .45); p(85.5, 37, .46)
    # 14. 황혼 → 점등 → 불꽃
    D.put(drone((43, 50), 3.4, .24, 1.0, .5), 88); D.put(drone((33, 45), 5.8, .26, .5, .3), 91); S(88, (59, 62, 66), 3.2, .22, att=1.4, bright=.28); S(91, (57, 62, 64, 69), 5.4, .28, att=1.2, rel=.5, bright=.40, swell=((0, .7), (2.5, .8), (5.4, 1.7)))
    for t, m, v in ((89, 78, .30), (90, 74, .28), (91, 76, .32), (92, 69, .28), (93, 74, .28)): p(t, m, v, .1)
    rise = [57, 62, 64, 69, 74, 76, 81, 86, 88, 93, 98, 100]; n = 26                          # 이음선이 켜지는 5.6–8.3초를 따라 올라간다
    for i in range(n): u = i / (n - 1); p(93.6 + 2.7 * u ** .8, rise[min(int(u * 12), 11)], .20 + .20 * u, .4 * math.sin(i))
    glow(M, 93.6, 3.2, .16)
    for i, (t, d, lo, hi) in enumerate(((96.5, 2.5, 38, (62, 66, 69, 76, 81)), (99, 2.15, 31, (59, 66, 69, 74, 83)), (101.15, 3.4, 26, (62, 66, 69, 74, 78, 86)))):
        D.put(drone((lo, lo + 12), d + .3, .38, .05, .4 if i < 2 else 2.2), t); S(t, hi, d, .52 + .05 * i, att=.18, rel=.5 if i < 2 else 1.4, bright=.60 + .05 * i); M.put(boom(1.0), t, .7); [p(t, m, .55) for m in (lo, lo + 12, lo + 24)]; [p(t, m, .5, .2) for m in hi[-3:]]
    arp(97, 99, (62, 69, 74, 76, 81, 86), .25, .34); arp(99, 101, (62, 67, 71, 74, 78, 83), .25, .34); line(M, ((96.5, 74, 1.5), (98, 76, 1.0), (99, 78, 1.5), (100.5, 81, .65), (101.15, 78, 2.6)), .50); return M.x, D.x


def line(bus, notes, v):
    """중저음 현의 가락."""
    for t, m, d in notes: bus.put(strings((m,), d * .96, v, att=.16, rel=.45, bright=.5, players=4, vib=.0038, solo=True, swell=((0, .8), (d * .5, 1.1), (d, .85))), t, .42, -.1)


def glow(bus, t, d, v):
    """불이 켜지는 소리: 유리잔을 문지르는 듯한 높은 배음이 차오른다."""
    u = tt(d); o = np.zeros((2, len(u)))
    for m in (74, 81, 86, 88, 93, 98): f = 440 * 2 ** ((m - 69) / 12); e = np.clip((u / d - (m - 74) / 40) / .5, 0, 1) ** 2; a = rng.random(2) * 6.28; o += np.vstack([np.sin(2 * np.pi * f * u + a[0] + .3 * np.sin(2 * np.pi * 4.1 * u)), np.sin(2 * np.pi * f * 1.0011 * u + a[1])]) * e * (81 / m) ** 3
    bus.put(fade(o, .3, .5) * v, t, .5)


def limit(x, c=.865, look=.004, rel=.12):
    """앞을 내다보는 리미터. 표본 사이의 봉우리까지 보려고 네 배로 늘려 잰다."""
    n = int(look * SR); p = np.abs(signal.resample_poly(x, 4, 1, axis=1)).max(0)[:4 * x.shape[1]].reshape(-1, 4).max(1); p = np.maximum(np.maximum(p, np.r_[p[1:], 0]), np.abs(x).max(0)); g = np.minimum(1.0, c / np.maximum(p, 1e-9)); from scipy.ndimage import minimum_filter1d; g = minimum_filter1d(g, 2 * n + 1); k = math.exp(-1 / (rel * SR)); m = signal.lfilter([1 - k], [1, -k], 1 - g[::-1])[::-1]; m = np.maximum(1 - g, signal.lfilter([1 - k], [1, -k], 1 - g)); m = signal.fftconvolve(np.pad(m, n, mode="edge"), np.hanning(2 * n + 1) / np.hanning(2 * n + 1).sum(), "valid"); return np.clip(x * (1 - m), -c, c)


def main(out, stems=False):
    Path(out).parent.mkdir(parents=True, exist_ok=True); a, w, f = field(); m, d = music(); near, big, sky = hall(.75, .006, .4, 3), hall(3.6, .022, .55, 1), hall(2.6, .05, .35, 5)
    A = a + rev(a, near) * .16 + w * .8 + rev(w, sky) * .8; Fx = f + rev(f, sky) * .30; Mx = hp(m, 32) * .80 + rev(hp(m, 120), big) * .42 + d * .52; Mx *= 10 ** (-19.0 / 20) / np.sqrt((Mx[:, 25 * SR:69 * SR] ** 2).mean()); Fx *= 10 ** (-3.0 / 20) / np.abs(Fx).max()
    t = np.arange(N) / SR; q = np.interp(t, [0, 95, 98.3, 103, 106], [1, 1, .92, .80, .70]); mix = A + Mx * q + Fx; mix *= np.interp(t, [0, .3, 103.2, 105.9, 106], [0, 1, 1, 0, 0]); mix = hp(mix, 24); g = 10 ** (GAIN / 20); mix = limit(np.tanh(mix * g * .8) / .8)
    wavfile.write(out, SR, (mix.T * 32767 + rng.uniform(-.5, .5, (N, 2))).astype(np.int16))
    if stems: [wavfile.write(out.replace(".wav", f"_{k}.wav"), SR, (np.clip(v * g, -1, 1).T * 32000).astype(np.int16)) for k, v in (("site", A), ("music", Mx), ("fire", Fx))]
    r = lambda x, a, b: 20 * np.log10(np.sqrt((x[:, int(a * SR):int(b * SR)] ** 2).mean()) * g + 1e-9); K = list(CUT.items())
    for (k, a_), (_, b_) in zip(K[:-1], K[1:]): print(f"{k} {a_:>3}–{b_:<3} 현장 {r(A + Fx, a_, b_):6.1f}  곡 {r(Mx, a_, b_):6.1f}  합 {r(mix / g, a_, b_):6.1f} dB")


if __name__ == "__main__": main(sys.argv[1], "--stems" in sys.argv)
