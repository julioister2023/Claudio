"""Música original, estilo película animada épica, para la versión corta del cap. 1 (45,3 s).

Fa mayor, 6/8 con negra con puntillo = 60 (compás = 2 s) hasta el botón; sube a Sol mayor y se ensancha
(negra con puntillo = 52) cuando se prende el árbol. Usa el tema de la serie (do-fa-mi-sol-fa).
Mapa: 0 título y árbol | 7,5 árbol arriba (golpe) | 8 manos moldean (piano solo) | 11-25 montaje |
25 chispas | 26 crece | 28 rector (fanfarria) | 31 la niña (caja de música) | 35 botón | 36,70 aprieta (silencio)
| 37,80 árbol encendido (tutti en Sol) | 42,42 acorde final con "be CAG." | 45,3 fin.
Sonidos: GeneralUser GS (uso comercial permitido).
"""
import os, wave
import numpy as np
import tinysoundfont
from scipy.signal import fftconvolve, butter, sosfilt

SR = 48000
DUR = 46.0
SF = "/home/claude/music/sf/GeneralUser-GS.sf2"
OUT = "/home/claude/cc1v2/musica"
os.makedirs(f"{OUT}/stems", exist_ok=True)
RNG = np.random.default_rng(20261201)
E = 1 / 3            # corchea a negra con puntillo = 60
Q = 2 * E
DQ = 1.0
E2 = 60 / 52 / 3     # corchea en el clímax (negra con puntillo = 52)
B2 = 3 * E2

class Stem:
    def __init__(self, name):
        self.name, self.events, self.programs = name, [], {}
    def prog(self, ch, preset, bank=0, drums=False):
        self.programs[ch] = (bank, preset, drums)
    def note(self, t, dur, ch, key, vel, human=True):
        vel = int(max(1, min(127, vel + (RNG.integers(-3, 4) if human else 0))))
        t = t + (RNG.uniform(0, 0.010) if human else 0)
        self.events.append((t, 2, "on", ch, key, vel))
        self.events.append((t + dur, 0, "off", ch, key, 0))
    def chord(self, t, dur, ch, keys, vel, spread=0.0):
        for i, k in enumerate(keys):
            self.note(t + i * spread, dur, ch, k, vel)
    def cc(self, t, ch, ctl, val):
        self.events.append((t, 1, "cc", ch, ctl, int(max(0, min(127, val)))))
    def ramp(self, t0, t1, ch, v0, v1, ctl=11, step=0.03):
        n = max(1, int((t1 - t0) / step))
        for i in range(n + 1):
            self.cc(t0 + (t1 - t0) * i / n, ch, ctl, v0 + (v1 - v0) * i / n)

def render(stem):
    syn = tinysoundfont.Synth(samplerate=SR)
    sfid = syn.sfload(SF)
    for ch, (bank, preset, drums) in stem.programs.items():
        syn.program_select(ch, sfid, bank, preset, is_drums=drums)
        syn.control_change(ch, 7, 110)
        if not drums: syn.control_change(ch, 11, 127)
    total = int(DUR * SR)
    out = np.zeros((total, 2), dtype=np.float32)
    events = sorted(stem.events, key=lambda e: (e[0], e[1])) + [(DUR, 9, "end", 0, 0, 0)]
    pos = 0
    for t, _, kind, a, b, c in events:
        ts = min(total, max(0, int(round(t * SR))))
        if ts > pos:
            out[pos:ts] = np.frombuffer(syn.generate_simple(ts - pos), dtype=np.float32).reshape(-1, 2)
            pos = ts
        if kind == "on": syn.noteon(a, b, c)
        elif kind == "off": syn.noteoff(a, b)
        elif kind == "cc": syn.control_change(a, b, c)
    return out

