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
cap = cv2.VideoCapture('limpio.mp4'); fps = cap.get(cv2.CAP_PROP_FPS)
out = f'mask_{modelo}.mp4'
w = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'gray', '-s', '1080x1920', '-r', str(fps), '-i', '-',
                      '-c:v', 'libx264', '-crf', '12', '-pix_fmt', 'yuv420p', out], stdin=subprocess.PIPE)
crowns = []; i = 0; t0 = time.time()
while i < nmax:
    ok, f = cap.read()
    if not ok: break
    small = cv2.cvtColor(cv2.resize(f, (540, 960)), cv2.COLOR_BGR2RGB)
    r = seg.segment_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=small), int(i * 1000 / fps))
    cm = r.confidence_masks
    p = (1 - cm[0].numpy_view()) if modelo == 'multiclass' else cm[0].numpy_view()
    p = np.squeeze(p)
    m = (np.clip((p - .35) / .3, 0, 1) * 255).astype(np.uint8)          # borde suave
    m = cv2.resize(m, (1080, 1920), interpolation=cv2.INTER_LINEAR)
    m = cv2.GaussianBlur(m, (5, 5), 0)
    w.stdin.write(m.tobytes())
    ys, xs = np.where(m[::4, ::4] > 128)
    if len(ys):
        top = int(ys.min() * 4); band = xs[ys < ys.min() + 15] * 4
        crowns.append({'t': round(i / fps, 3), 'crown': top, 'x0': int(band.min()), 'x1': int(band.max())})
    i += 1
w.stdin.close(); w.wait()
json.dump(crowns, open(f'coronilla_{modelo}.json', 'w'))
print(modelo, 'fotogramas', i, 'segundos', round(time.time() - t0, 1))
