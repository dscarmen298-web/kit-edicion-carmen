# comprobar.py NOMBRE [V] — comprobación automática del vídeo terminado (normas de Pablo, 14-12-2026).
# Se ejecuta en la carpeta del vídeo. Escribe informe_NOMBRE.txt y termina en ENTREGADO / ENTREGADO CON N AVISOS / BLOQUEADO.
# Tres niveles: lo que el programa ya arregla solo (márgenes, tamaño) no sale aquí; BLOQUEA solo lo grave; lo demás AVISA.
import json, os, re, subprocess, sys, unicodedata, wave, difflib, time
import numpy as np

K = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, K)
N = sys.argv[1]; V = sys.argv[2] if len(sys.argv) > 2 else 'V'
FIN = f'{N}_{V}_efx.mp4'
BLOQ, AVIS, NOCERT = [], [], []
t_ini = time.time()


def sh(*a): return subprocess.run(list(a), capture_output=True, text=True).stdout


def audio(p, sr=16000):
    r = subprocess.run(['ffmpeg', '-v', 'error', '-i', p, '-vn', '-ac', '1', '-ar', str(sr), '-f', 's16le', '-'], capture_output=True).stdout
    return np.frombuffer(r, np.int16).astype(np.float32) / 32768


def norm(w):
    w = unicodedata.normalize('NFD', w.lower()); w = ''.join(c for c in w if unicodedata.category(c) != 'Mn')
    return re.sub(r'[^a-z0-9ñ]', '', w)


NUM = {'1': 'uno', '2': 'dos', '3': 'tres', '4': 'cuatro', '5': 'cinco', '6': 'seis', '7': 'siete', '8': 'ocho', '9': 'nueve', '10': 'diez'}
igual = lambda a, b: a == b or NUM.get(a) == b or NUM.get(b) == a or difflib.SequenceMatcher(None, a, b).ratio() >= .75

C = json.load(open('cortes.json', encoding='utf-8')); DUR = C['dur']
# --- 1. archivo
p = sh('ffprobe', '-v', 'error', '-show_entries', 'stream=codec_type,width,height:format=duration', '-of', 'json', FIN)
try:
    j = json.loads(p); d = float(j['format']['duration']); st = j['streams']
    vs = [s for s in st if s['codec_type'] == 'video'][0]
    if (vs['width'], vs['height']) != (1080, 1920): BLOQ.append(f"archivo: tamaño {vs['width']}x{vs['height']} (debe ser 1080x1920)")
    if not any(s['codec_type'] == 'audio' for s in st): BLOQ.append('archivo: no tiene sonido')
    if abs(d - DUR) > .2: BLOQ.append(f'archivo: dura {d:.2f} s y debía durar {DUR:.2f} s (¿truncado?)')
except Exception as e:
    BLOQ.append(f'archivo roto o ilegible ({e})'); d = DUR

a = audio(FIN); SR = 16000
hop = SR // 200; db = 20 * np.log10(np.array([np.sqrt(np.mean(a[i:i + hop] ** 2) + 1e-12) for i in range(0, len(a) - hop, hop)]))
L = np.percentile(db, 97); on = db > L - 32