# ----------------------------------------------------------------------------- armonía
PADV = {  # cuerdas / coro (voces medias)
    'F': [53, 57, 60, 65, 69, 72], 'Bb': [53, 58, 62, 65, 70, 74], 'C': [52, 55, 60, 64, 67, 72],
    'Dm': [50, 57, 62, 65, 69, 74], 'Am': [52, 57, 60, 64, 69, 72], 'Gm': [50, 55, 58, 62, 67, 70],
    'F/A': [57, 60, 65, 69, 72], 'C/E': [52, 55, 60, 64, 67], 'Eb': [51, 55, 58, 63, 67, 70],
    'Csus': [53, 55, 60, 65, 67, 72], 'G': [55, 59, 62, 67, 71, 74], 'D/F#': [54, 57, 62, 66, 69, 74],
    'Cg': [52, 55, 60, 64, 67, 72], 'D': [54, 57, 62, 66, 69, 74], 'Em': [52, 55, 59, 64, 67, 71],
}
BASS = {'F': 41, 'Bb': 46, 'C': 36, 'Dm': 38, 'Am': 45, 'Gm': 43, 'F/A': 45, 'C/E': 40, 'Eb': 39, 'Csus': 36,
        'G': 43, 'D/F#': 42, 'Cg': 36, 'D': 38, 'Em': 40}
ROOT = {'F': 41, 'Bb': 46, 'C': 48, 'Dm': 50, 'Am': 45, 'Gm': 43, 'F/A': 41, 'C/E': 48, 'Eb': 39, 'Csus': 48,
        'G': 43, 'D/F#': 50, 'Cg': 48, 'D': 50, 'Em': 52}
TRIAD = {'F': (0, 4, 7), 'Bb': (0, 4, 7), 'C': (0, 4, 7), 'Dm': (0, 3, 7), 'Am': (0, 3, 7), 'Gm': (0, 3, 7),
         'F/A': (0, 4, 7), 'C/E': (0, 4, 7), 'Eb': (0, 4, 7), 'Csus': (0, 5, 7), 'G': (0, 4, 7), 'D/F#': (0, 4, 7),
         'Cg': (0, 4, 7), 'D': (0, 4, 7), 'Em': (0, 3, 7)}

def arp(st, ch, t0, t1, chord, vel, e=E, dur=0.6, base=None, accent=8):
    r = ROOT[chord] if base is None else base
    a, b, c = TRIAD[chord]
    pat = [r + a, r + c, r + b + 12, r + a + 12, r + b + 12, r + c]
    i, t = 0, t0
    while t < t1 - 1e-6:
        st.note(t, dur, ch, pat[i % 6], vel + (accent if i % 3 == 0 else 0))
        i, t = i + 1, t + e

def theme(st, ch, t0, vel, shift=0, octave=0, e=E, last=1.4):
    """Tema de la serie (do-fa-mi-sol-fa) en Fa; shift en semitonos para transportar."""
    seq = [(0, e * 0.95, 72), (e, 2 * e + e * 0.4, 77), (3 * e, e * 0.95, 76), (4 * e, e * 0.95, 79), (5 * e, last, 77)]
    for dt, d, k in seq:
        st.note(t0 + dt, d, ch, k + shift + 12 * octave, vel + (6 if k == 77 else 0))

def line(st, ch, notes, vel):
    """notes: lista de (t, dur, key)."""
    for t, d, k in notes:
        st.note(t, d, ch, k, vel)

# ----------------------------------------------------------------------------- partes
pno, spk, strg, brs, chr_, wnd, prc = (Stem(n) for n in ("piano", "chispa", "cuerdas", "metales", "coro", "maderas", "percusion"))
pno.prog(0, 0)
spk.prog(0, 8); spk.prog(1, 9); spk.prog(2, 46); spk.prog(3, 14); spk.prog(4, 10)
strg.prog(0, 48); strg.prog(1, 49); strg.prog(2, 44); strg.prog(3, 45); strg.prog(4, 43); strg.prog(5, 42)
brs.prog(0, 60); brs.prog(1, 61); brs.prog(2, 56); brs.prog(3, 57); brs.prog(4, 58)
chr_.prog(0, 52); chr_.prog(1, 53)
wnd.prog(0, 73); wnd.prog(1, 71)
prc.prog(0, 47); prc.prog(9, 0, bank=128, drums=True)
pno.cc(0, 0, 64, 0)

def harp_gliss(t0, t1, notes, vel=72, dur=1.2):
    n = len(notes)
    for i, k in enumerate(notes):
        spk.note(t0 + (t1 - t0) * i / max(1, n - 1), dur, 2, k, vel - 10 + int(20 * i / max(1, n - 1)))

def scale_notes(lo, hi, steps):
    out, k = [], lo
    i = 0
    while k <= hi:
        out.append(k); k += steps[i % len(steps)]; i += 1
    return out
F_MAJ = [2, 2, 1, 2, 2, 2, 1]
G_MAJ = [2, 2, 1, 2, 2, 2, 1]

