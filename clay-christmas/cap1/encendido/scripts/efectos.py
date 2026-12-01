# Efectos sintetizados (sin voces) para la versión corta, y mezcla con la música.
import sys, wave, subprocess, json
import numpy as np
from scipy.signal import fftconvolve
sys.path.insert(0, '/home/claude/cc1/sfx')
from sfx import SR, _n, _bp, _lp, _env, squish, knead, press, plink, pat, stretch, applause, scribble, creak, step

rng = np.random.default_rng(1201)
DUR = 46.0

def thump():
    """El árbol queda de pie: golpe grave y blando."""
    n = int(0.7 * SR); t = np.arange(n) / SR
    x = np.sin(2 * np.pi * (70 - 25 * t) * t) * np.exp(-t * 7) + _lp(_n(n), 300) * 0.5 * np.exp(-t * 18)
    return (x * _env(n, 0.002, 0.3) * 1.2).astype(np.float32)

def swish(dur=0.35, lo=900, hi=5000):
    n = int(dur * SR)
    x = _bp(_n(n), lo, hi) * np.sin(np.linspace(0, np.pi, n)) ** 2
    return (x * 0.8).astype(np.float32)

def beep(f, dur=0.09):
    n = int(dur * SR); t = np.arange(n) / SR
    return (np.sign(np.sin(2 * np.pi * f * t)) * 0.12 * _env(n, 0.003, 0.03)).astype(np.float32)

def bubbles(dur=1.8):
    out = np.zeros(int(dur * SR), np.float32); t = 0.05
    while t < dur - 0.15:
        n = int(rng.uniform(0.04, 0.08) * SR); tt = np.arange(n) / SR
        f0 = rng.uniform(500, 900)
        x = np.sin(2 * np.pi * (f0 + 5000 * tt) * tt) * _env(n, 0.003, 0.03) * rng.uniform(0.15, 0.3)
        i = int(t * SR); out[i:i + n] += x[:len(out) - i]
        t += rng.uniform(0.05, 0.16)
    return out

def shimmer(dur=1.2, f_lo=2000, f_hi=6000, rise=False, density=40):
    out = np.zeros(int(dur * SR), np.float32)
    for k in range(int(dur * density)):
        pos = rng.uniform(0, dur - 0.3)
        f = (f_lo + (f_hi - f_lo) * (pos / dur)) if rise else rng.uniform(f_lo, f_hi)
        n = int(0.3 * SR); t = np.arange(n) / SR
        x = np.sin(2 * np.pi * f * t) * np.exp(-t * 14) * rng.uniform(0.04, 0.12)
        i = int(pos * SR); out[i:i + n] += x[:len(out) - i]
    return out * _env(len(out), 0.05, 0.3)

def whoosh(dur=0.8, up=True):
    n = int(dur * SR); x = _n(n); out = np.zeros(n, np.float32); seg = int(0.02 * SR)
    for i in range(0, n, seg):
        p = i / n; f = 400 + (4000 if up else -0) * (p if up else 1 - p)
        out[i:i + seg] = _bp(x[i:i + seg + 400], max(200, f * 0.6), min(16000, f * 1.6))[:len(out[i:i + seg])]
    shape = np.linspace(0, 1, n) ** 2 if up else np.linspace(1, 0, n) ** 2
    return (out * shape * 0.9).astype(np.float32)

def click():
    n = int(0.06 * SR); x = _bp(_n(n), 1500, 7000) * _env(n, 0.0005, 0.05, 5)
    return (x * 0.9 + press()[:n] * 0.6).astype(np.float32)

def powerup(dur=0.9):
    n = int(dur * SR); t = np.arange(n) / SR
    f = 80 + 900 * (t / dur) ** 2
    x = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25 + _bp(_n(n), 300, 3000) * 0.35 * (t / dur)
    return (x * _env(n, 0.05, 0.08) * np.linspace(0.2, 1, n)).astype(np.float32)

def glint():
    n = int(1.0 * SR); t = np.arange(n) / SR
    x = (np.sin(2 * np.pi * 3950 * t) + 0.5 * np.sin(2 * np.pi * 5925 * t)) * np.exp(-t * 6)
    return (x * 0.25).astype(np.float32)

