# clips.py DEMOS.json CARPETA : un clip en movimiento por opción (clip mode de efectos.py). Se ejecuta en la carpeta del vídeo.
import json, sys, os, subprocess, shutil
K = os.path.dirname(os.path.abspath(__file__)) if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'efectos.py')) else 'C:/Users/dscar/AppData/Local/Temp/claude/s/372419456929/scratchpad/edit1'
D = json.load(open(sys.argv[1], encoding='utf-8')); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
env = dict(os.environ, NOMBRE=os.environ.get('NOMBRE', 'IMG_5639'))
for d in D:
    dst = os.path.join(out, d['id'] + '.mp4')
    if os.path.exists(dst) and not os.environ.get('REHACER'): continue
    json.dump({'base': 'V', 'efectos': [d['efecto']]}, open('mapa_C.json', 'w', encoding='utf-8'), ensure_ascii=False)
    r = subprocess.run(['python', '-I', f'{K}/efectos.py', 'clip', 'C', 'mapa_C.json'], env=env, capture_output=True, text=True)
    if r.returncode: print(d['id'], r.stderr[-600:]); continue
    shutil.move('clip_C.mp4', dst); print(d['id'], os.path.getsize(dst) // 1024, 'KB')
