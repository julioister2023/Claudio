# Arma la versión corta: textos sobre los clips, título de la serie y end card (sin IA).
import numpy as np, cv2, subprocess, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, '/home/claude/cc1/cards')
from clay import clay, shadow

W, H, FPS = 1080, 1920, 30
BASE = '/home/claude/cc1v2/base.mp4'
SRC = '/home/claude/cc1v2/corte_usuario.mp4'
POPPINS = '/home/claude/claudio/mighty-minis-edicion/fuentes/Poppins-Bold.ttf'
CINZEL = '/home/claude/cc1v2/Cinzel.ttf'
LOGO = '/home/claude/claudio/mighty-minis-edicion/marca/logo_CAG_horizontal_blanco.png'
CREAM, RED = (250, 243, 230), (206, 38, 52)
BASE_DUR, END_DUR = 40.8, 4.5

# ---------------------------------------------------------------- letras de plastilina (como en el cap. 1)
def sprite(text, size, color, seed=1):
    f = ImageFont.truetype(POPPINS, size)
    l, t, r, b = f.getbbox(text); pad = int(size * 0.25)
    m = Image.new('L', (r - l + 2 * pad, b - t + 2 * pad), 0)
    ImageDraw.Draw(m).text((pad - l, pad - t), text, font=f, fill=255)
    mask = (np.array(m) > 127).astype(np.uint8)
    col, a = clay(mask, color, R=size * 0.085, seed=seed)
    return col, a, shadow(a, blur=size * 0.07, opacity=0.55)

def place(canvas, spr, cx, cy, scale=1.0, ang=0.0, dx=0, dy=0, alpha_mul=1.0):
    col, a, sh = spr; h, w = a.shape
    M = cv2.getRotationMatrix2D((w / 2, h / 2), ang, scale)
    M[0, 2] += cx - w / 2 + dx; M[1, 2] += cy - h / 2 + dy
    shM = M.copy(); shM[0, 2] += 6; shM[1, 2] += 11
    s = cv2.warpAffine(sh, shM, (W, H), flags=cv2.INTER_LINEAR, borderValue=0) * alpha_mul
    canvas *= (1 - s)[..., None]
    c = cv2.warpAffine(col, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=(0, 0, 0))
    aa = cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=0) * alpha_mul
    canvas[:] = canvas * (1 - aa[..., None]) + c * aa[..., None]

def pop(t, t0, dur=0.25):
    if t < t0: return 0.0
    x = (t - t0) / dur
    if x >= 1: return 1.0
    return 0.55 + 0.53 * np.sin(x * np.pi * 0.75) / np.sin(np.pi * 0.75) if x < 0.8 else 1.08 - 0.4 * (x - 0.8)

def boil(i, k):   # tiembla a 12 cuadros por segundo, como stop motion
    r = np.random.default_rng(1000 * (i * 12 // FPS) + k)
    return r.uniform(-2.2, 2.2), r.uniform(-2.2, 2.2), r.uniform(-0.7, 0.7)

def backdrop(cx, cy, rx, ry, dark):
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - cx) / rx) ** 2 + ((yy - cy) / ry) ** 2)
    return (dark * np.clip(1 - r, 0, 1) ** 1.6).astype(np.float32)

# ---------------------------------------------------------------- textos de película (Cinzel)
def super_layer(lines, y0, size=64, gap=1.28):
    f = ImageFont.truetype(CINZEL, size); f.set_variation_by_name('Bold')
    m = Image.new('L', (W, H), 0); d = ImageDraw.Draw(m)
    for k, line in enumerate(lines):
        l, t, r, b = f.getbbox(line)
        d.text(((W - (r - l)) / 2 - l, y0 + k * size * gap - t), line, font=f, fill=255)
    a = np.array(m).astype(np.float32) / 255
    glow = cv2.GaussianBlur(a, (0, 0), 16) * 0.75
    sh = cv2.GaussianBlur(np.roll(a, 5, axis=0), (0, 0), 9) * 0.85
    shade = cv2.GaussianBlur(a, (0, 0), 60) * 2.2          # sombra amplia para leer sobre fondos claros
    return a, np.clip(glow, 0, 1), np.clip(sh + shade, 0, 0.62)

def apply_super(c, layer, k, dy=0):
    a, glow, sh = [np.roll(x, int(dy), axis=0) for x in layer]
    c *= (1 - sh * k)[..., None]
    warm = np.array([1.0, 0.93, 0.80], np.float32)
    c[:] = c * (1 - glow * k * 0.55)[..., None] + warm * (glow * k * 0.55)[..., None]
    c[:] = c * (1 - a * k)[..., None] + (a * k)[..., None]

def fade(t, t0, t1, fin=0.4, fout=0.35):
    if t < t0 or t > t1: return 0.0
    return float(np.clip(min((t - t0) / fin, (t1 - t) / fout), 0, 1))

TITLE = [(sprite('A CAG', 104, CREAM, 2), 330, 0.15, -1.5), (sprite('Clay', 176, CREAM, 3), 492, 0.30, 1.0),
         (sprite('Christmas', 168, RED, 4), 672, 0.45, -0.8), (sprite('1/4', 84, CREAM, 5), 830, 0.70, 0)]
