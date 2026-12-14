# cortar2.py — corte milimétrico y fluido, medido sobre las 9 referencias (13-12): en el punto de corte casi no dejan silencio
# (mediana 0 ms) y sus pausas normales son de 2-3 centésimas. Aquí: entre frase y frase quedan ≈3-4 centésimas (nunca más de 6),
# sin respiraciones. Para que no suene a corte, el sonido se funde (16 ms) en cada unión en vez de cortarse en seco; el sonido
# se corta al milisegundo y la imagen al fotograma más cercano (desfase máximo de medio fotograma, imperceptible).
# Solo lee el vídeo original; escribe cortes.json y corte.txt.
import json, wave, sys
import numpy as np

FPS = 30
HUECO = .004           # silencio extra en la unión (además de los márgenes): total ≈ 35 ms, como las referencias
COLA, ENTRADA = .013, .010  # margen tras la última sílaba y antes de la primera (no se come consonantes)
FUNDE = .016           # fundido de sonido en cada unión (sin chasquidos ni saltos de ambiente)
MIN_TRAMO = 6 / FPS    # nunca un trozo de menos de 6 fotogramas (parpadea)
PAUSA = .15            # solo se corta una pausa de verdad (≥ ~0,18 s de silencio); las micropausas de dentro de la frase se quedan
TRAMO = .5             # ningún trozo de menos de medio segundo: si no, la imagen salta sin parar (las 9: 4-30 cortes por vídeo)
W = json.load(open('words.json', encoding='utf-8'))
import os as _o
for _k, _v in (json.load(open('correcciones.json', encoding='utf-8')).items() if _o.path.exists('correcciones.json') else []): W[int(_k)]['w'] = _v   # palabras mal oídas (nº de palabra de words.json -> texto bueno)
import os
# tomas repetidas o fallidas que se quitan (segundos del vídeo original). Las decide la IA leyendo la transcripción: tomas.json
DROP = [tuple(x) for x in json.load(open('tomas.json'))] if os.path.exists('tomas.json') else []
keep = [dict(x) for x in W if not any(a <= x['s'] < b for a, b in DROP)]

w = wave.open('audio.wav'); sr = w.getframerate()
a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
hop, win = sr // 100, int(sr * .025)
fr = np.fft.rfftfreq(win, 1 / sr); hann = np.hanning(win)
db, flat, low = [], [], []
for i in range(0, len(a) - win, hop):
    x = a[i:i + win] * hann; X = np.abs(np.fft.rfft(x)) + 1e-9
    db.append(10 * np.log10(np.mean(x ** 2) + 1e-12))
    band = X[(fr > 300) & (fr < 6000)]; flat.append(np.exp(np.mean(np.log(band))) / np.mean(band))
    low.append(X[(fr > 80) & (fr < 1000)].sum() / X[fr > 80].sum())
db, flat, low = map(np.array, (db, flat, low))
habla = db[[int(x['s'] * 100) for x in keep if int(x['s'] * 100) < len(db)]]
L = np.percentile(db, 97)
voz = (db > L - 30) & ~((db < L - 12) & (flat > .32) & (low < .45))   # respiración: floja, ruidosa y sin graves → fuera


def es_voz(t): i = int(round(t * 100)); return 0 <= i < len(voz) and voz[i]


# palabras «estiradas»: la transcripción a veces alarga una palabra por encima de una pausa larga, una relectura o una
# repetición («tipo» durando 9 s). Si una palabra dura más de 0,9 s, se queda solo el ÚLTIMO trozo con voz (como con las
# tomas: lo último es lo bueno) y lo de antes pasa a ser pausa, que luego se corta.
def estirada(x):
    if x['e'] - x['s'] <= .9: return
    runs = []; t = x['s']; r0 = None; hueco = 0
    while t < x['e']:
        if es_voz(t):
            r0 = t if r0 is None else r0; hueco = 0
        elif r0 is not None:
            hueco += .01
            if hueco >= .08: runs.append((r0, t - hueco + .01)); r0 = None; hueco = 0
        t += .01
    if r0 is not None: runs.append((r0, x['e']))
    runs = [r for r in runs if r[1] - r[0] >= .08]
    if runs: x['s'], x['e'] = round(runs[-1][0], 2), round(runs[-1][1], 2)
    else: x['e'] = x['s'] + .5
    LARGAS.append((x['w'], x['s'], x['e']))