def pad(stem, ch, t0, t1, chord, vel, top=6, octave=0):
    stem.chord(t0, t1 - t0, ch, [k + 12 * octave for k in PADV[chord][:top]], vel)

def bass(t0, t1, chord, vel=78):
    strg.note(t0, t1 - t0, 4, BASS[chord], vel)
    strg.note(t0, t1 - t0, 5, BASS[chord] + 12, vel - 8)

def jingle(t0, t1, vel=52, e=E):
    i, t = 0, t0
    while t < t1 - 1e-6:
        prc.note(t, 0.1, 9, 83, vel + (14 if i % 3 == 0 else 0))
        i, t = i + 1, t + e

def timp_roll(t0, t1, key, v0, v1, step=0.06):
    n = max(1, int((t1 - t0) / step))
    for i in range(n):
        prc.note(t0 + i * step, 0.12, 0, key, int(v0 + (v1 - v0) * i / n), human=False)

# ============================================================ A. título y árbol (0-8)
harp_gliss(0.00, 0.70, scale_notes(53, 89, F_MAJ), vel=70)
prc.note(0.0, 2.0, 9, 84, 70)                                   # árbol de campanas
for t, k in [(0.15, 84), (0.30, 89), (0.45, 93), (0.70, 96)]:  # un brillo por cada letra del título
    spk.note(t, 0.8, 1, k, 62)
theme(spk, 0, 0.55, 74, octave=1, last=1.6)                     # celesta: el tema
arp(pno, 0, 0.0, 2.0, 'F', 40, base=65); arp(pno, 0, 2.0, 3.0, 'Dm', 40, base=62); arp(pno, 0, 3.0, 4.0, 'Bb', 42, base=58)
for t0, t1, c in [(0, 2, 'F'), (2, 3, 'Dm'), (3, 4, 'Bb')]:
    pad(strg, 1, t0, t1 + 0.05, c, 62); bass(t0, t1 + 0.05, c, 62)
strg.ramp(0.0, 4.0, 1, 55, 95); strg.ramp(0.0, 4.0, 4, 60, 95); strg.ramp(0.0, 4.0, 5, 60, 95)
jingle(0.0, 7.45, 46)
# 4-7,5: el tema grande con cuerdas y cornos
prog_a = [(4.0, 5.0, 'F'), (5.0, 5.667, 'C/E'), (5.667, 6.333, 'Dm'), (6.333, 7.0, 'Bb'), (7.0, 7.5, 'C')]
for t0, t1, c in prog_a:
    pad(strg, 0, t0, t1 + 0.04, c, 84); bass(t0, t1 + 0.04, c, 90)
    pad(chr_, 1, t0, t1 + 0.04, c, 60, top=4)
    pad(brs, 0, t0, t1 + 0.04, c, 70, top=4, octave=-1)
theme(strg, 0, 4.0, 100, octave=1, last=1.3)
theme(brs, 0, 4.0, 98, octave=0, last=1.3)
theme(wnd, 0, 4.0, 70, octave=1, last=1.3)
arp(spk, 0, 4.0, 7.4, 'F', 50, base=77, dur=0.4)
strg.ramp(4.0, 7.4, 0, 85, 120)
timp_roll(6.45, 7.45, 36, 50, 112)
# 7,5: el árbol queda de pie — golpe en Fa
for ch_, st_, keys, v in [(1, brs, [41, 53, 57, 60, 65, 69], 118), (0, strg, [53, 57, 60, 65, 69, 72, 77], 120),
                          (0, chr_, [57, 60, 65, 69, 72], 110)]:
    st_.chord(7.5, 0.42, ch_, keys, v)
bass(7.5, 7.95, 'F', 118)
prc.note(7.5, 1.5, 0, 41, 124, human=False); prc.note(7.5, 2.5, 9, 49, 118, human=False)
spk.note(7.5, 2.5, 3, 77, 96); spk.note(7.5, 2.5, 3, 72, 80)

# ============================================================ B. "...and a child" (8-11): piano solo
theme(pno, 0, 8.15, 64, last=1.5)
pno.chord(8.15, 0.95, 0, [41, 48, 57], 44); pno.chord(9.15, 0.95, 0, [46, 53, 62], 42); pno.chord(10.15, 0.8, 0, [48, 52, 55], 42)
pno.note(9.75, 0.3, 0, 74, 40); pno.note(10.45, 0.4, 0, 70, 40)
for t0, t1, c in [(8.0, 9.0, 'F'), (9.0, 10.0, 'Bb'), (10.0, 11.0, 'C')]:
    pad(strg, 1, t0, t1 + 0.05, c, 56, top=5)
