# Corta los clips del corte del usuario para la versión corta (solo sus mismas tomas).
import subprocess, os, json
SRC = '/home/claude/cc1v2/corte_usuario.mp4'
OUT = '/home/claude/cc1v2/segs'
FPS = 30
# nombre, entrada en el corte original (s), salida (s), duración en la versión nueva (s)
SEGS = [
    ("aereo",    79.20,  89.20, 8.00),   # todos cargan y levantan el árbol (título + texto 1)
    ("moldea",    0.05,   3.05, 3.00),   # manos moldean al niño (texto 2)
    ("mochila",   3.75,   5.75, 2.00),
    ("nombre",   13.75,  15.75, 2.00),
    ("arte",     18.50,  20.50, 2.00),
    ("piano",    32.05,  34.05, 2.00),
    ("robotica", 43.80,  45.80, 2.00),
    ("deporte",  47.20,  49.50, 2.00),
    ("lab",      50.40,  52.40, 2.00),
    ("chispas",  56.30,  57.90, 1.00),
    ("crece",    60.20,  62.20, 2.00),
    ("rector",   71.80,  74.80, 3.00),
    ("nina",     92.00,  96.50, 4.00),
    ("boton",    97.75, 100.55, 2.80),
    ("arbol",   101.36, 103.10, 3.00),
]
if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    t = 0.0
    edl = []
    for name, a, b, d in SEGS:
        n = round(d * FPS)
        k = d / (b - a)                      # >1 cámara lenta, <1 acelerado
        vf = f"setpts=(PTS-STARTPTS)*{k:.6f},fps={FPS},scale=1080:1920:flags=lanczos,format=yuv420p"
        subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-ss', f'{a:.3f}', '-t', f'{b - a + 0.3:.3f}',
                        '-i', SRC, '-vf', vf, '-frames:v', str(n), '-an', '-c:v', 'libx264', '-preset', 'veryfast',
                        '-crf', '14', '-r', str(FPS), f'{OUT}/{name}.mp4'], check=True)
        got = int(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-select_streams', 'v:0', '-show_entries',
                                  'stream=nb_read_frames', '-of', 'csv=p=0', f'{OUT}/{name}.mp4'],
                                 capture_output=True, text=True).stdout.strip())
        edl.append({"nombre": name, "origen": [a, b], "inicio": round(t, 3), "fin": round(t + d, 3), "cuadros": got, "esperados": n})
        print(f"{name:9s} {t:6.2f}-{t + d:6.2f}  cuadros {got}/{n}  velocidad x{1 / k:.2f}")
        t += d
    with open('/home/claude/cc1v2/edl.json', 'w') as f:
        json.dump(edl, f, indent=1)
    with open(f'{OUT}/lista.txt', 'w') as f:
        for name, *_ in SEGS:
            f.write(f"file '{OUT}/{name}.mp4'\n")
    subprocess.run(['ffmpeg', '-hide_banner', '-loglevel', 'error', '-y', '-f', 'concat', '-safe', '0', '-i', f'{OUT}/lista.txt',
                    '-c', 'copy', '/home/claude/cc1v2/base.mp4'], check=True)
    print("total", round(t, 2))