LARGAS = []
for x in keep: estirada(x)
if LARGAS: print('palabras estiradas recortadas:', ', '.join(f'{w} ({s0:.1f}-{e0:.1f})' for w, s0, e0 in LARGAS))


def fin_voz(t, lim):   # última trama con voz antes de lim, empezando cerca del final de la palabra
    x = min(lim, t + .25); y = t - .12
    while x > y and not es_voz(x): x -= .01
    return max(x + .01, t - .12)


def ini_voz(t, lim):
    x = max(lim, t - .2); y = t + .15
    while x < y and not es_voz(x): x += .01
    return min(x, t + .15)


snap = lambda t: round(t, 3)   # el sonido se corta al milisegundo; la imagen se ajusta al escribir corte.txt
segs = []; cur = None
for i, A in enumerate(keep):
    if cur is None: cur = [snap(ini_voz(A['s'], A['s'] - .3) - ENTRADA - HUECO / 2), None]
    if i + 1 == len(keep): cur[1] = snap(fin_voz(A['e'], A['e'] + .4) + COLA + .15); segs.append(cur); break
    B = keep[i + 1]; salto = any(A['s'] < d0 <= B['s'] for d0, d1 in DROP)
    lim_b = max(x['e'] for x in W if A['s'] < x['s'] < B['s']) + .02 if salto and any(A['s'] < x['s'] < B['s'] for x in W) else A['e']
    e = fin_voz(A['e'], min(B['s'], A['e'] + .3)) + COLA
    s = ini_voz(B['s'], max(lim_b, e)) - ENTRADA
    if s - e <= PAUSA and not salto: continue                # micropausa de la frase: no se corta (no hay salto de imagen)
    ce = snap(e + HUECO / 2); cs = snap(s - HUECO / 2)
    if cs <= ce: continue
    cur[1] = ce; segs.append(cur); cur = [cs, None]

# silencios DENTRO de lo que la transcripción da como una palabra (suele tragarse las pausas): también se recortan.
# Solo los de ≥0,18 s (pausas de verdad): los más cortos son la respiración natural de la frase y no se tocan.
fino = []
for s0, e0 in segs:
    t = s0; ini = s0; run0 = None
    while t < e0:
        if not es_voz(t):
            run0 = t if run0 is None else run0
        else:
            if run0 is not None and run0 <= ini + .015 and t - run0 >= .06:     # silencio al principio del trozo
                ini = max(ini, snap(t - ENTRADA - HUECO / 2))
            elif run0 is not None and t - run0 >= .18:
                ce, cs = snap(run0 + COLA + HUECO / 2 - .01), snap(t - ENTRADA - HUECO / 2)
                if cs > ce and ce - ini >= MIN_TRAMO: fino.append([ini, ce]); ini = cs
            run0 = None
        t += .01
    if run0 is not None and e0 - run0 >= .06: e0 = max(ini + MIN_TRAMO, snap(run0 + COLA + HUECO / 2))   # silencio al final
    fino.append([ini, e0])
segs = fino

# trozos demasiado cortos: se juntan con el siguiente si el hueco entre ellos es pequeño (si no, se dejan)
i = 0
while i < len(segs) - 1:
    if min(segs[i][1] - segs[i][0], segs[i + 1][1] - segs[i + 1][0]) < TRAMO and segs[i + 1][0] - segs[i][1] < .35:
        segs[i][1] = segs[i + 1][1]; del segs[i + 1]   # mejor una pausa algo más larga que un salto de imagen cada pocas sílabas
    else: i += 1