strg.cc(8.0, 1, 11, 62); strg.cc(8.0, 0, 11, 90)
theme(spk, 0, 8.15, 36, octave=1, last=1.4)
pad(chr_, 1, 9.0, 11.0, 'Bb', 40, top=4)

# ============================================================ C. montaje (11-25)
bars = [(11, 13, 'F'), (13, 15, 'Bb'), (15, 17, 'Dm'), (17, 19, 'C'), (19, 21, 'Bb'), (21, 23, 'F/A'), (23, 24, 'Gm'), (24, 25, 'C')]
for k, (t0, t1, c) in enumerate(bars):
    arp(strg, 3, t0, t1, c, 64 + 3 * k, base=ROOT[c], dur=0.25)          # pizzicato que empuja
    bass(t0, t1 + 0.04, c, 74 + 3 * k)
    if t0 != 17:
        arp(pno, 0, t0, t1, c, 46 + 2 * k, base=ROOT[c] + 12, dur=0.35)
    pad(strg, 1, t0, t1 + 0.04, c, 60 + 4 * k, top=5)
    if t0 >= 15: pad(brs, 0, t0, t1 + 0.04, c, 56 + 5 * k, top=4, octave=-1)
    if t0 >= 19: pad(chr_, 1, t0, t1 + 0.04, c, 52 + 6 * k, top=5)
    if t0 >= 21: pad(chr_, 0, t0, t1 + 0.04, c, 60 + 6 * k, top=5); pad(brs, 1, t0, t1 + 0.04, c, 62 + 5 * k, top=4, octave=-1)
    if t0 >= 19:
        prc.note(t0, 0.8, 0, BASS[c] if BASS[c] >= 38 else BASS[c] + 12, 84 + 4 * k, human=False)
strg.cc(11.0, 1, 11, 80); strg.ramp(11.0, 25.0, 1, 80, 118); strg.ramp(11.0, 25.0, 3, 90, 120)
jingle(11.0, 24.95, 50)
# melodía de violines y flauta
theme(strg, 0, 11.0, 92, octave=0, last=1.3)
theme(wnd, 0, 11.0, 66, octave=1, last=1.3)
line(strg, 0, [(13.0, Q * 0.95, 74), (13.667, E * 0.95, 77), (14.0, DQ * 0.95, 82), (15.0, DQ * 0.95, 81),
              (16.0, Q * 0.95, 79), (16.667, E * 0.95, 77)], 92)
line(wnd, 0, [(13.0, Q * 0.95, 86), (13.667, E * 0.95, 89), (14.0, DQ * 0.95, 94), (15.0, DQ * 0.95, 93),
              (16.0, Q * 0.95, 91), (16.667, E * 0.95, 89)], 62)
# 17-19: el piano toca el tema (las manos en el teclado), en Do
theme(pno, 0, 17.0, 84, shift=7, octave=-1 + 1, last=1.2)
pno.chord(17.0, 1.9, 0, [48, 55, 64], 60)
theme(spk, 1, 17.0, 50, shift=7, octave=1, last=1.0)
# 19-21: los cornos toman el tema en Sib
theme(brs, 0, 19.0, 100, shift=5, octave=-1, last=1.2)
line(strg, 0, [(19.0, 1.95, 86)], 88)
# 21-23: violines y coro, el tema arriba
theme(strg, 0, 21.0, 108, octave=1, last=1.2)
theme(chr_, 0, 21.0, 92, octave=0, last=1.2)
theme(wnd, 0, 21.0, 74, octave=1, last=1.2)
# 23-25: subida
up = [(23.0, Q * 0.95, 82), (23.667, E * 0.95, 81), (24.0, E * 0.95, 79), (24.333, E * 0.95, 81), (24.667, E * 0.95, 82)]
line(strg, 0, up, 110); line(wnd, 0, [(t, d, k + 12) for t, d, k in up], 76); line(brs, 2, [(t, d, k - 12) for t, d, k in up], 92)
timp_roll(24.3, 24.98, 36, 70, 118)
# 25: chispas (Do) — golpe y brillo que baja
for ch_, st_, keys, v in [(1, brs, [48, 55, 60, 64, 67], 112), (0, strg, [52, 55, 60, 64, 67, 72, 84], 118), (0, chr_, [55, 60, 64, 67, 72], 104)]:
    st_.chord(25.0, 0.7, ch_, keys, v)
