# Recorte rápido de la silueta con MediaPipe (como en el sistema de Pablo)
# uso: python -I silueta_mp.py [multiclass|selfie] [n_fotogramas]
import sys, json, time, subprocess
import os
K = os.path.dirname(os.path.abspath(__file__))   # carpeta del kit: librerías y modelos van dentro
# Windows no abre rutas de más de 260 letras: se usa la primera copia de la librería con ruta corta
_cand = [os.environ.get('MP_LIB', ''), f'{K}/mp_lib', '../mp_lib', 'C:/Users/dscar/AppData/Local/Temp/claude/s/372419456929/scratchpad/mp_lib']
_lib = next((os.path.abspath(c) for c in _cand if c and os.path.exists(f'{c}/mediapipe') and len(os.path.abspath(c)) < 150), None)
if not _lib: sys.exit('ERROR: la carpeta del kit está en una ruta demasiado larga; muévela más arriba (p. ej. C:/kit) o pon MP_LIB')
sys.path[:0] = [_lib, os.path.join(os.path.dirname(_lib), 'mp_stub'), f'{K}/mp_stub']
import cv2, numpy as np, mediapipe as mp
from mediapipe.tasks.python import vision, BaseOptions

modelo = sys.argv[1] if len(sys.argv) > 1 else 'multiclass'
nmax = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 9
opts = vision.ImageSegmenterOptions(base_options=BaseOptions(model_asset_path=next(p for p in (f'{K}/mp_models/{modelo}.tflite', f'../mp_models/{modelo}.tflite') if os.path.exists(p))),
                                    running_mode=vision.RunningMode.VIDEO, output_confidence_masks=True)
seg = vision.ImageSegmenter.create_from_options(opts)
# 14-12 (eficiencia, normas de Pablo): la silueta se guarda POR FOTOGRAMA DE LA GRABACIÓN ORIGINAL en silueta_cache/.
# Si cambian las tomas o los cortes, solo se calculan los fotogramas que aún no están; el resto se reaprovecha (segundos).
# Necesita ORIGINAL=ruta del vídeo original y corte.txt (qué fotogramas del original usa el vídeo cortado).
# Sin ORIGINAL funciona como antes, sobre limpio.mp4.
import re
ORIG = os.environ.get('ORIGINAL')
out = f'mask_{modelo}.mp4'


def segmenta(small, ts):
    r = seg.segment_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=small), ts)
    cm = r.confidence_masks
    p = np.squeeze((1 - cm[0].numpy_view()) if modelo == 'multiclass' else cm[0].numpy_view())
    return (np.clip((p - .35) / .3, 0, 1) * 255).astype(np.uint8)          # borde suave (a 540x960)


def escribe(masks_small, fps):
    w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', '1080x1920', '-r', str(fps), '-i', '-',
                          '-c:v', 'libx264', '-crf', '12', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
    crowns = []
    for i, ms in enumerate(masks_small):
        m = cv2.GaussianBlur(cv2.resize(ms, (1080, 1920), interpolation=cv2.INTER_LINEAR), (5, 5), 0)
        w.stdin.write(m.tobytes())
        ys, xs = np.where(m[::4, ::4] > 128)
        if len(ys):
            top = int(ys.min() * 4); band = xs[ys < ys.min() + 15] * 4
            crowns.append({'t': round(i / fps, 3), 'crown': top, 'x0': int(band.min()), 'x1': int(band.max())})
    w.stdin.close(); w.wait()
    json.dump(crowns, open(f'coronilla_{modelo}.json', 'w'))


t0 = time.time()
if ORIG and os.path.exists('corte.txt'):
    fps = 30
    rangos = [(int(a), int(b)) for a, b in re.findall(r'trim=start_frame=(\d+):end_frame=(\d+)', open('corte.txt').read())]
    usados = [k for a, b in rangos for k in range(a, b)]          # fotogramas del original, en el orden del vídeo cortado
    C = f'silueta_cache_{modelo}'; os.makedirs(C, exist_ok=True)
    falta = sorted(set(k for k in usados if not os.path.exists(f'{C}/{k:06d}.png')))
    if falta:
        need = set(falta); last = max(falta)
        dec = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', ORIG, '-vf', 'scale=1080:1920,scale=540:960', '-fps_mode', 'passthrough', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'],
                               stdout=subprocess.PIPE)
        FB = 540 * 960 * 3; k = 0
        while k <= last:
            b = dec.stdout.read(FB)
            if len(b) < FB: break
            if k in need:
                small = np.frombuffer(b, np.uint8).reshape(960, 540, 3)
                cv2.imwrite(f'{C}/{k:06d}.png', segmenta(small, int(k * 1000 / fps)))
            k += 1
        dec.kill()
    escribe((cv2.imread(f'{C}/{k:06d}.png', cv2.IMREAD_GRAYSCALE) for k in usados), fps)
    print(modelo, 'fotogramas', len(usados), '· calculados ahora', len(falta), '· reaprovechados', len(usados) - len(falta), '· segundos', round(time.time() - t0, 1))
else:
    cap = cv2.VideoCapture('limpio.mp4'); fps = cap.get(cv2.CAP_PROP_FPS); ms = []; i = 0
    while i < nmax:
        ok, f = cap.read()
        if not ok: break
        ms.append(segmenta(cv2.cvtColor(cv2.resize(f, (540, 960)), cv2.COLOR_BGR2RGB), int(i * 1000 / fps))); i += 1
    escribe(ms, fps)
    print(modelo, 'fotogramas', i, 'segundos', round(time.time() - t0, 1))