TITLE_BD = backdrop(540, 590, 700, 560, 0.55)
S1 = super_layer(['It takes many hands', 'to raise a tree…'], 250)
S2 = super_layer(['…and a child.'], 300)

def overlay(c, i, t):
    if t < 3.9:
        k = fade(t, 0.0, 3.85, fin=0.01, fout=0.45)
        c *= (1 - TITLE_BD * k)[..., None]
        for n, (spr, cy, t0, ang) in enumerate(TITLE):
            s = pop(t, t0)
            if s > 0:
                dx, dy, da = boil(i, n)
                place(c, spr, W / 2, cy, scale=s, ang=ang + da, dx=dx, dy=dy, alpha_mul=k)
    k1 = fade(t, 4.05, 7.95)
    if k1 > 0: apply_super(c, S1, k1, dy=-10 * (t - 4.05) / 3.9)
    k2 = fade(t, 8.30, 10.85)
    if k2 > 0: apply_super(c, S2, k2, dy=-8 * (t - 8.3) / 2.55)

# ---------------------------------------------------------------- end card sobre el árbol encendido
def end_card_frames():
    raw = subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-ss', '103.05', '-i', SRC, '-frames:v', '1',
                          '-vf', f'scale={W}:{H}:flags=lanczos', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                         capture_output=True, check=True).stdout
    bg = np.frombuffer(raw, np.uint8).reshape(H, W, 3).astype(np.float32) / 255
    logo = np.array(Image.open(LOGO).convert('RGBA')).astype(np.float32) / 255
    lw = 540; lh = int(logo.shape[0] * lw / logo.shape[1])
    logo = cv2.resize(logo, (lw, lh), interpolation=cv2.INTER_AREA)
    items = [(sprite('Merry', 150, CREAM, 7), 690, 0.45, -1.2), (sprite('Christmas', 168, RED, 8), 868, 0.62, 0.8),
             (sprite('be TOGETHER.', 88, CREAM, 9), 1090, 1.30, 0), (sprite('be CAG.', 88, CREAM, 10), 1196, 1.62, 0)]
    bd = backdrop(540, 950, 760, 640, 0.35)
    n = round(END_DUR * FPS)
    for j in range(n):
        t = j / FPS
        e = 1 - (1 - min(1, t / 1.3)) ** 2                   # entra suave
        z = 1.0 + 0.055 * (t / END_DUR)
        M = cv2.getRotationMatrix2D((W / 2, H / 2), 0, z)
        c = cv2.warpAffine(bg, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        if e > 0.02: c = cv2.GaussianBlur(c, (0, 0), 0.3 + 10 * e)
        c = c * (1 - 0.40 * e)
        c *= (1 - bd * e)[..., None]
        for k, (spr, cy, t0, ang) in enumerate(items):
            s = pop(t, t0)
            if s > 0:
                dx, dy, da = boil(j, k + 30)
                place(c, spr, W / 2, cy, scale=s, ang=ang + da, dx=dx, dy=dy)
        la = np.clip((t - 2.05) / 0.45, 0, 1)
        if la > 0:
            x0, y0 = (W - lw) // 2, 1500
            a = logo[..., 3:4] * la
            c[y0:y0 + lh, x0:x0 + lw] = c[y0:y0 + lh, x0:x0 + lw] * (1 - a) + logo[..., :3] * a
        yield c

def main(out, test_times=None):
    dec = subprocess.Popen(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-i', BASE, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                           stdout=subprocess.PIPE)
    enc = None
    if not test_times:
        enc = subprocess.Popen(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
                                '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-', '-c:v', 'libx264', '-preset', 'medium', '-crf', '18',
                                '-pix_fmt', 'yuv420p', '-movflags', '+faststart', out], stdin=subprocess.PIPE)
    fs = W * H * 3; i = 0
    while True:
        buf = dec.stdout.read(fs)
        if len(buf) < fs: break
        t = i / FPS
        need = t < 11.0
        if test_times is not None:
            if any(abs(t - x) < 0.5 / FPS for x in test_times):
                c = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32) / 255
                overlay(c, i, t)
                Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(f'/tmp/test_{t:.2f}.jpg', quality=85)
        elif need:
            c = np.frombuffer(buf, np.uint8).reshape(H, W, 3).astype(np.float32) / 255
            overlay(c, i, t)
            enc.stdin.write((np.clip(c, 0, 1) * 255).astype(np.uint8).tobytes())
        else:
            enc.stdin.write(buf)
        i += 1
    print('cuadros base', i)
    for j, c in enumerate(end_card_frames()):
        t = BASE_DUR + j / FPS
        if test_times is not None:
            if any(abs(t - x) < 0.5 / FPS for x in test_times):
                Image.fromarray((np.clip(c, 0, 1) * 255).astype(np.uint8)).save(f'/tmp/test_{t:.2f}.jpg', quality=85)
        else:
            enc.stdin.write((np.clip(c, 0, 1) * 255).astype(np.uint8).tobytes())
    if enc:
        enc.stdin.close(); enc.wait()
    print('listo')

if __name__ == '__main__':
    if len(sys.argv) > 1 and sys.argv[1] == 'prueba':
        main(None, [1.6, 6.0, 9.6, 44.5])
    else:
        main('/home/claude/cc1v2/video_sin_audio.mp4')