bass(25.0, 25.7, 'C', 112); prc.note(25.0, 1.0, 0, 36, 120, human=False); prc.note(25.0, 2.0, 9, 57, 110, human=False)
for i, k in enumerate([96, 93, 91, 88, 84, 81, 79, 76]):
    spk.note(25.0 + i * 0.07, 0.6, 1, k, 80 - 3 * i)
prc.note(25.02, 1.5, 9, 84, 80)
# 26-28: crece — subida mágica sobre Do sus
pad(strg, 2, 26.0, 27.97, 'Csus', 70); strg.ramp(26.0, 27.95, 2, 60, 124)
pad(chr_, 0, 26.0, 27.0, 'Csus', 70, top=5); pad(chr_, 0, 27.0, 27.97, 'C', 92, top=5)
bass(26.0, 27.97, 'C', 92)
harp_gliss(26.1, 27.8, scale_notes(48, 96, F_MAJ), vel=78, dur=0.9)
line(strg, 0, [(26.0, 0.95, 76), (27.0, 0.45, 79), (27.5, 0.45, 81)], 100)
timp_roll(27.2, 27.97, 36, 60, 120)
# 28-31: el rector — fanfarria en Fa
for t0, t1, c in [(28.0, 29.0, 'F'), (29.0, 29.667, 'C'), (29.667, 31.0, 'F')]:
    pad(brs, 1, t0, t1 + 0.03, c, 100, top=5, octave=-1); pad(strg, 1, t0, t1 + 0.03, c, 100); bass(t0, t1 + 0.03, c, 104)
    pad(chr_, 0, t0, t1 + 0.03, c, 90, top=5)
theme(brs, 2, 28.0, 112, octave=0, last=1.25)
theme(brs, 0, 28.0, 108, octave=-1, last=1.25)
theme(strg, 0, 28.0, 112, octave=1, last=1.25)
prc.note(28.0, 1.0, 0, 41, 118, human=False); prc.note(29.667, 1.0, 0, 41, 112, human=False)
prc.note(28.0, 2.0, 9, 49, 96, human=False)
jingle(28.0, 30.3, 60)
spk.note(30.2, 1.6, 1, 96, 70); spk.note(30.25, 1.6, 0, 89, 60)     # destello
strg.ramp(30.3, 31.0, 1, 118, 70); strg.ramp(30.3, 31.0, 0, 118, 70)

# ============================================================ D. la niña (31-35): caja de música
for t0, t1, c in [(31, 32, 'F'), (32, 33, 'Am'), (33, 34, 'Bb'), (34, 35, 'C')]:
    pad(strg, 1, t0, t1 + 0.05, c, 66, top=5); strg.note(t0, t1 - t0 + 0.05, 4, BASS[c], 58)
    arp(spk, 2, t0, t1, c, 52, base=ROOT[c] + 12, dur=1.0)
strg.cc(31.0, 1, 11, 70); strg.cc(31.0, 4, 11, 80)
theme(spk, 4, 31.25, 82, octave=1, last=1.2)
line(spk, 4, [(33.667, 0.3, 93), (34.0, 0.3, 91), (34.333, 0.3, 89), (34.667, 0.6, 91)], 78)
theme(spk, 0, 31.25, 44, octave=1, last=1.6)
pad(chr_, 1, 33.0, 35.0, 'Bb', 44, top=4)

# ============================================================ E. el botón (35-37,8)
for t0, t1, c in [(35.0, 35.9, 'Eb'), (35.9, 36.68, 'F')]:
    pad(strg, 1, t0, t1, c, 96); pad(strg, 2, t0, t1, c, 80); bass(t0, t1, c, 92)
    pad(chr_, 1, t0, t1, c, 84, top=5); pad(brs, 0, t0, t1, c, 80, top=4, octave=-1)
