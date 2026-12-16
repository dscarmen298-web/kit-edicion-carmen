# Genera los subtítulos (3 capas) en formato ASS según marca/KIT.md
import json, sys, statistics as st
VAR = sys.argv[1] if len(sys.argv) > 1 else 'A'   # A sobria · B pantalla llena · C cursiva protagonista · D sobria con azul
import cv2, numpy as np
from fontTools.ttLib import TTFont

C = json.load(open('cortes.json', encoding='utf-8'))
WD = C['words']
import os as _os
_MP = json.load(open(f'mapa_{VAR}.json', encoding='utf-8')) if _os.path.exists(f'mapa_{VAR}.json') else {}
SUBM = _MP.get('subtitulos')            # lo que la IA decide para este vídeo (gancho, titulares, cursivas, color); el estilo lo pone el programa
ESTILO = 'F' if SUBM else VAR           # estilo final del kit para cualquier vídeo con mapa
FIX = {'Cloud.': 'Claude.', 'edits,': 'Edits,', 'CapCat,': 'CapCut,'}
for x in WD: x['w'] = FIX.get(x['w'], x['w'])
FACE = [o for o in json.load(open('cara.json')) if 'x' in o]
W_, H_ = 1080, 1920
TOP, BOT, RIGHT = max(220, int(.12 * H_)), H_ - 420, min(int(.85 * W_), W_ - 120 - 40)   # franjas de Instagram (normas de Pablo)

# --- fuentes y medida real del ancho del texto
F = {'P': ('fonts/Poppins-SemiBold.ttf', 'Poppins SemiBold', 0),
     'G': ('fonts/InterTight-ExtraBold.ttf', 'Inter Tight ExtraBold', 0),
     'C': ('fonts/InstrumentSerif-Italic.ttf', 'Instrument Serif', 1)}
MET = {}
for k, (p, n, it) in F.items():
    t = TTFont(p); MET[k] = (t.getBestCmap(), t['hmtx'], t['head'].unitsPerEm)
def width(txt, k, size, sp=0):
    cm, hm, u = MET[k]
    return sum(hm[cm.get(ord(ch), cm[32])][0] for ch in txt) * size / u + sp * len(txt)

# --- colores (ASS = &HAABBGGRR)
PAL = {'blanco': '#FFFFFF', 'crema': '#FFF8CA', 'granate': '#6B0B0C', 'cafe': '#2D120D', 'azul': '#CDE3E8'}
def ac(name, a=0):
    h = PAL[name].lstrip('#'); return f'&H{a:02X}{h[4:6]}{h[2:4]}{h[0:2]}&'
def lum(rgb):
    c = [v / 255 for v in rgb]; c = [v / 12.92 if v <= .03928 else ((v + .055) / 1.055) ** 2.4 for v in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]
def contrast(a, b):
    la, lb = sorted([lum(a), lum(b)], reverse=True); return (la + .05) / (lb + .05)
def hexrgb(n): h = PAL[n].lstrip('#'); return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

# --- fotogramas para medir el fondo
cap = cv2.VideoCapture('limpio.mp4'); FR = {}
def frame(t):
    k = round(min(t, C['dur'] - .6) * 2) / 2
    if k not in FR:
        cap.set(cv2.CAP_PROP_POS_MSEC, k * 1000); ok, f = cap.read(); FR[k] = f if ok else FR.get(k - .5)
    return FR[k]
def bg(t0, t1, box):
    x0, y0, x1, y1 = [int(v) for v in box]
    x0, y0 = max(0, x0), max(0, y0); x1, y1 = min(W_, x1), min(H_, y1)
    cs = [frame(t)[y0:y1, x0:x1].reshape(-1, 3).mean(0)[::-1] for t in np.linspace(t0, t1, 3)]
    return tuple(np.mean(cs, 0))
def pick(t0, t1, box, opts, need):
    b = bg(t0, t1, box)
    for o in opts:
        if contrast(hexrgb(o), b) >= need: return o, b
    return max(opts, key=lambda o: contrast(hexrgb(o), b)), b

def face_range(t0, t1):
    fs = [o for o in FACE if t0 - .25 <= o['t'] <= t1 + .25] or FACE
    return {'x0': min(o['x'] for o in fs), 'x1': max(o['x'] + o['w'] for o in fs),
            'y0': min(o['y'] for o in fs), 'y1': max(o['y'] + o['h'] for o in fs), 'w': st.median(o['w'] for o in fs), 'h': st.median(o['h'] for o in fs)}
def face_at(t0, t1):
    fs = [o for o in FACE if t0 - .25 <= o['t'] <= t1 + .25] or FACE
    return {k: st.median(o[k] for o in fs) for k in 'xywh'}

