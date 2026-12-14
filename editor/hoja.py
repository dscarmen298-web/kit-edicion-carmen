# hoja.py DEMOS.json SALIDA.jpg [columnas] : una muestra por opción sobre un vídeo ya montado (NOMBRE_V.mp4), con su nombre debajo. Se ejecuta dentro de la carpeta del vídeo.
import json, sys, os, subprocess
from PIL import Image, ImageDraw, ImageFont
K = os.path.dirname(os.path.abspath(__file__)) if os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'efectos.py')) else 'C:/Users/dscar/AppData/Local/Temp/claude/s/372419456929/scratchpad/edit1'
D = json.load(open(sys.argv[1], encoding='utf-8')); W = json.load(open('cortes.json', encoding='utf-8'))['words']
env = dict(os.environ, NOMBRE=os.environ.get('NOMBRE', 'IMG_5639'), MUESTRA_GRANDE='1'); tiles = []
fP = ImageFont.truetype('fonts/Poppins-SemiBold.ttf', 30); fS = ImageFont.truetype('fonts/Poppins-SemiBold.ttf', 22)
for d in D:
    t = W[d['ver']]['ns'] + d.get('mas', .3)
    json.dump({'base': 'V', 'efectos': [d['efecto']], 'muestra': [round(t, 2)]}, open('mapa_D.json', 'w', encoding='utf-8'), ensure_ascii=False)
    r = subprocess.run(['python', '-I', f'{K}/efectos.py', 'muestra', 'D', 'mapa_D.json'], env=env, capture_output=True, text=True)
    if r.returncode: print(d['nombre'], r.stderr[-800:]); continue
    im = Image.open('muestra_D.jpg').convert('RGB'); c = Image.new('RGB', (540, 1060), (255, 248, 202)); c.paste(im, (0, 0))
    dr = ImageDraw.Draw(c); dr.text((20, 972), d['nombre'], font=fP, fill=(107, 11, 12)); dr.text((20, 1016), d['sub'], font=fS, fill=(45, 18, 13))
    tiles.append(c)
n = int(sys.argv[3]) if len(sys.argv) > 3 else 5; rows = [tiles[i:i + n] for i in range(0, len(tiles), n)]
S = Image.new('RGB', (n * 550 + 10, len(rows) * 1070 + 10), 'white')
for j, row in enumerate(rows):
    for i, c in enumerate(row): S.paste(c, (10 + i * 550, 10 + j * 1070))
S.save(sys.argv[2], quality=82); print('ok', len(tiles))