strg.ramp(35.0, 36.6, 1, 70, 122); strg.ramp(35.0, 36.6, 2, 60, 120)
line(strg, 0, [(35.0, 0.32, 70), (35.333, 0.32, 72), (35.667, 0.32, 74), (36.0, 0.32, 75), (36.333, 0.33, 77)], 104)
line(wnd, 0, [(35.0, 0.32, 82), (35.333, 0.32, 84), (35.667, 0.32, 86), (36.0, 0.32, 87), (36.333, 0.33, 89)], 70)
timp_roll(35.6, 36.66, 41, 50, 116)
# 36,70 aprieta el botón: todo se calla menos un brillo; arpa que sube en Sol hacia el clímax
spk.chord(36.72, 1.1, 0, [84, 88, 91, 95], 64)
harp_gliss(36.78, 37.62, scale_notes(55, 98, G_MAJ), vel=74, dur=0.8)
for i, k in enumerate([86, 88, 90, 91, 93, 95, 98]):
    spk.note(36.95 + i * 0.1, 0.5, 1, k, 50 + 5 * i)
timp_roll(37.25, 37.78, 38, 40, 118)
pad(strg, 2, 37.1, 37.78, 'D', 70); strg.ramp(37.1, 37.75, 2, 50, 125)

# ============================================================ F. el árbol se enciende (37,8-42,42): tutti en Sol
b = [37.8 + i * B2 for i in range(5)]       # 37.80, 38.95, 40.11, 41.26, 42.42
harm = [('G', b[0], b[1]), ('D/F#', b[1], b[2]), ('Cg', b[2], b[3]), ('D', b[3], b[4])]
for c, t0, t1 in harm:
    pad(strg, 1, t0, t1 + 0.03, c, 118); pad(strg, 2, t0, t1 + 0.03, c, 100); bass(t0, t1 + 0.03, c, 118)
    pad(chr_, 0, t0, t1 + 0.03, c, 112, top=6); pad(brs, 1, t0, t1 + 0.03, c, 112, top=5, octave=-1)
    arp(spk, 2, t0, t1, c, 70, base=ROOT[c] + 12, e=E2 / 2, dur=0.5)
    prc.note(t0, 1.0, 0, BASS[c] if BASS[c] >= 38 else BASS[c] + 12, 120, human=False)
strg.cc(37.8, 1, 11, 125); strg.cc(37.8, 2, 11, 110); strg.cc(37.8, 4, 11, 125); strg.cc(37.8, 5, 11, 125)
mel = [(b[0], E2 * 0.95, 74), (b[0] + E2, 2 * E2 + E2 * 0.4, 79), (b[1], E2 * 0.95, 78), (b[1] + E2, E2 * 0.95, 81),
       (b[1] + 2 * E2, E2 * 1.9, 79), (b[2], 2 * E2 * 0.95, 84), (b[2] + 2 * E2, E2 * 0.95, 83),
       (b[3], 2 * E2 * 0.95, 81), (b[3] + 2 * E2, E2 * 0.95, 78)]
line(strg, 0, [(t, d, k + 12) for t, d, k in mel], 122)
line(brs, 2, mel, 118)
line(brs, 0, [(t, d, k - 12) for t, d, k in mel], 112)
line(chr_, 0, mel, 112)
line(wnd, 0, [(t, d, k + 12) for t, d, k in mel], 80)
line(spk, 1, [(t, 0.6, k + 24) for t, d, k in mel], 66)
jingle(37.8, 42.4, 66, e=E2)
prc.note(37.8, 3.0, 9, 49, 124, human=False); prc.note(37.8, 3.0, 9, 57, 112, human=False)
spk.chord(37.8, 2.5, 3, [67, 74, 79], 100)
prc.note(37.82, 2.0, 9, 84, 96)
timp_roll(41.7, 42.4, 38, 70, 122)
# 42,42: acorde final con "be CAG."
fin, end = b[4], 45.05
for ch_, st_, keys, v in [(1, brs, [43, 55, 59, 62, 67, 71], 116), (0, strg, [55, 59, 62, 67, 71, 74, 79, 83], 120),
                          (1, strg, [55, 59, 62, 67, 71, 74], 118), (0, chr_, [55, 59, 62, 67, 71, 74, 79], 114),
                          (0, brs, [55, 59, 62, 67], 110), (2, brs, [79], 116)]:
    st_.chord(fin, end - fin, ch_, keys, v)