fx = np.zeros((int(DUR * SR), 2), np.float32)
def put(sig, t, gain=1.0, pan=0.0):
    i = int(t * SR); sig = sig[:len(fx) - i] * gain
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    fx[i:i + len(sig), 0] += sig * l * 1.41; fx[i:i + len(sig), 1] += sig * r * 1.41

# título: cada letra cae como plastilina
for t, p in [(0.15, -0.3), (0.30, 0.2), (0.45, -0.1), (0.70, 0.2)]:
    put(squish(0.25), t, 0.55, p)
# todos levantan el árbol
for t in (2.3, 4.4, 5.7, 6.6): put(creak(0.45), t, 0.35, rng.uniform(-0.4, 0.4))
put(thump(), 7.48, 0.9); put(shimmer(1.4, 2500, 7000), 7.5, 0.6)
# manos que moldean
put(knead(2.6), 8.05, 0.5)
# montaje
put(pat(), 12.0, 0.6, -0.1)                              # la mochila
put(scribble(1.7), 13.15, 0.45, 0.1)                     # crayón
put(swish(0.35, 1200, 6000), 15.45, 0.35, -0.2); put(swish(0.3, 1200, 6000), 16.1, 0.3, 0.2)   # pincel
put(shimmer(1.6, 2500, 6500), 17.2, 0.35, 0.2)           # notas que flotan
put(beep(1800), 19.25, 0.5, 0.2); put(beep(2400), 19.42, 0.5, 0.2); put(beep(2100), 19.7, 0.4, 0.2)   # robot
put(plink(2093.0), 20.4, 0.4)                            # pulgar arriba
put(step(), 21.25, 0.6, -0.2); put(step(), 21.6, 0.6, 0.2); put(step(), 21.95, 0.6, -0.2)
put(swish(0.4, 2000, 9000), 22.35, 0.6); put(plink(1567.98), 22.45, 0.35)   # la red
put(bubbles(1.8), 23.15, 0.55, 0.1)                      # laboratorio
put(whoosh(0.5, up=True), 24.5, 0.45); put(shimmer(1.3, 2500, 8000, density=70), 25.0, 0.8)   # chispas
put(shimmer(1.9, 1500, 7000, rise=True, density=50), 26.05, 0.7); put(stretch(1.2, True), 26.4, 0.25)   # crece
put(glint(), 30.2, 0.55, 0.3)                            # destello con el rector
# el botón
put(click(), 36.70, 0.9, 0.1)
put(powerup(0.9), 36.9, 0.55); put(shimmer(0.9, 3000, 9000, rise=True, density=60), 36.95, 0.6)
put(whoosh(0.45, up=True), 37.35, 0.5)
put(shimmer(2.2, 2500, 8000, density=60), 37.8, 0.7)
put(applause(3.4), 38.2, 0.32)
# letras del end card
for t, p in [(41.25, -0.2), (41.42, 0.2), (42.10, -0.1), (42.42, 0.1)]:
    put(squish(0.22), t, 0.45, p)

# reverb corta para que los efectos vivan en el mismo cuarto
n = int(0.9 * SR); tt = np.arange(n) / SR
ir = (_lp(_n(n), 6000) * np.exp(-6.9 * tt / 0.7)).astype(np.float32); ir[:int(0.012 * SR)] = 0; ir /= np.sqrt((ir ** 2).sum())
for c in range(2):
    fx[:, c] = fx[:, c] + 0.22 * fftconvolve(fx[:, c], ir)[:len(fx)]

w = wave.open('/home/claude/cc1v2/musica/musica_v2.wav')
mus = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, 2).astype(np.float32) / 32768
mus = mus[:len(fx)]
mix = mus + fx * 0.5
mix[int(45.3 * SR):] = 0
for name, sig in [('stem_efectos', fx * 0.5), ('mezcla_raw', mix)]:
    s = sig / max(1.0, float(np.abs(sig).max()) / 0.95)
    with wave.open(f'/home/claude/cc1v2/musica/{name}.wav', 'wb') as o:
        o.setnchannels(2); o.setsampwidth(2); o.setframerate(SR)
        o.writeframes((np.clip(s, -1, 1) * 32767).astype(np.int16).tobytes())
print('pico mezcla', round(float(np.abs(mix).max()), 3))