# repaso final: en cada unión se mide el silencio real (tramos de 5 ms, como en las referencias) y si pasa de 5 centésimas
# se recorta por el lado que sobra, sin bajar de 3 centésimas ni dejar trozos cortos. Así ninguna unión pasa de 6.
h5 = sr // 200; e5 = np.array([np.sqrt(np.mean(a[i:i + h5] ** 2) + 1e-12) for i in range(0, len(a) - h5, h5)])
d5 = 20 * np.log10(e5); on5 = d5 > np.percentile(d5, 97) - 32
callado = lambda t0, t1: not on5[max(0, int(t0 * 200)):max(0, int(t1 * 200))].any()
for k in range(len(segs) - 1):
    A, B = segs[k], segs[k + 1]
    cola = 0
    while cola < .3 and callado(A[1] - cola - .005, A[1] - cola): cola += .005
    ent = 0
    while ent < .3 and callado(B[0] + ent, B[0] + ent + .005): ent += .005
    sobra = cola + ent - .04
    if cola + ent > .05 and sobra > 0:
        q = min(sobra, max(0, ent - .015)); q = min(q, (B[1] - B[0]) - MIN_TRAMO)
        if q > 0: B[0] = round(B[0] + q, 3); sobra -= q
        q = min(sobra, max(0, cola - .015), (A[1] - A[0]) - MIN_TRAMO)
        if q > 0: A[1] = round(A[1] - q, 3)

t0 = 0; mp = []
for s, e in segs: mp.append((s, e, t0)); t0 += e - s
for x in keep:
    for s, e, o in mp:
        if x['s'] < e and x['e'] > s: x['ns'] = round(o + max(x['s'], s) - s, 3); break
    for s, e, o in reversed(mp):
        if x['s'] < e and x['e'] > s: x['ne'] = round(o + min(x['e'], e) - s, 3); break
json.dump({'segs': segs, 'words': keep, 'dur': round(t0, 3)}, open('cortes.json', 'w', encoding='utf-8'), ensure_ascii=False)
f = []; h = FUNDE / 2; n = len(segs); T = 0; F0 = 0
f.append('[0:v]scale=1080:1920,split=' + str(n) + ''.join(f'[i{k}]' for k in range(n)))   # se reduce una sola vez (mucho más rápido)
for k, (s, e) in enumerate(segs):
    T += e - s; F1 = round(T * FPS)                      # fotogramas de salida de este trozo
    a0 = round((s - (T - (e - s))) * FPS + F0)           # primer fotograma del original que le toca
    f.append(f'[i{k}]trim=start_frame={a0}:end_frame={a0 + F1 - F0},setpts=PTS-STARTPTS[v{k}]')
    s1, e1 = (s - h if k else s), (e + h if k < n - 1 else e)   # el sonido se alarga medio fundido por cada lado
    f.append(f'[0:a]atrim={s1:.4f}:{e1:.4f},asetpts=PTS-STARTPTS[a{k}]')
    F0 = F1
f.append(''.join(f'[v{k}]' for k in range(n)) + f'concat=n={n}:v=1:a=0[v]')
if n == 1: f.append('[a0]anull[a]')
for k in range(1, n):
    f.append(f'[{"a0" if k == 1 else f"x{k - 1}"}][a{k}]acrossfade=d={FUNDE}:c1=qsin:c2=qsin[{"a" if k == n - 1 else f"x{k}"}]')
open('corte.txt', 'w').write(';\n'.join(f))
cortos = sum(e - s < MIN_TRAMO for s, e in segs)
print(len(segs), 'tramos', round(t0, 2), 's ·', cortos, 'trozos cortos ·', sum('ns' not in x for x in keep), 'palabras sin tiempo')