bass(fin, end, 'G', 120); strg.note(fin, end - fin, 4, 31, 118)
prc.note(fin, 2.5, 0, 43, 124, human=False); timp_roll(fin + 0.15, 44.6, 43, 96, 40, step=0.07)
prc.note(fin, 3.0, 9, 49, 120, human=False); prc.note(fin, 3.0, 9, 57, 110, human=False)
spk.chord(fin, 3.0, 3, [67, 74, 79, 83], 108)
for i, k in enumerate([91, 95, 98, 103, 98, 103, 107]):          # brillo cuando entra el logo
    spk.note(42.85 + i * 0.08, 1.2, 1, k, 70 - 2 * i)
harp_gliss(fin, fin + 0.9, scale_notes(55, 103, G_MAJ), vel=80, dur=1.5)
strg.ramp(43.6, 45.0, 1, 120, 60); strg.ramp(43.6, 45.0, 0, 120, 60)

stems = {}
for st in (pno, spk, strg, brs, chr_, wnd, prc):
    stems[st.name] = render(st)
    print("render", st.name, "pico", round(float(np.abs(stems[st.name]).max()), 3))

# ----------------------------------------------------------------------------- reverb y mezcla
def make_ir(seconds=3.0, rt60=2.4):
    n = int(seconds * SR); t = np.arange(n) / SR
    decay = np.exp(-6.91 * t / rt60)
    sos = butter(1, 5500, btype="low", fs=SR, output="sos")
    ir = np.stack([sosfilt(sos, RNG.standard_normal(n)) * decay, sosfilt(sos, RNG.standard_normal(n)) * decay], axis=1)
    ir[: int(0.022 * SR)] = 0
    return (ir / np.sqrt((ir ** 2).sum(axis=0))).astype(np.float32)
IR = make_ir()
def reverb(x, send):
    wet = np.stack([fftconvolve(x[:, c], IR[:, c])[: len(x)] for c in range(2)], axis=1)
    return x + send * wet.astype(np.float32)
def active_rms_db(x):
    mono = x.mean(axis=1); fr = int(0.05 * SR)
    m = mono[: len(mono) // fr * fr].reshape(-1, fr)
    rms = np.sqrt((m ** 2).mean(axis=1)); act = rms[rms > rms.max() * 0.05]
    return 20 * np.log10(np.sqrt((act ** 2).mean()) + 1e-12)
PLAN = {"piano": (-23.0, 0.30), "chispa": (-26.0, 0.42), "cuerdas": (-19.5, 0.36), "metales": (-22.5, 0.32),
        "coro": (-24.0, 0.45), "maderas": (-29.0, 0.35), "percusion": (-23.0, 0.28)}
mix = np.zeros((int(DUR * SR), 2), dtype=np.float32)
for name, x in stems.items():
    target, send = PLAN[name]
    g = 10 ** ((target - active_rms_db(x)) / 20)
    y = reverb(x * g, send)
    mix += y
    with wave.open(f"{OUT}/stems/{name}.wav", "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(y / max(1e-9, np.abs(y).max()) * 0.9, -1, 1) * 32767).astype(np.int16).tobytes())
    print(f"stem {name:10s} ganancia {20*np.log10(g):+6.1f} dB")
# Arco: título brillante, golpe del árbol, piano íntimo, montaje que crece, rector, silencio de la niña,
# respiro en el botón y el máximo cuando se prende el árbol.
BP = [(0.0, -3), (3.8, -2), (7.4, 0), (7.9, -3), (8.05, -5), (10.9, -5), (11.1, -4), (16.9, -3), (19.0, -3),
      (24.9, -1), (25.1, 0), (27.9, -1), (28.1, 0), (30.4, -1), (31.0, -3), (34.9, -3), (36.6, -2), (36.72, -9),
      (37.7, -4), (37.82, 0), (42.4, 0), (43.5, -1), (45.3, -14), (46.0, -40)]
tt = np.arange(len(mix)) / SR
env_db = np.interp(tt, [p[0] for p in BP], [p[1] for p in BP])
mix *= (10 ** (env_db / 20)).astype(np.float32)[:, None]
f0, f1 = int(44.6 * SR), int(45.3 * SR)
mix[f0:f1] *= np.linspace(1, 0, f1 - f0)[:, None] ** 1.5
mix[f1:] = 0
mix = mix / float(np.abs(mix).max()) * 0.89
with wave.open(f"{OUT}/musica_v2.wav", "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((mix * 32767).astype(np.int16).tobytes())
print("ok", len(mix) / SR)