def ts(t):
    t = max(0, t); h = int(t // 3600); m = int(t % 3600 // 60); s = t % 60
    return f'{h}:{m:02d}:{s:05.2f}'
EV = []; EVB = []   # EVB: lo que va DETRÁS de Carmen (se monta debajo de su silueta)
import os
CROWN = json.load(open('coronilla_multiclass.json'))   # silueta con MediaPipe, como el sistema de Pablo
def ev(t0, t1, text, layer=1, behind=False):
    (EVB if behind else EV).append(f'Dialogue: {layer},{ts(t0)},{ts(t1)},Base,,0,0,0,,{text}')
FS_K = {}   # el programa de letras mide el tamaño por (ascendente+descendente de Windows), no por el cuerpo: se corrige
for _k, _f in (('P', 'Poppins-SemiBold'), ('G', 'InterTight-ExtraBold'), ('C', 'InstrumentSerif-Italic')):
    _o = TTFont(f'fonts/{_f}.ttf'); FS_K[_k] = _o['head'].unitsPerEm / (_o['OS/2'].usWinAscent + _o['OS/2'].usWinDescent)
def tag(k, size, col, extra=''):
    n, it = F[k][1], F[k][2]
    size = round(size / FS_K[k])   # así el tamaño en pantalla es el del kit
    fat = f'\\bord{size * .02:.1f}\\3c{col}' if k == 'C' else ''  # Instrument Serif no tiene negrita: se engorda con su color
    return f'{{\\fn{n}\\i{it}\\fs{size}\\1c{col}{fat}{extra}}}'

# --- medidas del kit (marca/KIT.md §6b, sacadas de los tableros)
K = {'sub': 52, 'cur': 91,   # subtítulo al tamaño de las referencias (40-55 px en pantalla)
     'gig': 300, 'gig_min': 240, 'lista': 150, 'peq': 72, 'remate': 100, 'cur_esp': 220}

# --- frases (índice de la primera palabra) y qué lleva cada una (marca/KIT.md + mapa)
def _frases_auto():   # frase nueva tras punto o tras una pausa >0,35 s en la grabación ORIGINAL (antes del corte): coincide con la división a mano
    return [0] + [i for i in range(1, len(WD)) if WD[i]['s'] - WD[i - 1]['e'] > .35 or WD[i - 1]['w'].rstrip()[-1:] in '.?!']
STARTS = SUBM['frases'] if SUBM and 'frases' in SUBM else _frases_auto()
SENT = [list(range(a, b)) for a, b in zip(STARTS, STARTS[1:] + [len(WD)])]
CURS = {3: [23], 4: [34], 8: [61], 9: [73], 13: [107, 108], 16: [148, 149], 18: [158], 19: [167], 20: [174, 175, 176], 22: [192]}
DARK_N = 0
TOPSPEC = []  # tramos con algo especial encima o detrás de la cabeza: ahí el subtítulo pasa al centro
CHEST = []    # tramos con bloque en el pecho: ahí el subtítulo centrado se calla (nunca texto sobre texto)
SPECIAL = {}  # frase -> tiempo de inicio/fin, para la regla de los 2 s
def s_t(i): return WD[SENT[i][0]]['ns'], WD[SENT[i][-1]]['ne']
def clean(w): return w.strip('.,?!¿¡')
def frase(t): return t[:1].upper() + t[1:].lower()   # letras grandes en minúscula, salvo la primera (KIT)

# ---------- CAPA 2 y momentos especiales
# un solo color para la zona de encima de la cabeza en todo el vídeo (coherencia), medido en todo el vídeo
AREA = pick(0, C['dur'] - .5, (100, TOP + 20, 980, 560), ['granate', 'crema'], 3)
print('color zona alta', AREA[0])
def block_area(t0, t1):
    f = face_range(t0, t1)
    return TOP + 20, f['y0'] - 15, f   # como en la v1, sin bajar nunca de la frente
def chest_area(t0, t1):
    f = face_range(t0, t1); fa = face_at(t0, t1)
    return fa['y'] + fa['h'] + 30, BOT - 10, f   # desde la barbilla (posición habitual) hasta la interfaz de abajo
def place_lines(lines, t0, t1, center_y=None):
    """lines: [(k, size, text, appear_t, sp)] apiladas y centradas; color por fondo."""
    y_top, y_bot, f = block_area(t0, t1)
    total = sum(s * (.86 if k == 'G' else 1.05) for k, s, _, _, _ in lines)
    zone = 'alto'
    if center_y == 'chest':
        zone = 'pecho'; y_top, y_bot, f = chest_area(t0, t1)
    if total > y_bot - y_top:
        if True:  # no cabe: se reduce todo junto
            r = (y_bot - y_top) / total; lines = [(k, int(s * r), t, a, int(sp * r)) for k, s, t, a, sp in lines]; total *= r
    y = (y_top + y_bot) / 2 - total / 2
    if zone == 'pecho': CHEST.append((min(l[3] for l in lines), t1))
    else: TOPSPEC.append((min(l[3] for l in lines), t1))
    box = (60, y, W_ - 60, y + total)
    if zone == 'alto': col_g, b = AREA
    else:  # fondo oscuro: crema y azul se alternan entre momentos (si los dos se leen)
        global DARK_N
        order = (['crema', 'azul'] if DARK_N % 2 == 0 else ['azul', 'crema']) if ESTILO == 'D' else ['crema']
        col_g, b = pick(t0, t1, box, order + ['granate'], 3); DARK_N += 1
    light = (col_g == 'granate')
    out = []
    lines = [(k, s, frase(txt) if k == 'G' else txt, ta, sp) for k, s, txt, ta, sp in lines]
    for k, s, txt, ta, sp in lines:
        h = s * (.86 if k == 'G' else 1.05)
        if k == 'G': col = col_g
        elif k == 'P': col = 'granate' if light else 'blanco'
        else: col = 'granate' if light else col_g
        out.append((k, s, txt, ta, sp, col, y + h / 2)); y += h
    return out, f
def draw(lines, t_end):
    for k, s, txt, ta, sp, col, yc in lines:
        ev(ta, t_end, f'{{\\an5\\pos(540,{yc:.0f})\\bord0\\shad0\\fsp{sp}}}' + tag(k, s, ac(col)) + txt, 2)
def giant_size(txt, maxw=.92 * 1080, maxs=300, sp_ratio=-.04, k='G'):
    s = maxs
    while width(txt, k, s, s * sp_ratio) > maxw: s -= 4
    return s

def hook1():  # «no he editado» + NI UN SEGUNDO + remate «de este vídeo»
    i = SENT[0]; t0, t1 = s_t(0)
    a, b = 'NI UN', 'SEGUNDO'; gs = min(giant_size(a, 980, 320), giant_size(b, 980, 320))
    ps = K['peq']   # el gancho va GRANDE: las dos gigantes ≥240 px se llevan el pecho; «de este vídeo» va como cursiva en el subtítulo
    c0, c1, _ = chest_area(t0, t1); gs = min(gs, int((c1 - c0 - ps * 1.05) / (2 * .86)))
    L = [('P', ps, 'no he editado', WD[0]['ns'], 0), ('G', gs, a, WD[3]['ns'], round(-gs * .04)), ('G', gs, b, WD[5]['ns'], round(-gs * .04))]
    lines, _ = place_lines(L, t0, t1, 'chest'); draw(lines, t1 + .1)
def golpe(idx, word_i, txt, center='above'):
    t0, t1 = s_t(idx); gs = giant_size(txt)
    cy = 'chest' if center == 'chest' else None
    lines, _ = place_lines([('G', gs, txt, WD[word_i]['ns'], round(-gs * .04))], t0, t1, cy)
    draw(lines, t1 + .1)
def stack(idx, items, size=96, until=None):  # al golpe: cada línea cae al decirla
    t0, t1 = s_t(idx)
    L = [('G', min(size, giant_size(t)), t, WD[w]['ns'], -3) for w, t in items]
    lines, _ = place_lines(L, t0, t1); draw(lines, until or t1 + .1)
def block15():
    t0, t1 = s_t(14); g = 'DISTINTO'; gs = giant_size(g, maxs=210)
    L = [('P', 64, 'lo mío es', WD[109]['ns'], 0), ('G', gs, g, WD[114]['ns'], round(-gs * .04)), ('C', 88, 'lo revisa él solo', WD[120]['ns'], 0)]
    lines, _ = place_lines(L, t0, t1); draw(lines, t1 + .1)
def cursiva_sola(idx, word_i, txt):
    t0, t1 = s_t(idx)
    parts = txt if isinstance(txt, list) else [txt]   # del tamaño de las letras grandes
    cs = min(giant_size(p, 960, 260, 0, 'C') for p in parts)
    lines, _ = place_lines([('C', cs, p, WD[word_i]['ns'], 0) for p in parts], t0, t1); draw(lines, t1 + .15)
def escrita(idx, word_i, txt):
    t0, t1 = s_t(idx); txt = frase(txt)
    g = behind(txt, WD[word_i]['ns'], t1 + .6, draw_it=False)
    if g:   # letra a letra, detrás de la cabeza
        base, gs = g; ta = WD[word_i]['ns']; n = len(txt); TOPSPEC.append((ta, t1 + .6))
        for j in range(1, n + 1):
            a = ta + .4 * (j - 1) / n; b = ta + .4 * j / n if j < n else t1 + .6
            ev(a, b, f'{{\\an2\\pos(540,{base + DESC * gs:.0f})\\bord0\\shad0\\fsp{round(-gs * .04)}}}' + tag('G', gs, ac(AREA[0])) + txt[:j] + '{\\alpha&HFF&}' + txt[j:], 0, True)
        return
    gs = giant_size(txt, maxs=220)
    lines, _ = place_lines([('G', gs, txt, WD[word_i]['ns'], round(-gs * .04))], t0, t1)
    k, s, _, ta, sp, col, yc = lines[0]; n = len(txt)
    for j in range(1, n + 1):  # letra a letra en 0,4 s, sin rebote
        a = ta + .4 * (j - 1) / n; b = ta + .4 * j / n if j < n else t1 + .6
        vis = txt[:j]; hid = txt[j:]
        ev(a, b, f'{{\\an5\\pos(540,{yc:.0f})\\bord0\\shad0\\fsp{sp}}}' + tag('G', s, ac(col)) + vis + f'{{\\alpha&HFF&}}' + hid, 2)

CAP_H = TTFont('fonts/InterTight-ExtraBold.ttf')['OS/2'].sCapHeight / MET['G'][2]
DESC = abs(TTFont('fonts/InterTight-ExtraBold.ttf')['hhea'].descent) / MET['G'][2]
def behind(txt, ta, t1, k='G', draw_it=True):
    """Palabra gigante DETRÁS de la cabeza, como Adabelis y Sharon: ≈85 % del ancho; la cabeza tapa ≈30 % de abajo
    en su posición habitual (nunca más), así se ve claramente detrás."""
    txt = frase(txt) if k == 'G' else txt
    cs = [c['crown'] for c in CROWN if ta - .1 <= c['t'] <= t1 and c['x1'] - c['x0'] > 180] or [c['crown'] for c in CROWN if ta - .1 <= c['t'] <= t1]
    if not cs or len(txt) > 12: return False
    crown = sorted(cs)[len(cs) // 2]            # coronilla habitual del tramo (mediana)
    hi = min(cs)                                 # la más alta a la que llega
    gs = giant_size(txt, .85 * W_, 320, -.04 if k == 'G' else 0, k)
    capk = CAP_H if k == 'G' else .68
    while gs > 160 and crown + .3 * capk * gs - capk * gs < TOP: gs -= 6   # si no cabe, se ajusta (no sale delante)
    base = min(crown + .3 * capk * gs, hi + .45 * capk * gs)               # aunque suba la cabeza, nunca tapa más de ≈45 %
    if base - capk * gs < TOP:   # un fotograma suelto (al colocarse) no manda: se prueba sin el 10 % más alto
        hi = sorted(cs)[len(cs) // 10]; base = min(crown + .3 * capk * gs, hi + .45 * capk * gs)
        if base - capk * gs < TOP: return False
    if not draw_it: return (base, gs)
    sp = round(-gs * .04) if k == 'G' else 0
    ev(ta, t1, f'{{\\an2\\pos(540,{base + DESC * gs:.0f})\\bord0\\shad0\\fsp{sp}}}' + tag(k, gs, ac(AREA[0])) + txt, 0, True)
    TOPSPEC.append((ta, t1))
    return (base, gs)
def behind_block(p_txt, p_t, g_txt, g_t, t1, kp='P'):
    """Línea pequeña encima + gigante detrás de la cabeza (Sharon / Adabelis). Si no cabe detrás, bloque encima o en el pecho."""
    r = behind(g_txt, g_t, t1)
    if r:
        base, gs = r; ps = K['peq'] if kp == 'P' else K['remate']
        y = base - CAP_H * gs - 18 - ps * .5
        if p_txt and y - ps * .5 >= TOP:
            karaoke(p_txt, P_IDX.get(p_txt), p_t, t1, 540, y, kp, ps, 'granate' if AREA[0] == 'granate' else 'blanco')
        return 'detras'
    gs = giant_size(frase(g_txt), maxs=K['gig'])
    L = ([(kp, K['peq'], p_txt, p_t, 0)] if p_txt else []) + [('G', gs, g_txt, g_t, round(-gs * .04))]
    y_top, y_bot, _ = block_area(g_t, t1)
    where = None if sum(x[1] * (.86 if x[0] == 'G' else 1.05) for x in L) <= y_bot - y_top else 'chest'
    lines, _ = place_lines(L, g_t, t1, where); draw(lines, t1 + .1); return 'alto' if where is None else 'pecho'
P_IDX = {}      # texto de línea pequeña -> índices de sus palabras (para que salgan al decirlas)
MUTE = []       # tramos en que el texto de un bloque ya enseña lo que se dice: el subtítulo no lo repite
def karaoke(txt, ids, t0, t1, x, y, k, size, col):
    """Línea pequeña que se va completando palabra a palabra, al decirlas."""
    ws = txt.split()
    if not ids or len(ids) != len(ws): ids = None
    times = [WD[i]['ns'] for i in ids] if ids else [t0] * len(ws)
    MUTE.append((times[0], t1))
    for j in range(len(ws)):
        a = times[j]; b = times[j + 1] if j + 1 < len(ws) else t1
        if b <= a: continue
        body = ' '.join(ws[:j + 1]) + ('{\\alpha&HFF&} ' + ' '.join(ws[j + 1:]) if j + 1 < len(ws) else '')
        ev(a, b, f'{{\\an5\\pos({x},{y:.0f})\\bord0\\shad0}}' + tag(k, size, ac(col)) + body, 2)
def behind_seq(items, t_end):
    """Gigantes AL GOLPE detrás de la cabeza: cada palabra sale justo al decirla y sustituye a la anterior."""
    for n, (w, txt) in enumerate(items):
        a = WD[w]['ns']; b = WD[items[n + 1][0]]['ns'] if n + 1 < len(items) else t_end
        behind(txt, a, b)
def titular_entero(idx, L, where=None):
    """Titular de revista: el bloque sale ENTERO al empezar la frase y se queda."""
    t0, t1 = s_t(idx); ta = WD[SENT[idx][0]]['ns'] - .1
    L = [(k, s, t, ta, sp) for k, s, t, _, sp in L]
    lines, _ = place_lines(L, t0, t1, where); draw(lines, t1 + .1)

def titular(si, giants, skip=()):
    """B · titular continuo: la frase entera en letras grandes, apilada al golpe, hasta 3 líneas por pantalla."""
    ids = [w for w in SENT[si] if w not in skip]
    lines, cur = [], []
    for w in ids:
        if w in giants:
            if cur: lines.append(('P', cur)); cur = []
            lines.append(('G', [w]))
        else:
            cur.append(w)
            if len(cur) == 2: lines.append(('P', cur)); cur = []
    if cur: lines.append(('P', cur))
    screens = [lines[i:i + 3] for i in range(0, len(lines), 3)]
    t_sent_end = WD[SENT[si + 1][0]]['ns'] if si + 1 < len(SENT) else s_t(si)[1] + .6
    for k_, sc in enumerate(screens):
        t0 = WD[sc[0][1][0]]['ns']; t1 = WD[screens[k_ + 1][0][1][0]]['ns'] if k_ + 1 < len(screens) else t_sent_end
        L = []
        for kind, ws in sc:
            txt = ' '.join(clean(WD[w]['w']) for w in ws)
            if kind == 'G':
                txt = txt.upper()
                if behind(txt, WD[ws[0]]['ns'], t1): continue  # noqa
                gs = giant_size(txt, 1000, 340); L.append(('G', gs, txt, WD[ws[0]]['ns'], round(-gs * .04)))
            else:
                L.append(('P', giant_size(txt, 960, 150, 0, 'P'), txt, WD[ws[0]]['ns'], 0))
        if not L: continue
        out, _ = place_lines(L, t0, t1, 'chest'); draw(out, t1)
        global DARK_N
        if k_ + 1 < len(screens): DARK_N -= 1   # una frase = un solo color

def loose(idx, word_i, txt, pref='alto', t_end=None):
    """Letra gigante a ≈300 px. Arriba si cabe sin encogerse; si no, detrás de la cabeza; si no, en el pecho."""
    t0, t1 = s_t(idx); t1 = t_end or t1; ta = WD[word_i]['ns']
    gs = giant_size(txt, maxs=K['gig'])
    y_top, y_bot, _ = block_area(t0, t1)
    if pref in ('detras', 'alto') and behind(txt, ta, t1 + .1): return 'detras'  # encima de la cabeza = detrás
    if pref in ('alto', 'detras') and gs >= K['gig_min'] and gs * .86 <= y_bot - y_top:
        lines, _ = place_lines([('G', gs, txt, ta, round(-gs * .04))], t0, t1); draw(lines, t1 + .1); return 'alto'
    if pref != 'pecho' and behind(txt, ta, t1 + .1): return 'detras'
    lines, _ = place_lines([('G', gs, txt, ta, round(-gs * .04))], t0, t1, 'chest'); draw(lines, t1 + .1); return 'pecho'
def lista(idx, items, until=None):  # al golpe, líneas ≥150 px, en el pecho (donde caben grandes)
    t0, t1 = s_t(idx)
    c0, c1, _ = chest_area(t0, t1)
    gs = max(K['lista'], min(min(giant_size(t, maxs=300) for _, t in items), int((c1 - c0) / (len(items) * .86))))   # lo más grande que quepa
    L = [('G', gs, t, WD[w]['ns'], round(-gs * .04)) for w, t in items]
    lines, _ = place_lines(L, t0, until or t1, 'chest'); draw(lines, until or t1 + .1); return 'pecho'
def cur_esp(idx, word_i, parts):  # cursiva especial ≈220 px; si es una línea, detrás de la cabeza
    t0, t1 = s_t(idx)
    if len(parts) == 1 and behind(parts[0], WD[word_i]['ns'], t1 + .15, 'C'): return 'detras'
    if len(parts) > 1:   # dos líneas: van en el pecho, delante del cuerpo (nunca delante encima de la cabeza)
        cs = min(K['cur_esp'], min(giant_size(p, 980, K['cur_esp'], 0, 'C') for p in parts))
        st = [word_i] + [word_i + len(' '.join(parts[:q]).split()) for q in range(1, len(parts))]
        lines, _ = place_lines([('C', cs, p, WD[st[q]]['ns'], 0) for q, p in enumerate(parts)], t0, t1, 'chest'); draw(lines, t1 + .15)
        MUTE.append((WD[word_i]['ns'], t1 + .15)); return 'pecho'
    cs = min(K['cur_esp'], min(giant_size(p, 980, K['cur_esp'], 0, 'C') for p in parts))
    L = [('C', cs, p, WD[word_i]['ns'], 0) for p in parts]
    y_top, y_bot, _ = block_area(t0, t1)
    where = None if cs * 1.05 * len(parts) <= y_bot - y_top else 'chest'
    lines, _ = place_lines(L, t0, t1, where); draw(lines, t1 + .15); return 'alto' if where is None else 'pecho'

USO = []   # (frase, recurso, zona) para el comprobador
if ESTILO in ('A', 'D'):   # D = A con el azul alternando
    hook1();                                   SPECIAL[0] = s_t(0);  USO.append((0, 'grande', 'pecho'))
    USO.append((1, 'detras', loose(1, 12, 'CLAUDE', 'detras')));      SPECIAL[1] = s_t(1)
    USO.append((2, 'grande', lista(2, [(13, 'NI EDITS'), (15, 'NI CAPCUT'), (17, 'NI NADA')]))); SPECIAL[2] = s_t(2)
    USO.append((9, 'detras', loose(9, 72, 'EN BRUTO', 'detras')));    SPECIAL[9] = s_t(9)
    USO.append((10, 'cursiva', cur_esp(10, 83, ['lo que', 'estás viendo']))); SPECIAL[10] = s_t(10)
    USO.append((12, 'grande', loose(12, 101, 'ENORMES', 'pecho')));   SPECIAL[12] = s_t(12)
    USO.append((14, 'detras', loose(14, 114, 'DISTINTO', 'detras'))); SPECIAL[14] = s_t(14)
    USO.append((15, 'grande', lista(15, [(125, 'FALTA UNA FRASE'), (129, 'REPITO UNA PALABRA'), (133, 'MIRO FUERA')], WD[137]['ns'])))
    USO.append((15, 'grande', loose(15, 137, 'LO PARA', 'alto')));    SPECIAL[15] = s_t(15)
    USO.append((17, 'detras', loose(17, 150, 'NUNCA', 'detras')));  SPECIAL[17] = s_t(17)
    escrita(21, 180, 'EDITA');                 SPECIAL[21] = s_t(21); USO.append((21, 'grande', 'alto'))
elif ESTILO in ('R', 'G', 'T', 'F'):
    # ===== Normas de funcionamiento (KIT §0) =====
    STOPW = set('el la los las un una unos unas de del que y o a en con por para lo le se mi mis su sus es no si ni más muy yo tú me te nos al como este esta esto eso pues porque luego hay hace tengo tienes puedo quiero solo'.split())
    NUMS = {'cuatro': '4', 'tres': '3', 'dos': '2', 'cinco': '5', 'diez': '10'}
    MODE = {'R': 'aparece', 'G': 'aparece', 'T': 'escrito', 'F': 'aparece'}[ESTILO]
    def show(txt, ta, t1, k='G', mode='aparece', te=None):
        """Especial: grande o cursiva DETRÁS de la cabeza; la cursiva también puede ir delante. La grande nunca delante.
        Dura lo que se dice + ≈1 s (mínimo 0,8 s), como el sistema de Pablo."""
        if te is not None: t1 = max(ta + .8, min(t1, te + 1.0))
        g = behind(txt, ta, t1, k, draw_it=False)
        if g:
            base, gs = g; t = frase(txt) if k == 'G' else txt; sp = round(-gs * .04) if k == 'G' else 0
            pre = f'{{\\an2\\pos(540,{base + DESC * gs:.0f})\\bord0\\shad0\\fsp{sp}}}' + tag(k, gs, ac(AREA[0]))
            if mode == 'escrito':
                n = len(t)
                for j in range(1, n + 1):
                    x0 = ta + .4 * (j - 1) / n; x1 = ta + .4 * j / n if j < n else t1
                    ev(x0, x1, pre + t[:j] + '{\\alpha&HFF&}' + t[j:], 0, True)
            else: ev(ta, t1, pre + t, 0, True)
            TOPSPEC.append((ta, t1)); return 'detras'
        if k == 'G': return show(txt.lower(), ta, t1, 'C', mode)       # no cabe detrás: cursiva grande (nunca grande delante)
        cs = min(K['cur_esp'], giant_size(txt, 980, K['cur_esp'], 0, 'C'))
        lines, _ = place_lines([('C', cs, txt, ta, 0)], ta, t1, 'chest'); draw(lines, t1); return 'delante'
    def word(w): return clean(WD[w]['w'])
    # ---- GANCHO (frases 0-2, ≈7 s): una grande por golpe
    HOOK = [0] if ESTILO == 'F' else [0, 1, 2]
    if ESTILO == 'R':     # titular de revista que sale entero (solo el gancho puede salir de golpe)
        base, gs = behind('Segundo', WD[0]['ns'] - .1, s_t(0)[1] + .1)
        ev(WD[0]['ns'] - .1, s_t(0)[1] + .1, f'{{\\an5\\pos(540,{base - CAP_H * gs - 18 - K["peq"] * .5:.0f})\\bord0\\shad0}}' + tag('P', K['peq'], ac(AREA[0])) + 'no he editado ni un', 2)
        MUTE.append((WD[0]['ns'], WD[6]['ns']))
        show('Claude', WD[12]['ns'], s_t(1)[1] + .1)
    elif ESTILO == 'F':   # GANCHO que se queda (KIT §0.3): entero / escrito / se construye; el subtítulo sigue
        import os as _os
        HM = _os.environ.get('GANCHO', 'construye')
        def hook_block(p_txt, p_ids, g_txt, g_w, t_end, HM=HM, ps=None):
            p_ids = [p_ids[j] if p_ids[j] is not None else p_ids[j + 1] for j in range(len(p_ids))]
            t_start = WD[p_ids[0]]['ns'] - .1
            ta_g = t_start if HM in ('entero', 'escrito') else WD[g_w]['ns']
            base, gs = behind(g_txt, ta_g, t_end, draw_it=False)
            ws_all = p_txt.split(); lines_p = [ws_all]
            ps = int(min(.35 * gs, giant_size(p_txt, 1000, 200, 0, 'P')))     # jerarquía de las referencias: pequeña ≈1/3 de la gigante
            if '|' in ws_all:                                                   # corte de línea marcado en el mapa
                cut = ws_all.index('|'); p_ids = [i for w, i in zip(ws_all, p_ids) if w != '|']; ws_all = [w for w in ws_all if w != '|']
                lines_p = [ws_all[:cut], ws_all[cut:]]
                ps = int(min(.35 * gs, min(giant_size(' '.join(L_), 1000, 200, 0, 'P') for L_ in lines_p)))
            elif ps < .25 * gs and len(ws_all) >= 4:                            # demasiado larga: en dos líneas, para que se lea
                h = len(ws_all) // 2 + (1 if ws_all[len(ws_all) // 2 - 1] == '·' else 0)
                lines_p = [[w for w in ws_all[:h] if w != '·' or ws_all[:h][-1] != w], ws_all[h:]]
                lines_p = [[w for w in L_ if w != '·'] if L_ and (L_[0] == '·' or L_[-1] == '·') else L_ for L_ in lines_p]
                ps = int(min(.35 * gs, min(giant_size(' '.join(L_), 1000, 200, 0, 'P') for L_ in lines_p)))
            yp = base - CAP_H * gs - .06 * gs - ps * .36                        # pegada encima de la gigante, sin hueco
            while ps > 60 and yp - (len(lines_p) - 1) * ps * 1.2 - ps * .6 < TOP:   # franja de Instagram de arriba libre (normas de Pablo): la pequeña se encoge
                ps = int(ps * .94); yp = base - CAP_H * gs - .06 * gs - ps * .36
            _top = yp - (len(lines_p) - 1) * ps * 1.2 - ps * .6
            if _top < TOP: base += TOP - _top; yp += TOP - _top                 # y si aún no cabe, todo el gancho baja (la gigante queda más tras la cabeza)
            pre_p = f'{{\\an5\\pos(540,{yp:.0f})\\bord0\\shad0}}' + tag('P', ps, ac(AREA[0]))
            if len(lines_p) == 2 and HM == 'construye':
                ys = [yp - ps * 1.05, yp]; ids_clean = [i for w, i in zip(ws_all, p_ids) if w != '·']
                words = [w for w in ws_all if w != '·']; k0 = sum(1 for w in lines_p[0] if w != '·')
                def _ntok(L_, nw):   # cuántas piezas de la línea se ven cuando ya se han dicho nw palabras de ella
                    if nw <= 0: return 0
                    c = 0
                    for q, w in enumerate(L_):
                        if w != '·': c += 1
                        if c == nw: return q + 1
                    return len(L_)
                for j in range(len(words)):
                    a = WD[ids_clean[j]]['ns']; b = WD[ids_clean[j + 1]]['ns'] if j + 1 < len(words) else t_end
                    for li, L_ in enumerate(lines_p):
                        off = 0 if li == 0 else k0; nvis = _ntok(L_, j + 1 - off)
                        if nvis == 0: continue
                        body = ' '.join(L_[:nvis]) + ('{\\alpha&HFF&} ' + ' '.join(L_[nvis:]) if nvis < len(L_) else '')
                        ev(a, b, f'{{\\an5\\pos(540,{ys[li]:.0f})\\bord0\\shad0}}' + tag('P', ps, ac(AREA[0])) + body, 2)
                g = frase(g_txt); ev(WD[g_w]['ns'], t_end, f'{{\\an2\\pos(540,{base + DESC * gs:.0f})\\bord0\\shad0\\fsp{round(-gs * .04)}}}' + tag('G', gs, ac(AREA[0])) + g, 0, True)
                TOPSPEC.append((t_start, t_end)); return
            g = frase(g_txt); pre_g = f'{{\\an2\\pos(540,{base + DESC * gs:.0f})\\bord0\\shad0\\fsp{round(-gs * .04)}}}' + tag('G', gs, ac(AREA[0]))
            L2 = ['\n'.join(' '.join(w for w in L_ if w != '·') for L_ in lines_p)] if len(lines_p) == 2 else None
            def _p(txt_):   # una o dos líneas pegadas (como «construye»): cada línea es su propio rótulo
                if '\n' not in txt_: return [pre_p + txt_]
                return [f'{{\\an5\\pos(540,{yy:.0f})\\bord0\\shad0}}' + tag('P', ps, ac(AREA[0])) + ln for yy, ln in zip((yp - ps * 1.2, yp - ps * .15), txt_.split('\n'))]
            if L2: p_txt = L2[0]
            if HM == 'entero':
                for q in _p(p_txt): ev(t_start, t_end, q, 2)
                ev(t_start, t_end, pre_g + g, 0, True)
            elif HM == 'escrito':   # se escribe la línea y luego la gigante, y se queda
                n = len(p_txt); dp = .5
                for j in range(1, n + 1):
                    a = t_start + dp * (j - 1) / n; b = t_start + dp * j / n if j < n else t_end
                    vis, hid = p_txt[:j], p_txt[j:]
                    if '\n' in p_txt:
                        l0, l1 = p_txt.split('\n'); k0 = len(l0)
                        txt_ = (l0[:j] + ('{\\alpha&HFF&}' + l0[j:] if j < k0 else '')) + '\n' + ((l1[:j - k0 - 1] + '{\\alpha&HFF&}' + l1[max(0, j - k0 - 1):]) if j > k0 else '{\\alpha&HFF&}' + l1)
                    else: txt_ = vis + '{\\alpha&HFF&}' + hid
                    for q in _p(txt_): ev(a, b, q, 2)
                tg = max(t_start + dp, WD[g_w]['ns'] - .4); m = len(g)
                for j in range(1, m + 1):
                    a = tg + .4 * (j - 1) / m; b = tg + .4 * j / m if j < m else t_end
                    ev(a, b, pre_g + g[:j] + '{\\alpha&HFF&}' + g[j:], 0, True)
            else:                   # se construye: cada palabra entra al decirla y se queda
                ws = p_txt.split()
                for j in range(len(ws)):
                    a = WD[p_ids[j]]['ns']; b = WD[p_ids[j + 1]]['ns'] if j + 1 < len(ws) else t_end
                    ev(a, b, pre_p + ' '.join(ws[:j + 1]) + ('{\\alpha&HFF&} ' + ' '.join(ws[j + 1:]) if j + 1 < len(ws) else ''), 2)
                ev(WD[g_w]['ns'], t_end, pre_g + g, 0, True)
            TOPSPEC.append((t_start, t_end))
        # titular ESCRITO para el vídeo (no las palabras dichas): así no repite el subtítulo, como en 8 de 9 referencias
        _g = SUBM['gancho']   # titular ESCRITO para el vídeo; se va antes de que digas la palabra gigante (sin repetir)
        hook_block(_g['peq'], _g['ids'], _g['gigante'], _g['w_gigante'], WD[_g['hasta']]['ns'] - .05, _g.get('modo', 'escrito'))
        USO.append((0, 'gancho', HM))
        def titular_tachado(toks, g_txt, g_w, t_end, tachar, t_tacha):
            """Como Adabelis («ya no paso 3 horas en CapCut»): línea pequeña + gigante detrás de la cabeza; lo que niegas se tacha
            con una raya que se dibuja de izquierda a derecha. toks = [(palabra, índice dicho)], cada una entra al decirla."""
            base, gs = behind(g_txt, WD[g_w]['ns'], t_end, draw_it=False)
            txt = ' '.join(w for w, _ in toks); ps = int(min(.35 * gs, giant_size(txt, 1000, 200, 0, 'P')))
            yp = base - CAP_H * gs - .06 * gs - ps * .36
            for j in range(len(toks)):
                a = WD[toks[j][1]]['ns']; b = WD[toks[j + 1][1]]['ns'] if j + 1 < len(toks) else t_end
                body = ' '.join(w for w, _ in toks[:j + 1]) + ('{\\alpha&HFF&} ' + ' '.join(w for w, _ in toks[j + 1:]) if j + 1 < len(toks) else '')
                ev(a, b, f'{{\\an5\\pos(540,{yp:.0f})\\bord0\\shad0}}' + tag('P', ps, ac(AREA[0])) + body, 2)
            ev(WD[g_w]['ns'], t_end, f'{{\\an2\\pos(540,{base + DESC * gs:.0f})\\bord0\\shad0\\fsp{round(-gs * .04)}}}' + tag('G', gs, ac(AREA[0])) + frase(g_txt), 0, True)
            tw = width(txt, 'P', ps); x = 540 - tw / 2; h = max(6, round(ps * .13))
            for q, (w, _) in enumerate(toks):
                ww = width(w, 'P', ps)
                if q in tachar:
                    x0, x1, y0 = x - 4, x + ww + 4, yp - h / 2 + ps * .06; ms = round((t_tacha - 0) * 0)
                    rect = f'm 0 0 l {x1 - x0:.0f} 0 l {x1 - x0:.0f} {h} l 0 {h}'
                    ev(t_tacha, t_end, f'{{\\an7\\pos({x0:.0f},{y0:.0f})\\bord0\\shad0\\1c{ac(AREA[0])}\\clip({x0:.0f},{y0 - 5:.0f},{x0:.0f},{y0 + h + 5:.0f})'
                       f'\\t(0,220,\\clip({x0:.0f},{y0 - 5:.0f},{x1:.0f},{y0 + h + 5:.0f}))\\p1}}' + rect, 3)
                    t_tacha += .12
                x += ww + width(' ', 'P', ps)
            TOPSPEC.append((WD[toks[0][1]]['ns'], t_end))
        # «ni edits, ni CapCut»: ahora son recortes de papel tachados en efectos.py (mapa: etiquetas)
    elif ESTILO == 'G':   # gigantes al golpe: cada una al decirla, sustituye a la anterior
        behind_seq([(2, 'Editado'), (3, 'Ni un'), (5, 'Segundo'), (12, 'Claude')], s_t(1)[1] + .1)
    else:              # escrito: la línea pequeña va apareciendo y la gigante se escribe al decirla
        P_IDX['no he editado ni un'] = [0, 1, 2, 3, 4]
        r = behind('Segundo', WD[5]['ns'], s_t(0)[1] + .1, draw_it=False)
        base, gs = r; karaoke('no he editado ni un', [0, 1, 2, 3, 4], WD[0]['ns'], s_t(0)[1] + .1, 540, base - CAP_H * gs - 18 - K['peq'] * .5, 'P', K['peq'], AREA[0])
        show('Segundo', WD[5]['ns'], s_t(0)[1] + .1, 'G', 'escrito')
        show('Claude', WD[12]['ns'], s_t(1)[1] + .1, 'G', 'escrito')
    if ESTILO != 'F': behind_seq([(13, 'Ni edits'), (15, 'Ni capcut'), (17, 'Ni nada')], s_t(2)[1] + .2)
    for h in HOOK: SPECIAL[h] = s_t(h)
    USO.append((0, 'gancho', 'detras'))
    if ESTILO == 'F':   # ---- MAPA de este vídeo: momentos especiales elegidos (idea clave, cifra, lista, cierre), ≈1 cada 7 s
        # momentos especiales del mapa (≈1 cada 7-10 s, cada uno con una forma distinta, KIT §0.7)
        def frase_de(w): return next(i for i, ids in enumerate(SENT) if w in ids)
        for _m in SUBM.get('momentos', []):
            f_, si = _m['forma'], frase_de(_m.get('ids', [_m['w']])[0])
            if f_ in ('cursiva', 'gigante'):
                SPECIAL[si] = s_t(si); USO.append((si, f_.replace('gigante', 'grande'), show(_m['texto'], WD[_m['w']]['ns'], s_t(si)[1] + .1, 'C' if f_ == 'cursiva' else 'G', 'aparece', WD[_m.get('fin_w', _m['w'])]['ne'])))
            elif f_ == 'bloque':
                SPECIAL[si] = s_t(si); hook_block(_m['peq'], _m['ids'], _m['texto'], _m['w'], min(s_t(si)[1], WD[_m['w']]['ne'] + 1.5), 'construye'); USO.append((si, 'bloque', 'detras'))
            elif f_ == 'cta':
                SPECIAL[si] = s_t(si); escrita(si, _m['w'], _m['texto']); USO.append((si, 'cta', 'detras'))
            else: USO.append((si, f_, _m.get('como', '')))   # lo hace efectos.py (lista, etc.): solo se apunta
        CUR_F = {}
        for w in SUBM.get('cursivas', []): CUR_F.setdefault(frase_de(w), []).append(w)
    # ---- DETECCIÓN de momentos especiales (voz + texto)
    cands = []
    if ESTILO == 'F': SENT_SKIP = True
    for si, ids in (enumerate(SENT) if ESTILO != 'F' else []):
        if si in HOOK: continue
        txtl = [word(w).lower() for w in ids]
        if 'comenta' in txtl:                        # llamada final: escrita
            w = ids[txtl.index('comenta') + 1]; cands.append((99, si, 'cta', [w])); continue
        starts = [w for w in ids if word(w).lower() in ('si', 'ni')]
        if len(starts) >= 3:                         # lista: cada punto al golpe
            items = []
            for st_ in starts:
                nx = [u for u in range(st_ + 1, min(st_ + 4, ids[-1] + 1)) if word(u).lower() not in ('si', 'ni')][:2]
                if nx: items.append((nx[0], ' '.join(word(u) for u in nx)))
            cands.append((50, si, 'lista', items)); continue
        cont = [w for w in ids if word(w).lower() not in STOPW and len(word(w)) >= 4]
        if not cont: continue
        med = st.median(WD[w]['db'] for w in ids)
        def sc(w):
            dur = WD[w]['ne'] - WD[w]['ns']; lenta = dur / max(1, len(word(w))) / .07        # >1 = más lenta de lo normal
            pausa = (WD[w + 1]['ns'] - WD[w]['ne']) if w + 1 < len(WD) else .3
            v = WD[w]['db'] - med + 3 * (lenta - 1) + (2 if pausa > .12 else 0) + (3 if word(w).lower() in NUMS else 0) + (1 if w == cont[-1] else 0)
            return v
        w = max(cont, key=sc); cands.append((sc(w), si, 'palabra', [w]))
    # elegir: cta y listas siempre; el resto por fuerza, separados ≥7 s (≈1 cada 7-10 s)
    hook_end = s_t(2)[1]
    chosen = [c for c in cands if c[2] in ('cta', 'lista')] if ESTILO != 'F' else []
    for c in sorted([c for c in cands if c[2] == 'palabra'], key=lambda c: -c[0]) if ESTILO != 'F' else []:
        tc = WD[c[3][0]]['ns']
        if tc < hook_end + 3: continue
        if all(abs(tc - WD[d[3][0] if d[2] != 'lista' else d[3][0][0]]['ns']) >= 7 for d in chosen): chosen.append(c)
    chosen.sort(key=lambda c: c[1])
    nword = 0
    for sc_, si, kind, data in chosen:
        t0, t1 = s_t(si); SPECIAL[si] = (t0, t1)
        if kind == 'cta': escrita(si, data[0], word(data[0])); USO.append((si, 'cta', 'detras')); continue
        if kind == 'lista':
            behind_seq(data, t1 + .2); USO.append((si, 'grande', 'detras')); continue
        w = data[0]; txt = word(w); txt = NUMS.get(txt.lower(), txt)
        k = 'C' if nword % 3 == 1 else 'G'               # 2 grandes por cada cursiva grande
        if k == 'C': txt = txt.lower()
        USO.append((si, 'cursiva' if k == 'C' else 'grande', show(txt, WD[w]['ns'], t1 + .1, k, MODE, WD[w]['ne']))); nword += 1
elif ESTILO == 'C':
    hook1();                         SPECIAL[0] = s_t(0)
    cursiva_sola(1, 12, ['Claude']); SPECIAL[1] = s_t(1)
    cursiva_sola(10, 83, ['lo que', 'estás viendo']); SPECIAL[10] = s_t(10)
    golpe(12, 101, 'ENORMES', 'chest'); SPECIAL[12] = s_t(12)
    cursiva_sola(14, 114, ['distinto']); SPECIAL[14] = s_t(14)
    SPECIAL[17] = s_t(17)            # «nunca» en cursiva detrás de la cabeza
    escrita(21, 180, 'EDITA');       SPECIAL[21] = s_t(21)
    CURS.update({1: [], 5: [40], 6: [44], 7: [53], 11: [92], 15: [138], 22: [192]})
else:  # B
    GIANT = {1: [12], 3: [23], 4: [34], 5: [40], 6: [44], 7: [53], 8: [61], 9: [73], 10: [86], 11: [92], 12: [101],
             13: [108], 14: [114], 16: [149], 17: [150], 18: [158], 19: [167], 20: [176], 22: [192]}
    hook1()
    stack(2, [(13, 'NI EDITS'), (15, 'NI CAPCUT'), (17, 'NI NADA')])
    stack(15, [(125, 'FALTA UNA FRASE'), (129, 'REPITO UNA PALABRA'), (133, 'MIRO FUERA')], 84, WD[137]['ns'])
    golpe(15, 137, 'LO PARA')
    escrita(21, 180, 'EDITA')
    for si, g in GIANT.items():
        titular(si, set(g))

# ---------- CAPA 1 (+ capa 3 de diario dentro)
def near_special(t):
    return any(a - 2 <= t <= b + 2 for a, b in SPECIAL.values())
SUB_FS, CUR_FS = K['sub'], K['cur']
import os
ZE = json.load(open(f'zonas_{VAR}.json')) if os.path.exists(f'zonas_{VAR}.json') else {'oculta': [], 'centro': [], 'calla': []}   # lo que piden los efectos
def _cruza(a, b, L): return any(a < y - .05 and b > x + .05 for x, y in L)
# palabras dichas que ya enseña un momento especial (en grande o en su línea pequeña): el subtítulo no las repite
HIDE_W = set()
if ESTILO == 'F':   # lo que ya enseña un titular no se repite en el subtítulo
    for _m in SUBM.get('momentos', []):
        if _m['forma'] in ('cursiva', 'gigante'): HIDE_W |= set(range(_m['w'], _m.get('fin_w', _m['w']) + 1))
        elif _m['forma'] == 'bloque': HIDE_W |= set(_m['ids']) | {_m['w']}
        HIDE_W |= set(_m.get('calla', []))
HIDE_W |= set(ZE['calla'])   # lo que ya pone un efecto tampoco se repite
STOP = set('el la los las un una unos unas de del que y o a en con por para lo le se mi mis su sus es no si ni más muy yo tú me te nos al como este esta esto eso pues'.split())
BLOQ = []   # trozos del subtítulo: [entra, sale, primera palabra, última]
CUR_AUTO = {0: [7, 8]}; last = -99   # gancho: «este vídeo» en cursiva
for si, ids in enumerate(SENT):
    if si in SPECIAL or si in CUR_AUTO: continue
    if WD[ids[0]]['ns'] - last < 5.5: continue
    cand = [w for w in ids if clean(WD[w]['w']).lower() not in STOP and len(clean(WD[w]['w'])) >= 4 and not near_special(WD[w]['ns'])]
    if not cand: continue
    w = max(cand, key=lambda w: WD[w]['db'])        # la que remarca más fuerte
    nxt = w + 1 if w + 1 in ids and clean(WD[w + 1]['w']).lower() not in STOP and not near_special(WD[w + 1]['ns']) and WD[w + 1]['db'] > WD[w]['db'] - 3 else None
    CUR_AUTO[si] = [w] + ([nxt] if nxt else []); last = WD[w]['ns']
def _rooms(si):
    t0, t1 = s_t(si); f = face_at(t0, t1); fr = face_range(t0, t1)
    xl = min(f['x'] - 70, fr['x0'] - 30); xr = max(f['x'] + f['w'] + 70, fr['x1'] + 30)
    return xl, RIGHT - xr
SIDE_FIX = 'L' if sum(1 if _rooms(i)[0] >= _rooms(i)[1] else -1 for i in range(len(SENT))) >= 0 else 'R'   # un solo lado en todo el vídeo, como las referencias
for si, ids in (enumerate(SENT) if ESTILO != 'B' else []):
    t0, t1 = s_t(si); f = face_at(t0, t1); fr = face_range(t0, t1)
    # más hueco que en la v1 (70 px desde la posición habitual) y nunca a menos de 30 px del punto más cercano al que llega
    xl = min(f['x'] - 70, fr['x0'] - 30); xr = max(f['x'] + f['w'] + 70, fr['x1'] + 30)
    left = xl; right = RIGHT - xr
    side = SIDE_FIX if ESTILO == 'F' else ('L' if left >= right else 'R')
    room = (left if side == 'L' else right) if ESTILO == 'F' else max(left, right)
    center = room < 300   # al lado de la cara solo si caben 2 palabras holgadas; si no, centrado debajo (se veían cortadas en el borde)
    maxw = 860 if center else room - 40
    if not center and max(width(clean(WD[w]['w']) + ' ', *(('C', CUR_FS) if w in set(CUR_AUTO.get(si, [])) else ('P', SUB_FS))) for w in ids) > maxw:
        center = True; maxw = 860   # 15-12 (IMG_5643, «herramientas»): si una palabra sola no cabe al lado, la frase va centrada (se salía por el borde)
    cur = set(CUR_F.get(si, [])) if ESTILO == 'F' else set(CUR_AUTO.get(si, [])) if ESTILO in ('A', 'D', 'R', 'G', 'T', 'F') else set(w for w in CURS.get(si, []) if not near_special(WD[w]['ns']))
    # siempre UNA línea (como todas las referencias)
    MAXW_N = 4
    chunks, ch, line_w, lines_n = [], [], 0, 1
    for w in ids:
        k, s = ('C', CUR_FS) if w in cur else ('P', SUB_FS)
        ww = width(clean(WD[w]['w']) + ' ', k, s)
        if ch and (line_w + ww > maxw or len(ch) >= MAXW_N):
            chunks.append(ch); ch, line_w = [], 0
        ch.append(w); line_w += ww
    if ch: chunks.append(ch)
    POS = {}
    for mode in ('C', 'S'):
        if mode == 'C' or center: x, y, an = 540, min(f['y'] + f['h'] * 1.55, BOT - 150), 5
        elif side == 'L': x, y, an = xl, f['y'] + f['h'] * .4, 6
        else: x, y, an = xr, f['y'] + f['h'] * .4, 4
        bw = 300 if an == 5 else maxw
        box = (x - bw / 2, y - 60, x + bw / 2, y + 60) if an == 5 else ((x - bw, y - 60, x, y + 60) if an == 6 else (x, y - 60, x + bw, y + 60))
        col_, _ = pick(t0, t1, box, ['blanco', 'cafe'], 4.5); ccol_, _ = pick(t0, t1, box, ['crema', 'granate'], 3)
        POS[mode] = (x, y, an, col_, ccol_)
    words_only = [[w for w in c if w != '\\N'] for c in chunks]
    for ci, c in enumerate(chunks):
        wo = words_only[ci]
        c_end = WD[words_only[ci + 1][0]]['ns'] if ci + 1 < len(chunks) else (WD[SENT[si + 1][0]]['ns'] if si + 1 < len(SENT) else t1 + .6)
        ca = WD[wo[0]]['ns']
        to_center = center or _cruza(ca, c_end, ZE['centro'])   # un efecto ocupa su lado: pasa al centro
        x, y, an, col, ccol = POS['C' if to_center else 'S']; shadow = col == 'blanco'
        if to_center and not center:   # en el centro cabe más ancho: rehace nada, el trozo ya es de una línea
            pass
        for j, w in enumerate(wo):
            a = WD[w]['ns']; b = WD[wo[j + 1]]['ns'] if j + 1 < len(wo) else c_end
            if an == 5 and any(a < c1 and b > c0 for c0, c1 in CHEST + [tuple(p) for p in ZE.get('pecho', [])]): continue   # nunca texto sobre texto (pastilla del comenta, tarjetas bajadas al pecho)
            if any(a < m1 - .05 and b > m0 + .05 for m0, m1 in MUTE): continue
            if _cruza(a, b, ZE['oculta']): continue   # pantalla sin cara (papel, móvil, antes/después): el efecto enseña las palabras
            parts, sparts = [], []
            for u in c:
                if u == '\\N': parts.append('\\N'); sparts.append('\\N'); continue
                vis = '' if wo.index(u) <= j and u not in HIDE_W else '{\\alpha&HFF&}'   # la palabra que ya sale en grande no se repite
                txt = clean(WD[u]['w'])
                k, s_, cc = ('C', CUR_FS, ccol) if u in cur else ('P', SUB_FS, col)
                parts.append(vis + tag(k, s_, ac(cc)) + txt + ' ')
                sparts.append(vis + tag(k, s_, ac('cafe')) + txt + ' ')
            body = ''.join(parts).replace(' \\N', '\\N').rstrip()
            sbody = ''.join(sparts).replace(' \\N', '\\N').rstrip()
            if shadow:  # sombra chocolate suave: copia difuminada debajo
                sb = sbody.replace('&H00', '&H70')
                ev(a, b, f'{{\\an{an}\\pos({x:.0f},{y + 3:.0f})\\bord0\\shad0\\q2\\blur6}}' + sb, 0)
            ev(a, b, f'{{\\an{an}\\pos({x:.0f},{y:.0f})\\bord0\\shad0\\q2}}' + body, 1)
        BLOQ.append([ca, c_end, wo[0], wo[-1]])

head = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W_}
PlayResY: {H_}
WrapStyle: 2
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Base,Poppins SemiBold,56,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,5,0,0,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
open(f'subs_{VAR}.ass', 'w', encoding='utf-8').write(head + '\n'.join(EV) + '\n')
open(f'detras_{VAR}.ass', 'w', encoding='utf-8').write(head + '\n'.join(EVB) + '\n')
json.dump(BLOQ, open(f'bloques_{VAR}.json', 'w'))
def _fr(w): return next(i for i, ids in enumerate(SENT) if w in ids)
_col = (SUBM or {}).get('color', {'calido': [35, 79], 'oscuro': [93, 93]} if not SUBM else {})
_rng = lambda k: [s_t(_fr(_col[k][0]))[0], s_t(_fr(_col[k][1]))[1]] if k in _col else [0, 0]   # sin petición de color: no cambia
_nun = (SUBM or {}).get('nunca', 150 if not SUBM else None)
json.dump({'nunca': [WD[_nun]['ns'], s_t(_fr(_nun))[1]] if _nun is not None else [0, 0], 'color_alto': AREA[0], 'calido': _rng('calido'), 'oscuro': _rng('oscuro')},
          open('tiempos.json', 'w'))
if ESTILO == 'F':
    json.dump({'arriba': [[0, WD[SUBM['gancho']['hasta']]['ns']]] + [[a, b + .1] for a, b in sorted(TOPSPEC)]}, open(f'especiales_{VAR}.json', 'w'))   # tiempos reales de cada titular
CUR_AUTO = CUR_F if ESTILO == 'F' else CUR_AUTO
json.dump({'uso': USO if ESTILO in ('A', 'D', 'R', 'G', 'T', 'F') else [], 'cursivas': {str(k): [clean(WD[w]['w']) for w in v] for k, v in CUR_AUTO.items()}, 'n_frases': len(SENT), 'special': sorted(SPECIAL)}, open(f'uso_{VAR}.json', 'w', encoding='utf-8'), ensure_ascii=False)
print(len(EV), 'eventos')