# --- 2. palabras: se transcribe el audio YA cortado con el mismo modelo y se compara con lo que debía quedar
esperado = [x['w'] for x in C['words']]
wav = f'_comprobar_{N}.wav'
with wave.open(wav, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((a * 32767).astype(np.int16).tobytes())
subprocess.run([sys.executable, '-I', f'{K}/transcribir.py', wav, f'_comprobar_{N}.json'], capture_output=True)
oido = json.load(open(f'_comprobar_{N}.json', encoding='utf-8')) if os.path.exists(f'_comprobar_{N}.json') else []
E = [norm(w) for w in esperado if norm(w)]; O = [norm(x['w']) for x in oido if norm(x['w'])]
Ot = [x['s'] for x in oido if norm(x['w'])]
for _k in range(len(O) - 2, -1, -1):   # «por qué» y «porque» suenan igual: se comparan juntos
    if O[_k] == 'por' and O[_k + 1] == 'que': O[_k:_k + 2] = ['porque']; del Ot[_k + 1]
for _k in range(len(E) - 2, -1, -1):
    if E[_k] == 'por' and E[_k + 1] == 'que': E[_k:_k + 2] = ['porque']
if not O: BLOQ.append('palabras: no se pudo transcribir el vídeo terminado')
else:
    sm = difflib.SequenceMatcher(None, E, O, autojunk=False)
    for op, i1, i2, j1, j2 in sm.get_opcodes():
        if op == 'equal': continue
        a_, b_ = E[i1:i2], O[j1:j2]
        if op == 'replace' and len(a_) == len(b_) and all(igual(x, y) for x, y in zip(a_, b_)): continue
        t = Ot[min(j1, len(Ot) - 1)]
        falta = [x for x in a_ if not any(igual(x, y) for y in b_)]; sobra = [y for y in b_ if not any(igual(x, y) for x in a_)]
        if not falta and not sobra: continue
        txt = (f"falta «{' '.join(falta)}»" if falta else '') + (' · ' if falta and sobra else '') + (f"sobra «{' '.join(sobra)}»" if sobra else '')
        (BLOQ if max(len(falta), len(sobra)) >= 2 else AVIS).append(f'palabras ({t:.1f} s): {txt}' + ('' if max(len(falta), len(sobra)) >= 2 else ' — una sola palabra: puede ser la transcripción, escúchalo'))
    # repeticiones: 3+ palabras seguidas que se repiten
    for n in (5, 4, 3):
        for i in range(len(O) - n):
            for k in range(i + n, min(len(O) - n + 1, i + n + 40)):
                if O[i:i + n] == O[k:k + n]:
                    cerca = k - (i + n) <= (12 if n >= 4 else 3)   # 3 palabras iguales a cierta distancia («siete de los ocho… cinco de los ocho») es estructura, no toma repetida
                    msg = f"repetición ({Ot[i]:.1f} s y {Ot[k]:.1f} s): «{' '.join(O[i:i + n])}»" + ('' if cerca else ' — a más de 12 palabras: se da por buscada')
                    if not any(msg.split(':')[0] in m for m in BLOQ + AVIS): (BLOQ if cerca else AVIS).append(msg)
os.remove(wav)

# --- 3. silencios largos y final
run = 0; ini = None
for k, v in enumerate(on):
    if not v:
        if ini is None: ini = k
    else:
        if ini is not None and ini > 40 and (k - ini) * .005 > .4: BLOQ.append(f'silencio largo de {(k - ini) * .005:.2f} s en {ini * .005:.1f} s')
        ini = None
ult = np.where(on)[0]
if len(ult):
    cola = (len(on) - ult[-1]) * .005
    if cola > .8: BLOQ.append(f'final con cola: {cola:.2f} s de silencio al acabar')
    if db[-10:].max() > L - 20: BLOQ.append('final en seco: la voz se corta de golpe al acabar')

# --- 4. cada unión por separado: silencio, voz en el borde, clics y saltos de volumen
segs = C['segs']; T = 0; W = C['words']; jun = []
for k, (s0, e0) in enumerate(segs[:-1]):
    T += e0 - s0; jun.append(T)
frase = []
for t in jun:
    ws = [x for x in W if x.get('ne', 0) <= t + .02]
    frase.append(bool(ws) and ws[-1]['w'].rstrip()[-1:] in '.?!')
gaps = []
for t, fr in zip(jun, frase):
    k = int(t * 200); l = k
    while l > 0 and not on[l - 1] and k - l < 100: l -= 1
    r = k
    while r < len(on) and not on[r] and r - k < 100: r += 1
    g = (r - l) * .005; gaps.append(g)
    tope = .15 if fr else .06
    if g > tope + .005: AVIS.append(f'unión {t:.2f} s: deja {g * 1000:.0f} ms de silencio (máximo {tope * 1000:.0f})')
    i = int(t * SR); x = a[max(0, i - 80):i + 80]
    if len(x) > 10:
        dd = np.abs(np.diff(x)); loc = np.median(np.abs(np.diff(a[max(0, i - 2000):i + 2000]))) + 1e-6
        if dd.max() > 40 * loc and dd.max() > .05: AVIS.append(f'unión {t:.2f} s: posible clic')
    pre, pos = db[max(0, k - 300):k], db[k:k + 300]   # nivel de la voz 1,5 s antes y después (no la entonación de una sílaba)
    pv, qv = pre[pre > L - 20], pos[pos > L - 20]
    if len(pv) > 40 and len(qv) > 40 and abs(np.percentile(pv, 75) - np.percentile(qv, 75)) > 6: AVIS.append(f'unión {t:.2f} s: salto de volumen de {abs(np.percentile(pv, 75) - np.percentile(qv, 75)):.0f} dB')
# uniones en las que el corte no encontró silencio limpio en la grabación (posible sílaba comida)
T2 = 0
for s0, e0 in segs:
    for av in C.get('avisos', []):
        if abs(av - e0) < .1: AVIS.append(f'unión {T2 + e0 - s0:.2f} s: no había silencio limpio para cortar; escúchala (puede comerse una sílaba)')
    T2 += e0 - s0

# --- 5. sonidos por debajo de la voz (≥10 dB menos) y nunca tapando una palabra
P = json.load(open(f'piezas_{V}.json')) if os.path.exists(f'piezas_{V}.json') else None
if P:
    import sonidos as S
    lib = S.cargar(); a48 = audio(f'{N}_{V}.mp4', 48000)
    for so in P['sonidos']:
        s = lib[so['n']] / (np.abs(lib[so['n']]).max() + 1e-9) * so['g'] * P['gran']
        i0 = int(so['t'] * 48000); v = a48[max(0, i0 - 14400):i0 + len(s) + 14400]
        vr = np.sqrt(np.mean(v ** 2) + 1e-12); srms = np.sqrt(np.mean(s ** 2) + 1e-12)
        habla = any(x['ns'] - .3 < so['t'] + so['dur'] and x['ne'] + .3 > so['t'] for x in W if 'ns' in x)
        dif = 20 * np.log10(srms / vr)
        if habla and dif > -10: BLOQ.append(f"sonido «{so['n']}» en {so['t']:.1f} s: solo {-dif:.0f} dB por debajo de la voz y cerca de una palabra")
        elif dif > -10: AVIS.append(f"sonido «{so['n']}» en {so['t']:.1f} s: {-dif:.0f} dB por debajo de la voz (en silencio)")
else: NOCERT.append('sonidos: falta piezas_V.json')
lu = subprocess.run(['ffmpeg', '-hide_banner', '-i', FIN, '-af', 'ebur128', '-f', 'null', '-'], capture_output=True, text=True).stderr
m = re.findall(r'I:\s+(-?\d+\.\d) LUFS', lu)
if m:
    I = float(m[-1])
    if abs(I + 15) > 1.5: AVIS.append(f'volumen: {I:.1f} LUFS (objetivo -15)')

# --- 6. cara y boca: un fotograma cada 0,5 s; piezas por delante (las de detrás de la cabeza no cuentan)
CARA = json.load(open('cara.json')) if os.path.exists('cara.json') else []
if P and CARA:
    tap = []
    for t in np.arange(0, d, .5):
        f = min(CARA, key=lambda o: abs(o['t'] - t)); bx = (f['x'], f['y'] + f['h'] * .45, f['x'] + f['w'], f['y'] + f['h'])   # media cara de abajo: boca
        area = (bx[2] - bx[0]) * (bx[3] - bx[1])
        cub = 0
        for c in P['capas']:
            if c['z'] < 0 or not (c['t0'] <= t < c['t1']): continue
            ix = max(0, min(bx[2], c['x1']) - max(bx[0], c['x0'])); iy = max(0, min(bx[3], c['y1']) - max(bx[1], c['y0']))
            cub = max(cub, ix * iy / max(1, area))
        tap.append(cub > .25)
    k = 0
    while k < len(tap):
        if tap[k]:
            j2 = k
            while j2 < len(tap) and tap[j2]: j2 += 1
            dd = (j2 - k) * .5
            (BLOQ if dd > 1 else AVIS).append(f'cara/boca tapada {dd:.1f} s desde {k * .5:.1f} s')
            k = j2
        else: k += 1
    fuera = sum(1 for c in P['capas'] if c['z'] >= 0 and (c['y0'] < 215 or c['y1'] > 1505 or c['x1'] > 965))
    if fuera: AVIS.append(f'{fuera} pieza(s) rozan las franjas de Instagram (márgenes justos)')
NOCERT.append('cara: se mira la caja de la cara de la grabación; durante un zoom la cara es más grande y no se certifica al píxel')
# subtítulos: tamaño y franjas
if os.path.exists(f'subs_{V}.ass'):
    ass = open(f'subs_{V}.ass', encoding='utf-8').read()
    ys = [float(y) for y in re.findall(r'\\pos\(\d+(?:\.\d+)?,(\d+(?:\.\d+)?)\)', ass)]
    if any(y < 200 or y > 1520 for y in ys): AVIS.append(f'subtítulos: {sum(y < 200 or y > 1520 for y in ys)} líneas cerca de las franjas de Instagram')
    fs = [float(x) for x in re.findall(r'\\fs(\d+(?:\.\d+)?)', ass)]
    if fs and min(fs) < 40: AVIS.append(f'subtítulos: letra de {min(fs):.0f} px (mínimo 40)')
NOCERT += ['contraste de color: no se mide automáticamente', 'que un final que baja no se una con un principio que sube: hay que oírlo (muestra de uniones)',
           'que cada gráfico explique bien su frase: criterio humano']

g = np.array(gaps) if gaps else np.array([0])
res = 'BLOQUEADO' if BLOQ else (f'ENTREGADO CON {len(AVIS)} AVISOS' if AVIS else 'ENTREGADO')
txt = [f'INFORME DE COMPROBACIÓN · {N}', f'duración {d:.1f} s · {len(jun)} cortes ({len(jun) / d * 60:.0f} por minuto) · silencio en las uniones: mediana {np.median(g) * 1000:.0f} ms, máximo {g.max() * 1000:.0f} ms',
       f'palabras: {len(E)} esperadas, {len(O)} oídas', '']
if BLOQ: txt += ['BLOQUEA:'] + ['  - ' + b for b in BLOQ] + ['']
if AVIS: txt += ['AVISOS:'] + ['  - ' + b for b in AVIS] + ['']
txt += ['NO PUEDE CERTIFICAR:'] + ['  - ' + b for b in NOCERT] + ['', f'(comprobación: {time.time() - t_ini:.0f} s)', '', res]
open(f'informe_{N}.txt', 'w', encoding='utf-8').write('\n'.join(txt)); print('\n'.join(txt))
