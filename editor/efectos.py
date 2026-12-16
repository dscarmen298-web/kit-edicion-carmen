# efectos.py — motor de efectos del kit de Carmen. Va ENCIMA del sistema de subtítulos, sin cambiarlo.
#   python efectos.py plan   VAR mapa.json   -> zonas_VAR.json (lo que el subtítulo tiene que hacer) + informe
#   python efectos.py render VAR mapa.json   -> IMG_5638_VAR_efx.mp4 (efectos + sonidos encima del vídeo con subtítulos)
# La IA solo escribe el mapa (qué efecto, en qué palabra). Zonas, tamaños, tiempos, adornos y sonidos los pone este programa.
import json, sys, math, subprocess, wave, random
import numpy as np, cv2
from PIL import Image, ImageDraw
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # graf y sonidos viven junto a este programa
NOMBRE = os.environ.get('NOMBRE', 'IMG_5638')   # nombre del vídeo (archivos de salida)
import graf as G
import sonidos as S

MODO, VAR, MAPA = sys.argv[1], sys.argv[2], sys.argv[3]
M = json.load(open(MAPA, encoding='utf-8'))
C = json.load(open('cortes.json', encoding='utf-8')); WD = C['words']; DUR = C['dur']
FACE = [o for o in json.load(open('cara.json')) if 'x' in o]
CROWN = json.load(open('coronilla_multiclass.json')) if os.path.exists('coronilla_multiclass.json') else []
CUR = ['']   # efecto que se está colocando (para saber si es pantalla o lista)
# PANTALLAS (14-12, Carmen): ventanas, capturas, documentos, cifras… van más GRANDES y DETRÁS de la cabeza (para eso está la silueta).
# Las listas de texto también van detrás, pero solo con el borde de abajo tras el pelo: la cabeza nunca tapa una línea.
PANTALLAS = {'herramienta', 'documento', 'captura', 'burbuja', 'cifra', 'notificaciones', 'texto', 'escrito', 'versiones', 'flotantes', 'collage', 'circulo', 'portada', 'nuestro'}


def coronilla(t0, t1):
    cs = [c['crown'] for c in CROWN if t0 - .1 <= c['t'] <= t1]
    return sorted(cs)[len(cs) // 2] if cs else None
W_, H_, FPS = 1080, 1920, 30
TOP = 220   # normas de Pablo 14-12: franjas de Instagram libres: 220 px arriba, 420 abajo, 120 a la derecha
BOTTOM, DERECHA = 1920 - 420, 1080 - 120
LOG = []


def T(w): return WD[w]['ns']
def TE(w): return WD[w]['ne']
def limpio(w): return WD[w]['w'].strip('.,?!¿¡').lower()


def cara(t0, t1):
    fs = [o for o in FACE if t0 - .3 <= o['t'] <= t1 + .3] or FACE
    return dict(x0=min(o['x'] for o in fs), y0=min(o['y'] for o in fs), x1=max(o['x'] + o['w'] for o in fs), y1=max(o['y'] + o['h'] for o in fs))


def frase_fin(t):  # final de la frase en la que cae t (pausa ≥0,35 s o punto)
    for i, w in enumerate(WD):
        if w['ns'] >= t and (w['w'][-1:] in '.?!' or i + 1 == len(WD) or WD[i + 1]['ns'] - w['ne'] >= .35): return w['ne']
    return DUR


_cap = None
def foto(t, grade=None):
    """fotograma del vídeo sin editar (para polaroids, «crudo», versiones)"""
    global _cap
    _cap = _cap or cv2.VideoCapture('limpio.mp4'); _cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000); ok, f = _cap.read()
    f = cv2.cvtColor(f, cv2.COLOR_BGR2RGB).astype(np.float32)
    if grade == 'calido': f *= (1.08, 1.0, .88)
    elif grade == 'oscuro': f = (f - 128) * 1.1 + 100
    elif grade == 'frio': f *= (.92, 1.0, 1.08)
    elif grade == 'bn': f = f.mean(2, keepdims=True).repeat(3, 2)
    return Image.fromarray(np.clip(f, 0, 255).astype(np.uint8))


# ---------------- reservas de zona: una cosa por zona a la vez
OCUP = []  # (zona, t0, t1, quién)
for a, b in json.load(open(f'especiales_{VAR}.json'))['arriba'] if __import__('os').path.exists(f'especiales_{VAR}.json') else []:
    OCUP.append(('arriba', a, b, 'titular'))


def libre(zona, t0, t1):
    return not any(z == zona and t0 < b - .05 and t1 > a + .05 for z, a, b, _ in OCUP)


def reservar(zona, t0, t1, quien, alternativas=()):
    # REGLA DE CARMEN: todo arriba; solo baja si arriba ya hay algo. Si lo de arriba se va enseguida (≤0,7 s) espera y entra arriba;
    # y si lo siguiente entra antes de que acabe, se va justo cuando entra (el paso que viene manda). Así no baja nada sin necesidad.
    if not libre(zona, t0, t1):
        antes = [b for z, a, b, _ in OCUP if z == zona and a <= t0 + .05 < b]
        ini = max(antes) + .1 if antes else t0
        if ini - t0 <= .7:
            sig = [a for z, a, b, _ in OCUP if z == zona and ini < a < t1]
            fin = min(sig) - .05 if sig else t1
            if fin - ini >= 1.2 and libre(zona, ini, fin):
                OCUP.append((zona, ini, fin, quien))
                if ini > t0: LOG.append(f'{quien}: espera {ini - t0:.2f}s y entra arriba')
                if fin < t1: LOG.append(f'{quien}: se va a {fin:.1f}s, cuando entra lo siguiente')
                return (zona, ini, fin)
    for z in (zona,) + tuple(alternativas):
        if libre(z, t0, t1): OCUP.append((z, t0, t1, quien)); return z
    # si choca con un titular, espera a que se vaya (si aún queda tiempo de la idea)
    fin = max(b for z, a, b, _ in OCUP if z == zona and t0 < b and t1 > a) + .1
    if t1 - fin >= 1.2 and libre(zona, fin, t1): OCUP.append((zona, fin, t1, quien)); LOG.append(f'{quien}: espera al titular, entra a {fin:.1f}s'); return (zona, fin)
    LOG.append(f'{quien}: NO entra, su zona está ocupada'); return None


# ---------------- piezas
CAPAS = []   # dict(img, t0, t1, cx, cy, anim, z)
SONIDOS = []  # (t, nombre, ganancia)
OPS = []     # operaciones de fotograma: marco, papel, movil, antes
ZON = {'oculta': [], 'centro': [], 'calla': [], 'zoom': []}
GRAN_SFX = .42


def capa(img, t0, t1, cx, cy, anim='pop', z=1, salida='fade'):
    # LO ARREGLA SOLO (normas de Pablo): nada en las franjas de Instagram. Si una pieza se sale, se mueve; si no cabe, se encoge.
    if not isinstance(img, tuple) and anim not in ('fondo',):
        w, h = img.width, img.height; lim_w, lim_h = DERECHA - 40, BOTTOM - TOP
        if w > lim_w or h > lim_h:
            LOG.append(f'margen: pieza de {w}x{h} encogida para no tapar las franjas de Instagram') if os.environ.get('VER_MARGEN') else None
            r = min(lim_w / w, lim_h / h); img = img.resize((max(1, int(w * r)), max(1, int(h * r)))); w, h = img.width, img.height
        if cx + w / 2 > DERECHA: cx = DERECHA - w / 2
        if cx - w / 2 < 40: cx = 40 + w / 2
        if cy - h / 2 < TOP and z >= 0: cy = TOP + h / 2
        if cy + h / 2 > BOTTOM: cy = BOTTOM - h / 2
    CAPAS.append(dict(img=img if isinstance(img, tuple) else np.asarray(img.convert('RGBA')).astype(np.float32) / 255, t0=t0, t1=t1, cx=cx, cy=cy, anim=anim, z=z, salida=salida, ef=CUR[0]))


def suena(t, n, g=1.0): SONIDOS.append((t, n, g))


def encaja(img, maxw, maxh):
    r = min(1, maxw / img.width, maxh / img.height)
    return img if r >= 1 else img.resize((int(img.width * r), int(img.height * r)), Image.LANCZOS)


def zona_caja(zona, t0, t1):
    f = cara(t0, t1)
    if zona == 'arriba':
        cr = coronilla(t0, t1)
        if CUR[0] in PANTALLAS: y1 = f['y0'] + .3 * (f['y1'] - f['y0'])   # pantalla: baja hasta la frente, detrás de la cabeza
        elif cr is not None: y1 = cr + 30                                    # lista: solo el borde tras el pelo
        else: y1 = f['y0'] - 20
        return 540, TOP, 2 * (DERECHA - 540), max(TOP + 60, y1)
    if zona == 'pecho': return 540, f['y1'] + 120, 2 * (DERECHA - 540), BOTTOM
    if zona == 'lado': return (f['x1'] + 1060) / 2, f['y0'] + 170, 1060 - f['x1'], f['y1'] + 260
    if zona == 'esquina': return 860, 1300, 380, 1700
    raise ValueError(zona)


def colocar(img, zona, t0, t1, ancla='centro'):
    cx, y0, mw, y1 = zona_caja(zona, t0, t1)
    img = encaja(img, mw, y1 - y0); cy = (y0 + y1) / 2 if ancla == 'centro' else y0 + img.height / 2
    return img, cx, cy


def calla_texto(texto, t0, t1):
    """lo que pone el efecto no se repite en el subtítulo (KIT: nunca el mismo texto en dos sitios)"""
    ws = set(texto.lower().replace(',', ' ').split())
    for i, w in enumerate(WD):
        if t0 - .3 <= w['ns'] <= t1 and limpio(i) in ws: ZON['calla'].append(i)


ADN = [0]
def adorno(img_cx, img_cy, img, t0, t1, cual=None):
    """adornos pegados a una pieza (nunca sueltos): 1 de cada 2 piezas, 1-3 por pieza, en una esquina"""
    ADN[0] += 1
    if cual is None and ADN[0] % 2: return
    cual = cual or ['destello', 'asterisco', 'chispas'][(ADN[0] // 2) % 3]
    x1, y0 = img_cx + img.width / 2, img_cy - img.height / 2
    if cual == 'destello':
        capa(G.destello(64), t0 + .12, t1, x1 - 6, y0 + 4, 'brillo', 3); capa(G.destello(38), t0 + .22, t1, x1 + 34, y0 + 46, 'brillo', 3)
    elif cual == 'asterisco': capa(G.asterisco(70, 'granate'), t0 + .12, t1, x1 - 4, y0 + 6, 'gira', 3)
    else: capa(G.chispas(110), t0 + .12, t1, x1 + 6, y0 - 4, 'pop', 3)


import os
BLOQ = json.load(open(f'bloques_{VAR}.json')) if os.path.exists(f'bloques_{VAR}.json') else []


def fin_bloque(w, t0=None, minimo=1.5):
    """el gráfico se va cuando se va el trozo de subtítulo de su última palabra (como ellas: cambia la frase, cambia el gráfico)"""
    t0 = T(w) if t0 is None else t0
    ks = [k for k, b in enumerate(BLOQ) if b[2] <= w <= b[3]]
    if not ks: return None
    k = ks[0]; t1 = BLOQ[k][1]
    while t1 - t0 < minimo and k + 1 < len(BLOQ): k += 1; t1 = BLOQ[k][1]
    return t1


def _ini(e):   # palabra en la que entra un efecto
    w = e.get('w', (e.get('items') or e.get('lineas') or [[None]])[0][0])
    return w[0] if isinstance(w, list) else w
INICIOS = sorted(T(_ini(e)) for e in M['efectos'] if e['tipo'] not in ('zoom', 'partida', 'encima') and _ini(e) is not None)   # partida/encima son la respuesta: la caja de lo que se pide sigue


def fin_de(e, t0, defecto=3.0):
    t1 = _fin_de(e, t0, defecto)
    sig = [s for s in INICIOS if t0 + .9 < s - .05 < t1]   # el que viene manda: este se va justo cuando entra el siguiente
    return min(sig) - .05 if sig else t1


def _fin_de(e, t0, defecto=3.0):
    w = e.get('hasta', max(i for i, x in enumerate(WD) if x['ns'] <= t0 + .01))
    fb = fin_bloque(w, t0)
    if fb: return fb
    if 'hasta' in e: return TE(e['hasta']) + .25
    return min(max(t0 + 2.0, frase_fin(t0) + .3), t0 + defecto + 1)


def ef_etiquetas(e):   # trozo de papel roto con las palabras; lo que niegas se tacha al decirlo (Adabelis), sin cinta
    t0 = T(e['items'][0][0]); t1 = fin_de(e, t0)
    r = reservar(e.get('zona', 'arriba'), t0, t1, 'etiquetas')
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    f = cara(t0, t1); n = len(e['items']); size = 84; lh = 110
    tws = [G.font('P', size).getlength(t) for _, t in e['items']]; pw = int(max(tws) + 120); ph = n * lh + 70
    cy = max(TOP + ph / 2, f['y0'] - 40 - ph / 2)
    hoja = G.papel_roto(pw, ph, 'blanco', 7).rotate(-2, expand=True, resample=Image.BICUBIC)
    capa(hoja, t0, t1, 540, cy, 'pop', 1)
    for k, (w, txt) in enumerate(e['items']):
        y = cy - (n - 1) * lh / 2 + k * lh
        capa(G.texto(txt, size, 'P', 'cafe'), T(w), t1, 540, y, 'pop', 2)
        if 'tacha' in e:
            capa(('trazo', 'tachado', int(tws[k] + 30), 80), T(e['tacha']) + k * .15, t1, 540, y + 4, 'dibuja', 3)
    suena(t0, 'pop', .45)
    if 'tacha' in e: suena(T(e['tacha']), 'barrido', .35)
    calla_texto(' '.join(t for _, t in e['items']), t0, t1)
    for i in e.get('calla', []): ZON['calla'].append(i)


def ef_burbuja(e):     # chat / notificación
    t0 = T(e['w']); t1 = fin_de(e, t0)
    r = reservar(e.get('zona', 'arriba'), t0, t1, 'burbuja', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    z, t0 = (r, t0) if isinstance(r, str) else r
    im, cx, cy = colocar(G.burbuja(e['texto'], e.get('quien', 'tú a Claude'), 860), z, t0, t1)
    capa(im, t0, t1, cx, cy, 'desliza'); suena(t0, 'notificacion'); calla_texto(e['texto'], t0, t1)


def _notis(items, w=900):   # notificaciones apiladas, la más nueva arriba (Yulimar): icono granate, quién, texto y «ahora»
    from PIL import ImageDraw
    nh, gap = 150, 18; H = len(items) * (nh + gap); out = Image.new('RGBA', (w + 60, H + 60), (0, 0, 0, 0))
    for k, (quien, txt) in enumerate(items):
        card = G.tarjeta(w, nh, 'blanco', 34); d = ImageDraw.Draw(card)
        ic = G.tarjeta(78, 78, 'granate', 20); card.alpha_composite(ic, (30, 36)); a_ = G.asterisco(44, 'crema', 8); card.alpha_composite(a_, (30 + (78 - a_.width) // 2, 36 + (78 - a_.height) // 2))
        card.alpha_composite(G.texto(quien, 36, 'P', 'cafe'), (132, 26)); tt = G.texto('ahora', 28, 'P', 'cafe'); tt.putalpha(tt.getchannel('A').point(lambda v: v * 120 // 255))
        card.alpha_composite(tt, (w - tt.width - 30, 30))
        line = txt if G.font('P', 40).getlength(txt) < w - 170 else txt[:int(len(txt) * (w - 200) / G.font('P', 40).getlength(txt))] + '…'
        card.alpha_composite(G.texto(line, 40, 'P', 'cafe'), (132, 78))
        out.alpha_composite(G.shadow(card, 12, (0, 6), 50), (0, k * (nh + gap)))
    return out


def ef_notificaciones(e):   # varias notificaciones que entran una a una y empujan a las de antes (Yulimar «ventas»)
    its = e['items']; t0 = T(its[0][0]) - .05; t1 = fin_de(e, T(its[-1][0]))
    r = reservar(e.get('zona', 'arriba'), t0, t1, 'notificaciones', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    z, t0 = (r, t0) if isinstance(r, str) else r
    ref = _notis([(q, t) for _, q, t in its]); _, cx, cy = colocar(ref, z, t0, t1, 'arriba'); mw = zona_caja(z, t0, t1)[2]
    top = cy - encaja(ref, mw, 2000).height / 2
    for k in range(len(its)):
        a = max(t0, T(its[k][0])); b = T(its[k + 1][0]) if k + 1 < len(its) else t1
        im = encaja(_notis([(q, t) for _, q, t in its[:k + 1]][::-1]), mw, 2000)
        capa(im, a, b, cx, top + im.height / 2, 'desliza' if k == 0 else 'fijo', 1, 'corte' if k + 1 < len(its) else 'fade')
        suena(a, 'barrido' if k == 0 else 'clic', .4 if k == 0 else .3)
    calla_texto(' '.join(t for _, _, t in its), t0, t1)


def _guion(titulo, palabras, marca=None, tacha=0.0, fuera=False, w=900, size=54):
    """tarjeta «tu guion» (Meg): la frase en una línea; la palabra marcada se resalta, se tacha y desaparece. Devuelve (img, x de cada palabra)"""
    from PIL import ImageDraw
    f = G.font('P', size); sp = f.getlength(' '); ws = [p for i, p in enumerate(palabras) if not (fuera and i == marca)]
    idx = [i for i in range(len(palabras)) if not (fuera and i == marca)]
    tw = sum(f.getlength(p) for p in ws) + sp * (len(ws) - 1); W = max(w, int(tw + 90)); H = 190
    card = G.tarjeta(W, H, 'blanco', 30); d = ImageDraw.Draw(card)
    d.rounded_rectangle([30, 26, 66, 62], radius=9, fill=G.col('granate'))
    card.alpha_composite(G.texto(titulo, 30, 'P', 'cafe'), (80, 24)); d.line([(30, 80), (W - 30, 80)], fill=(*G.PAL['cafe'], 25), width=2)
    x = (W - tw) / 2; y = 132; xs = {}
    for p, i in zip(ws, idx):
        pw = f.getlength(p); xs[i] = (x, x + pw)
        if i == marca and not fuera:
            d.rounded_rectangle([x - 8, y - size * .62, x + pw + 8, y + size * .58], radius=10, fill=G.col('crema'))
        d.text((x, y), p, font=f, fill=G.col('cafe'), anchor='lm')
        if i == marca and tacha > 0 and not fuera:
            d.rectangle([x - 6, y - 4, x - 6 + (pw + 12) * min(1, tacha), y + 4], fill=G.col('granate'))
        x += pw + sp
    return G.shadow(card), xs, W


def ef_texto(e):   # EDITAR TOCANDO EL TEXTO (Meg «I don't need coffee»): la frase escrita, el cursor pulsa una palabra y desaparece del guion
    t0 = T(e['w']) - .05; t1 = fin_de(e, t0); tc = T(e['clic'])
    r = reservar(e.get('zona', 'arriba'), t0, t1, 'texto', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    z, t0 = (r, t0) if isinstance(r, str) else r
    pal = e['frase'].split(); m = pal.index(e['quita']); tit = e.get('titulo', 'Tu guion')
    base, xs, W = _guion(tit, pal); _, cx, cy = colocar(base, z, t0, t1, 'arriba'); mw = zona_caja(z, t0, t1)[2]
    sc = min(1, mw / base.width); fases = [(t0, None, 0, False), (tc, m, 0, False)] + [(tc + .12 + .03 * k, m, k / 6, False) for k in range(1, 7)] + [(tc + .45, m, 1, True)]
    for k, (a, mk, ta, fu) in enumerate(fases):
        b = fases[k + 1][0] if k + 1 < len(fases) else t1
        im = encaja(_guion(tit, pal, mk, ta, fu)[0], mw, 2000)
        capa(im, a, b, cx, cy, 'pop' if k == 0 else 'fijo', 1, 'corte' if k + 1 < len(fases) else 'fade')
    pad = 28 + 6   # margen de la sombra
    x0w, x1w = xs[m]; tx = cx - base.width * sc / 2 + (pad + (x0w + x1w) / 2) * sc; ty = cy - base.height * sc / 2 + (pad + 150) * sc
    flecha = G.cursor_flecha(58)
    capa(flecha, max(t0 + .2, tc - .6), tc + .45, tx + 10, ty + 14, ('mueve', tx + 220, ty + 120, tc), 4)
    suena(t0, 'barrido', .4); suena(tc, 'clic', .7)
    calla_texto(e['frase'], t0, t1)


def ef_collage(e):     # varias polaroids que entran al decirlas
    ws = e['w'] if isinstance(e['w'], list) else [e['w']] * len(e['fotos'])
    t0 = T(ws[0]); t1 = fin_de(e, t0)
    z = reservar(e.get('zona', 'arriba'), t0, t1, 'collage', ('pecho',))
    if not z: return
    z = z if isinstance(z, str) else z[0]
    cx, y0, mw, y1 = zona_caja(z, t0, t1); n = len(e['fotos']); pw = min(330, int(mw / max(1, n) * 1.25))
    for k, fo in enumerate(e['fotos']):
        im = G.polaroid(foto(fo['t'], fo.get('color')), pw, fo.get('pie'), [-7, 5, -3, 8][k % 4])
        im = encaja(im, mw, y1 - y0); x = 540 + (k - (n - 1) / 2) * min(pw * .8, (mw - pw) / max(1, n - 1) if n > 1 else 0)
        y = (y0 + y1) / 2 + [-20, 25, -10, 15][k % 4]
        ta = T(ws[k]) if isinstance(e['w'], list) else t0 + k * .18
        capa(im, ta, t1, x, y, 'pop', 1 + k); suena(ta, 'pop' if k == 0 else 'pop_suave', .9)


def ef_captura(e):     # captura flotante (polaroid o ventana)
    t0 = T(e['w']); t1 = fin_de(e, t0)
    r = reservar(e.get('zona', 'arriba'), t0, t1, 'captura', ('lado', 'pecho'))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    z, t0 = (r, t0) if isinstance(r, str) else r
    img = foto(e['t'], e.get('color')) if 't' in e else Image.open(e['img'])
    if img.height > img.width * 1.2: c = cara(e.get('t', t0), e.get('t', t0) + .5); yc = (c['y0'] + c['y1']) / 2; img = img.crop((0, max(0, yc - 500), img.width, min(img.height, yc + 400)))
    if e.get('estilo') == 'ventana': im = G.ventana(img, 860, e.get('titulo'))
    else: im = G.polaroid(img, 300 if z == 'lado' else 360, e.get('pie'), e.get('giro', 6))
    im, cx, cy = colocar(im, z, t0, t1)
    capa(im, t0, t1, cx, cy, 'pop'); suena(t0, 'pop_suave'); adorno(cx, cy, im, t0, t1)
    if z == 'lado' and e.get('lado_sub'): ZON['centro'].append([t0, t1])


def ef_lista(e):       # LISTA. estilo: puntos (por defecto, nota) · [papel quitado 13-12] · carpetas (Yuyi) · palabras (pastillas) · tarjeta (Sharon)
    est = e.get('estilo', 'puntos')
    if est == 'papel':   # quitado por Carmen (13-12): sale como nota con puntos
        if not os.environ.get('PAPEL_SI'): LOG.append('lista: el papel está quitado, sale como nota con puntos'); est = 'puntos'
        else: return lista_papel(e)
    if est == 'carpetas': return lista_carpetas(e)
    if est == 'palabras': return lista_palabras(e)
    if est == 'puntos': return lista_puntos(e)
    t0 = T(e['items'][0][0]); t1 = fin_de(e, t0)
    r = reservar(e.get('zona', 'arriba'), t0, t1, 'lista', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    z = r if isinstance(r, str) else r[0]
    textos = [t for _, t in e['items']]
    for k, (w, _) in enumerate(e['items']):
        a = T(w); b = T(e['items'][k + 1][0]) if k + 1 < len(e['items']) else t1
        im, cx, cy = colocar(G.lista_card(textos, k + 1, e.get('titulo'), 820), z, t0, t1, 'arriba')
        capa(im, a, b, cx, cy, 'pop' if k == 0 else 'fijo', 1, 'corte' if k + 1 < len(e['items']) else 'fade'); suena(a, 'barrido' if k == 0 else 'clic', .5 if k == 0 else .45)   # como Solange: un clic suave por punto
    calla_texto(' '.join(textos), t0, t1)


# ---------- PANTALLA DE PROCESO (Yuyi «Paso 1 de 4»): una ventana fija arriba que va cambiando según lo que explicas
PW, PH = 960, 600   # proporción de la ventana de Yuyi (más ancha que alta, tercio de arriba)


def _icono_app(size=190):   # icono genérico de app: cuadrado granate redondeado con un asterisco crema (no es ningún logo)
    from PIL import ImageDraw
    im = G.canvas(size, size); d = ImageDraw.Draw(im); S3 = G.SS
    d.rounded_rectangle([0, 0, size * S3 - 1, size * S3 - 1], radius=size * .24 * S3, fill=G.col('granate'))
    out = G._down(im); a = G.asterisco(int(size * .62), 'crema', 10); out.alpha_composite(a, ((size - a.width) // 2, (size - a.height) // 2)); return out


def _carpeta(size=200):
    from PIL import ImageDraw
    im = G.canvas(size, int(size * .78)); d = ImageDraw.Draw(im); S3 = G.SS; w, h = size * S3, size * .78 * S3
    d.rounded_rectangle([0, 0, w * .42, h * .3], radius=h * .06, fill=G.col('azul'))
    d.rounded_rectangle([0, h * .12, w, h], radius=h * .08, fill=G.col('azul'))
    d.rounded_rectangle([0, h * .24, w, h], radius=h * .08, fill=(150, 196, 208, 255)); return G._down(im)


def _pantalla_proceso(cab, pan, txt, cursor, hechas=()):
    """dibuja la ventana entera para un instante: cab = texto de la barra, pan = dict de la pantalla, txt = lo escrito hasta ahora"""
    from PIL import ImageDraw
    card = G.tarjeta(PW, PH, 'blanco', 30); d = ImageDraw.Draw(card)
    for i, c in enumerate(('granate', 'crema', 'azul')): d.ellipse([26 + i * 32, 22, 46 + i * 32, 42], fill=G.col(c))
    ct = G.texto(cab, 28, 'P', 'granate'); card.alpha_composite(ct, (PW - ct.width - 30, 16))
    area = G.tarjeta(PW - 28, PH - 78, 'papel', 22); card.alpha_composite(area, (14, 64)); cx, cy = PW // 2, 64 + (PH - 78) // 2
    tipo = pan['tipo']
    def cur(x, y, h):
        if cursor: d.rectangle([x + 4, y - h / 2, x + 8, y + h / 2], fill=G.col('granate'))
    if tipo == 'portada':        # «1 · PASO 1 DE 4 · Configúralo»
        n = G.texto(str(pan['paso']), 260, 'G', 'granate'); card.alpha_composite(n, (150, cy - n.height // 2))
        p = G.texto(f"PASO {pan['paso']} DE {pan['de']}", 34, 'P', 'cafe'); card.alpha_composite(p, (150 + n.width + 40, cy - 80))
        t = _ajusta(pan['texto'], 84, 'G', 'cafe', PW - n.width - 260); card.alpha_composite(t, (150 + n.width + 40, cy - 30))
    elif tipo == 'icono':        # icono de la app con su nombre
        ic = _icono_app(190); card.alpha_composite(ic, (cx - 95, cy - 150))
        t = G.texto(txt, 50, 'P', 'cafe'); card.alpha_composite(t, (cx - t.width // 2, cy + 70)); cur(cx + t.width / 2, cy + 100, 50) if txt else cur(cx, cy + 100, 50)
    elif tipo == 'carpeta':      # carpeta y su nombre que se escribe
        cp = _carpeta(210); card.alpha_composite(cp, (cx - 105, cy - 165))
        if txt or cursor:
            t = G.texto(txt or ' ', 50, 'P', 'cafe'); bx = [cx - t.width / 2 - 16, cy + 50, cx + t.width / 2 + 22, cy + 124]
            if cursor: d.rectangle(bx, fill=G.col('blanco'), outline=G.col('azul'), width=3)
            card.alpha_composite(t, (int(cx - t.width / 2), cy + 56)); cur(cx + t.width / 2, cy + 87, 48) if txt else cur(cx - 6, cy + 87, 48)
    elif tipo == 'carpetas':     # dentro de la carpeta: subcarpetas que aparecen y se escriben
        tt = G.texto(pan.get('dentro', ''), 30, 'P', 'cafe'); card.alpha_composite(tt, (cx - tt.width // 2, 80))
        rows = list(hechas) + ([(txt, True)] if txt is not None else [])
        for k in range(len(pan['items'])):
            y = 140 + k * 120; card.alpha_composite(_carpeta(80), (70, y))
            if k < len(rows):
                s, c = rows[k]; t = G.texto(s or ' ', 52, 'P', 'cafe'); card.alpha_composite(t, (180, y + 4))
                if c and cursor: d.rectangle([180 + (t.width if s else 0) + 4, y + 10, 184 + (t.width if s else 0) + 4, y + 62], fill=G.col('granate'))
    elif tipo == 'mensaje':      # lo que le pides a Claude, escrito
        cb = G.caja_peticion(txt, cursor, 'Claude', 820, 3); cb = encaja(cb, PW - 60, PH - 110); card.alpha_composite(cb, (cx - cb.width // 2, cy - cb.height // 2))
    return G.shadow(card)


def ef_proceso(e):     # PLANTILLA ocasional para tutoriales: e = {w, hasta, paso, de, titulo, pantallas: [{w, tipo, texto|items}]}
    t0 = T(e['w']) - .05; t1 = fin_de(e, t0)
    r = reservar('arriba', t0, t1, 'proceso', ('pecho',))
    if not r: LOG.append('proceso: la zona de arriba está ocupada'); return
    cab = f"Paso {e['paso']} de {e['de']} · {e['titulo']}"
    pans = [dict(w=e['w'], tipo='portada', paso=e['paso'], de=e['de'], texto=e['titulo'])] + e['pantallas']
    estados = []   # (t, pantalla, texto, cursor, hechas)
    for k, p in enumerate(pans):
        ta = T(p['w']); tb = T(pans[k + 1]['w']) if k + 1 < len(pans) else t1
        if p['tipo'] == 'carpetas':
            its = p['items']; hechas = []
            estados.append((ta, p, None, False, ()))
            for j, (w, s) in enumerate(its):
                tw = T(w); m = len(s)
                for c in range(m + 1): estados.append((tw + .45 * c / max(1, m), p, s[:c], True, tuple(hechas)))
                hechas.append((s, False))
            estados.append((T(its[-1][0]) + .5, p, None, False, tuple(hechas)))
        elif p['tipo'] in ('icono', 'carpeta', 'mensaje'):
            s = p['texto']; m = len(s); dur = min(.5 if p['tipo'] != 'mensaje' else max(.8, (tb - ta) * .6), (tb - ta) * .8)
            for c in range(m + 1): estados.append((ta + .12 + dur * c / max(1, m), p, s[:c], c < m or p['tipo'] == 'mensaje', ()))
            if p['tipo'] == 'mensaje': estados.append((min(tb - .1, ta + .12 + dur + .35), p, s, False, ()))
        else: estados.append((ta, p, '', False, ()))
        if k: suena(ta, 'clic', .3)   # Yuyi casi no suena: un toque al cambiar de pantalla
    estados.sort(key=lambda x: x[0])
    f = cara(t0, t1); y_top = TOP + 30; mw = 900; mh = max(300, (f['y0'] + f['y1']) / 2 - y_top)   # Carmen 13-12: siempre DETRÁS de su cabeza (Yuyi)
    ej = encaja(_pantalla_proceso(cab, pans[0], '', False), mw, mh); cx, cy = 540, y_top + ej.height / 2; ult = None
    for k, (ta, p, s, c, h) in enumerate(estados):
        tb = estados[k + 1][0] if k + 1 < len(estados) else t1
        if tb - ta < .01: continue
        im = encaja(_pantalla_proceso(cab, p, s, c, h), mw, mh)
        capa(im, ta, tb, cx, cy, 'pop' if ult is None else 'fijo', -1, 'corte' if k + 1 < len(estados) else 'fade'); ult = 1
    suena(t0, 'barrido', .45)
    for p in pans:
        if p['tipo'] in ('carpeta', 'icono'): calla_texto(p['texto'], T(p['w']), T(p['w']) + 1.5)


def lista_papel(e):    # Solange: la pantalla pasa a papel cuadriculado; arriba el número o el título con su icono;
    # cada punto entra palabra a palabra mientras lo dices y se queda; al acabar la lista vuelve a ti
    t0 = T(e['items'][0][0]) - .05; t1 = fin_de(e, T(e['items'][-1][0]))
    for z in ('arriba', 'lado', 'pecho', 'esquina'): OCUP.append((z, t0, t1, 'lista'))
    its = []
    for k, (w, txt) in enumerate(e['items']):
        n = len(txt.split()); fin = T(e['items'][k + 1][0]) if k + 1 < len(e['items']) else t1
        dur = min(max(.35, TE(w + n - 1) - T(w)) if w + n - 1 < len(WD) else .6, fin - T(w) - .05)
        its.append((T(w), dur, txt))
    OPS.append(dict(op='lista_papel', t0=t0, t1=t1, titulo=e.get('titulo', ''), icono=e.get('icono', 'calendario'), items=its))
    ZON['oculta'].append([t0, t1]); suena(t0, 'barrido', .5)
    for ta, _, _ in its[1:]: suena(ta, 'clic', .4)


def _ventana_carpetas(titulo, filas, w=900):   # ventana clara con filas de carpeta (Yuyi «Editor de vídeo»)
    from PIL import ImageDraw
    lh = 96; H = 92 + lh * max(len(filas), 1) + 20
    card = G.tarjeta(w, H, 'blanco', 30); d = ImageDraw.Draw(card)
    for i, c in enumerate(('granate', 'crema', 'azul')): d.ellipse([28 + i * 34, 26, 50 + i * 34, 48], fill=G.col(c))
    tt = G.texto(titulo, 30, 'P', 'cafe'); card.alpha_composite(tt, ((w - tt.width) // 2, 20))
    d.line([(0, 72), (w, 72)], fill=(*G.PAL['cafe'], 25), width=2)
    for k, (txt, cursor) in enumerate(filas):
        y = 92 + k * lh; car = G.canvas(70, 56); dc = ImageDraw.Draw(car); S3 = G.SS
        dc.rounded_rectangle([0, 6 * S3, 30 * S3, 20 * S3], radius=5 * S3, fill=G.col('azul'))
        dc.rounded_rectangle([0, 14 * S3, 70 * S3, 56 * S3], radius=8 * S3, fill=G.col('azul'))
        dc.rounded_rectangle([0, 20 * S3, 70 * S3, 56 * S3], radius=8 * S3, fill=(150, 196, 208, 255))
        card.alpha_composite(G._down(car), (40, y + 6))
        if txt or cursor:
            ti = G.texto(txt or ' ', 46, 'P', 'cafe'); card.alpha_composite(ti, (136, y + 4))
            if cursor: x = 136 + (ti.width if txt else 0) + 6; d.rectangle([x, y + 14, x + 4, y + 66], fill=G.col('granate'))
    return G.shadow(card)


def lista_carpetas(e):  # Yuyi: ventana arriba; cada punto es una carpeta cuyo nombre se escribe con cursor al decirlo
    t0 = T(e['items'][0][0]) - .25; t1 = fin_de(e, T(e['items'][-1][0]))
    r = reservar('arriba', t0, t1, 'lista', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    z = r if isinstance(r, str) else r[0]
    its = e['items']; n = len(its); pasos = [(t0, [('', False)] * 0)]
    for k, (w, txt) in enumerate(its):
        hechas = [(its[j][1], False) for j in range(k)]; ta = T(w); m = len(txt)
        for c in range(1, m + 1): pasos.append((ta + .4 * (c - 1) / m, hechas + [(txt[:c], True)]))
        pasos.append((ta + .4, hechas + [(txt, False)]))
    ref = _ventana_carpetas(e.get('titulo', 'Lista'), [(t, False) for _, t in its])
    _, cx, cy = colocar(ref, z, t0, t1, 'arriba'); sc = min(1, ref.width / ref.width)
    for k, (ta, filas) in enumerate(pasos):
        tb = pasos[k + 1][0] if k + 1 < len(pasos) else t1
        im = _ventana_carpetas(e.get('titulo', 'Lista'), filas + [('', False)] * (n - len(filas)))
        im = encaja(im, zona_caja(z, t0, t1)[2], 2000)
        capa(im, ta, tb, cx, cy - (ref.height - im.height) / 2 * 0, 'pop' if k == 0 else 'fijo', 1, 'corte' if k + 1 < len(pasos) else 'fade')
    suena(t0, 'barrido', .45)
    for w, _ in its: suena(T(w), 'clic', .35)
    calla_texto(' '.join(t for _, t in its), t0, t1)


def _nota_puntos(titulo, filas, n, w=900):   # nota del móvil: tarjeta blanca, título en negrita, puntos que aparecen y se escriben
    from PIL import ImageDraw
    lh = 92; H = 120 + lh * n + 24
    card = G.tarjeta(w, H, 'blanco', 30); d = ImageDraw.Draw(card)
    d.text((44, 30), titulo, font=G.font('G', 52), fill=G.col('cafe'))
    d.line([(44, 102), (w - 44, 102)], fill=(*G.PAL['cafe'], 22), width=2)
    for k, (txt, cursor) in enumerate(filas):
        cy = 120 + k * lh + lh / 2
        d.ellipse([50, cy - 9, 68, cy + 9], fill=G.col('granate'))
        if txt: d.text((92, cy), txt, font=G.font('P', 46), fill=G.col('cafe'), anchor='lm')
        if cursor:
            x = 92 + (d.textlength(txt, font=G.font('P', 46)) if txt else 0) + 5
            d.rectangle([x, cy - 26, x + 4, cy + 26], fill=G.col('granate'))
    return G.shadow(card)


def lista_puntos(e):    # nota del móvil arriba (mismas proporciones que la ventana de carpetas): cada punto aparece y se escribe al decirlo
    t0 = T(e['items'][0][0]) - .25; t1 = fin_de(e, T(e['items'][-1][0]))
    r = reservar('arriba', t0, t1, 'lista', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    z = r if isinstance(r, str) else r[0]
    its = e['items']; n = len(its); tit = e.get('titulo', 'Notas')
    if isinstance(r, tuple): t0 = r[1]
    pasos = [(t0, [])]
    for k, (w, txt) in enumerate(its):
        hechas = [(its[j][1], False) for j in range(k)]; ta = T(w); m = len(txt)
        pasos.append((ta - .08, hechas + [('', True)]))          # aparece el punto nuevo con el cursor
        for c in range(1, m + 1): pasos.append((ta + .4 * (c - 1) / m, hechas + [(txt[:c], True)]))
        pasos.append((ta + .4, hechas + [(txt, False)]))
    ref = _nota_puntos(tit, [(t, False) for _, t in its], n); _, cx, cy = colocar(ref, z, t0, t1, 'arriba')
    mw = zona_caja(z, t0, t1)[2]
    for k, (ta, filas) in enumerate(pasos):
        tb = pasos[k + 1][0] if k + 1 < len(pasos) else t1
        ta = max(ta, t0)
        if tb <= ta: continue
        capa(encaja(_nota_puntos(tit, filas, n), mw, 2000), ta, tb, cx, cy, 'pop' if ta == t0 else 'fijo', 1, 'corte' if k + 1 < len(pasos) else 'fade')
    suena(t0, 'barrido', .45)
    for w, _ in its: suena(T(w), 'clic', .35)
    calla_texto(' '.join(t for _, t in its), t0, t1)


OSCUROS = ('granate', 'cafe')
PAREJAS = (('granate', 'crema'), ('cafe', 'azul'), ('granate', 'azul'), ('cafe', 'crema'))   # oscuro + claro (13-12, Carmen: ir rotándolas)
_USO_PAREJA = [0]


def _pareja():   # cada vídeo empieza en una pareja distinta (según su nombre) y, si repite, pasa a la siguiente
    import zlib
    k = zlib.crc32(os.environ.get('NOMBRE', '').encode()) + _USO_PAREJA[0]; _USO_PAREJA[0] += 1
    return PAREJAS[k % len(PAREJAS)]


def _apiladas_arriba(items, t0, t1, alterna=False, colores=('granate', 'cafe')):   # «al golpe» (Yulimar): cada palabra cae al decirla y se apila, letra gruesa en granate y café alternos, arriba
    n = len(items); f = cara(t0, t1); hueco = f['y0'] - 40 - (TOP + 10)   # todo por encima de la cabeza, nunca encima
    size = min(118 if n <= 3 else 92, hueco / (n * 1.02 * 1.05)); lh = size * 1.02
    ybase = f['y0'] - 40 - lh * (n - .5)
    for k, (w, txt) in enumerate(items):
        cc = colores[k % 2] if alterna else colores[0]   # Yulimar alterna dos colores; el claro lleva contorno del oscuro para leerse en pared clara
        osc = next((x for x in colores if x in OSCUROS), 'cafe')
        im = G.texto(txt, size, 'G', cc, borde=None if cc in OSCUROS else osc)
        if im.width > 960: im = im.resize((960, int(im.height * 960 / im.width)))
        capa(im, max(T(w), t0), t1, 540, ybase + k * lh, 'desliza', 2); suena(max(T(w), t0), 'clic', .35)


def _pastillas_arriba(items, t0, t1, quien, k_letra='P'):
    """palabras sueltas = pastillas crema con letra granate, arriba, en filas sin pisarse.
    NUNCA texto suelto en cursiva fina sobre el vídeo ni encima del cuerpo (Carmen, 13-12)"""
    ims = [G.shadow(G.pastilla(txt, 58 if k_letra == 'P' else 70, 'crema', 'granate', k_letra).rotate([-3, 2, -2, 3][k % 4], expand=True, resample=Image.BICUBIC), 8, (0, 5), 50) for k, (w, txt) in enumerate(items)]
    filas, fila, ancho = [], [], 0
    for k, im in enumerate(ims):
        if fila and ancho + im.width > 980: filas.append(fila); fila, ancho = [], 0
        fila.append(k); ancho += im.width + 10
    filas.append(fila)
    for r, fila in enumerate(filas):
        tot = sum(ims[k].width for k in fila) + 10 * (len(fila) - 1); x = 540 - tot / 2; y = TOP + 70 + r * 120
        for k in fila:
            w = items[k][0]; capa(ims[k], max(T(w), t0), t1, x + ims[k].width / 2, y, 'pop', 2); suena(max(T(w), t0), 'clic', .35); x += ims[k].width + 10


def lista_palabras(e):  # palabras que se van sumando arriba (Apolonia, Adabelis) — en pastilla, nunca cursiva suelta
    t0 = T(e['items'][0][0]); t1 = fin_de(e, T(e['items'][-1][0]))
    r = reservar('arriba', t0, t1, 'lista', ())
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1
    forma = e.get('forma', 'pastillas')   # palabras sueltas (13-12, Carmen): solo pastillas (Apolonia) o apiladas en dos colores (Yulimar)
    if forma in ('apiladas', 'apiladas2'): _apiladas_arriba(e['items'], t0, t1, True, tuple(e['colores']) if e.get('colores') else _pareja())
    else: _pastillas_arriba(e['items'], t0, t1, 'lista')
    calla_texto(' '.join(t for _, t in e['items']), t0, t1)


def ef_documento(e):   # captura de una guía / documento (sin inventar contenido: líneas de muestra)
    t0 = T(e['w']); t1 = fin_de(e, t0)
    r = reservar(e.get('zona', 'arriba'), t0, t1, 'documento', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    z = r if isinstance(r, str) else r[0]
    card = G.tarjeta(620, 420, 'blanco', 26); card.alpha_composite(G.texto(e['titulo'], 60, 'C', 'granate'), (40, 26))
    from PIL import ImageDraw
    d = ImageDraw.Draw(card)
    for i in range(4):
        y = 140 + i * 66; d.ellipse([40, y, 76, y + 36], fill=G.col('azul')); d.text((58, y + 18), str(i + 1), font=G.font('P', 24), fill=G.col('cafe'), anchor='mm')
        d.rounded_rectangle([96, y + 8, 96 + [420, 360, 450, 300][i], y + 28], radius=10, fill=(*G.PAL['cafe'], 40))
    im = G.shadow(card).rotate(-4, expand=True, resample=Image.BICUBIC)
    im, cx, cy = colocar(im, z, t0, t1); capa(im, t0, t1, cx, cy, 'pop'); suena(t0, 'barrido', .5)
    adorno(cx, cy, im, t0, t1, 'destello'); calla_texto(e['titulo'], t0, t1)


def zona_cierre(e, t0, t1):
    return e.get('zona', 'arriba')   # 13-12, Carmen: como antes (espera al titular y entra arriba; solo baja si no le da tiempo)


def ef_perfil(e):      # «Seguir → Siguiendo»
    t0 = T(e['w']); t1 = fin_de(e, t0, 3)
    r = reservar(zona_cierre(e, t0, t1), t0, t1, 'perfil', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    z = r if isinstance(r, str) else r[0]
    tc = max(T(e.get('clic', e['w'] + 1)) + .2, t0 + .6)   # el clic llega después de que entre la tarjeta
    a, cx, cy = colocar(G.perfil(e.get('usuario', '@carmen_estrategia'), False), z, t0, t1)
    b, _, _ = colocar(G.perfil(e.get('usuario', '@carmen_estrategia'), True), z, t0, t1)
    capa(a, t0, tc, cx, cy, 'desliza', 1, 'corte'); capa(b, tc, t1, cx, cy, 'fijo'); suena(t0, 'barrido', .45); suena(tc, 'clic', .8)
    bx, by = cx + a.width / 2 - 110, cy + 10   # el botón
    CAPAS.append(dict(img=np.asarray(G.cursor_flecha(62)).astype(np.float32) / 255, t0=tc - .5, t1=tc + .5, cx=bx + 26, cy=by + 30, anim=('mueve', bx + 240, by + 260, tc - .05), z=5, salida='fade'))


def ef_cta(e):         # tarjeta de llamada final
    t0 = T(e['w']); t1 = fin_de(e, t0, 3)
    r = reservar(zona_cierre(e, t0, t1), t0, t1, 'cta', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    im, cx, cy = colocar(G.pastilla(e['texto'], 64, 'granate', 'crema'), r if isinstance(r, str) else r[0], t0, t1)
    capa(im, t0, t1, cx, cy, 'pop'); suena(t0, 'pop'); calla_texto(e['texto'], t0, t1)


def _ajusta(txt, size, k, c, maxw):   # texto que se encoge hasta caber
    im = G.texto(txt, size, k, c)
    while im.width > maxw and size > 16: size -= 2; im = G.texto(txt, size, k, c)
    return im


def _cabecera_paso(n, de, titulo, m=None):   # «1.» en cursiva + PASO 1 DE 5 + nombre del paso (Elaine «1. prompting», Yuyi «Paso 1 de 4»)
    num = G.texto(f'{n}.', 190, 'C', 'granate'); lab = G.texto(f'PASO {n} DE {de}' if de else f'PASO {n}', 34, 'P', 'cafe')
    size = 104
    while G.texto(titulo, size, 'P', 'granate').width > 760 and size > 40: size -= 4
    full = G.texto(titulo, size, 'P', 'granate'); tit = G.texto(titulo[:m] if m else titulo, size, 'P', 'granate')
    W = num.width + 10 + max(lab.width, full.width); H = max(num.height, lab.height + full.height)
    im = Image.new('RGBA', (int(W), int(H)), (0, 0, 0, 0))
    im.alpha_composite(num, (0, int((H - num.height) / 2)))
    x = num.width + 10; y = int((H - lab.height - full.height) / 2)
    im.alpha_composite(lab, (x + 6, y + 8)); im.alpha_composite(tit, (x, y + lab.height - 6))
    return im


def ef_paso(e):        # PASO. estilo: cabecera (por defecto) · lista (vuelve la checklist y se marca, Sharon; toma los nombres del resumen) · (por defecto: número en cursiva + nombre, Elaine/Yuyi) · etiqueta («02/05» + nombre, Sharon) · ventana (Yuyi, portada fija)
    est = e.get('estilo', 'cabecera')
    if est == 'etiqueta': return paso_etiqueta(e)
    if est == 'lista': return paso_lista(e)
    if est == 'ventana': return ef_proceso(dict(e, paso=e['n'], de=e.get('de', e['n']), pantallas=e.get('pantallas', [])))
    t0 = T(e['w']) - .05; t1 = fin_de(e, t0, 3)
    r = reservar('arriba', t0, t1, 'paso', ())
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1
    ref = _cabecera_paso(e['n'], e.get('de'), e['titulo']); _, cx, cy = colocar(ref, 'arriba', t0, t1)
    sc = min(1, 1000 / ref.width); m = len(e['titulo']); dur = min(.45, .035 * m)
    for c in range(1, m + 1):   # el número salta y el nombre se escribe
        a = t0 + dur * (c - 1) / m; b = t0 + dur * c / m if c < m else t1
        im = _cabecera_paso(e['n'], e.get('de'), e['titulo'], c)
        if sc < 1: im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
        capa(im, a, b, cx, cy, 'pop' if c == 1 else 'fijo', 2, 'corte' if c < m else 'fade')
    suena(t0, 'clic', .5); calla_texto(e['titulo'], t0, t1)


def paso_etiqueta(e):   # Sharon: pegatina pequeña «02/05» pegada a la etiqueta granate con el nombre. Ocupa poco: cabe con una tarjeta debajo
    t0 = T(e['w']) - .05; t1 = fin_de(e, t0, 3)
    r = reservar('arriba', t0, t1, 'paso', ())
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1
    de = e.get('de'); num = f"{e['n']:02d}/{de:02d}" if de else f"{e['n']:02d}"
    lab = G.shadow(G.pastilla(e['titulo'], 64, 'granate', 'crema').rotate(-3, expand=True, resample=Image.BICUBIC), 8, (0, 5), 50)
    tag = G.pastilla(num, 30, 'crema', 'cafe'); y = TOP + 110
    capa(lab, t0, t1, 540, y, 'pop', 2); capa(tag, t0 + .12, t1, 540 - lab.width / 2 + tag.width / 2 + 40, y - lab.height / 2 + 6, 'pop', 3)
    suena(t0, 'clic', .5); calla_texto(e['titulo'], t0, t1)


def _resumen_pasos(titulos, n_vis, w=1000, filas=None):   # tarjeta con todos los pasos (Yuyi): número granate grande y nombre debajo; >4 pasos van en dos filas
    k = len(titulos); por = k if (k <= 4 or filas != 2) else (k + 1) // 2; filas = (k + por - 1) // por
    g = 14; tw = (w - 32 - g * (por - 1)) // por; th = 220; H = filas * th + (filas - 1) * g + 32
    def lineas(t):
        ws = t.split(); h = (len(ws) + 1) // 2
        return [' '.join(ws)] if len(ws) <= 1 or len(t) <= 9 else [' '.join(ws[:h]), ' '.join(ws[h:])]
    fs = 44
    while fs > 16 and max(G.texto(l, fs, 'P', 'granate').width for t in titulos for l in lineas(t)) > tw - 20: fs -= 2
    card = G.tarjeta(w, H, 'blanco', 30)
    for i in range(min(n_vis, k)):
        fi, co = divmod(i, por); en = por if fi + 1 < filas else k - por * (filas - 1)
        x0 = int(w / 2 - (en * tw + (en - 1) * g) / 2 + co * (tw + g)); y0 = 16 + fi * (th + g)
        card.alpha_composite(G.tarjeta(tw, th, 'crema', 20), (x0, y0))
        num = G.texto(str(i + 1), 100, 'G', 'granate'); card.alpha_composite(num, (x0 + (tw - num.width) // 2, y0 + 2))
        ls = lineas(titulos[i])
        for j, l in enumerate(ls):
            tl = G.texto(l, fs, 'P', 'cafe'); card.alpha_composite(tl, (x0 + (tw - tl.width) // 2, int(y0 + 122 + j * fs * 1.1 + (fs * .55 if len(ls) == 1 else 0))))
    return G.shadow(card)


def _checklist_pasos(titulos, n_vis, actual=0, hechos=0, w=1000):
    """checklist de pasos (Sharon, Solange): un paso por línea; los hechos llevan ✓, el de ahora va resaltado en granate"""
    from PIL import ImageDraw
    k = len(titulos); lh = 76; H = 92 + lh * k + 14
    card = G.tarjeta(w, H, 'crema', 30); d = ImageDraw.Draw(card)
    card.alpha_composite(G.texto(f'{k} PASOS', 32, 'P', 'granate'), (44, 18)); d.line([(44, 76), (w - 44, 76)], fill=(*G.PAL['granate'], 60), width=3)
    for i in range(min(n_vis, k)):
        y = 92 + i * lh; ahora = (i + 1 == actual); hecho = (i < hechos)
        if ahora: d.rounded_rectangle([24, y - 6, w - 24, y + lh - 14], radius=22, fill=G.col('granate'))
        cx, cy = 74, y + (lh - 20) / 2
        if hecho: card.alpha_composite(G.icono('check', 54, 'granate'), (int(cx - 27), int(cy - 27)))
        else:
            d.ellipse([cx - 25, cy - 25, cx + 25, cy + 25], outline=G.col('crema' if ahora else 'granate'), width=4)
            nm = G.texto(str(i + 1), 30, 'P', 'crema' if ahora else 'granate'); card.alpha_composite(nm, (int(cx - nm.width / 2), int(cy - nm.height / 2)))
        tt = _ajusta(titulos[i], 52, 'P', 'crema' if ahora else 'cafe', w - 190)
        if hecho and not ahora: tt.putalpha(tt.getchannel('A').point(lambda v: v * 150 // 255))
        card.alpha_composite(tt, (124, int(cy - tt.height / 2)))
    return G.shadow(card)


def pasos_checklist(e):   # resumen de 5 o más pasos: lista hacia abajo; las líneas entran una a una
    t0 = T(e['w']) - .05; t1 = fin_de(e, t0, 3)
    r = reservar('arriba', t0, t1, 'pasos', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1
    z = r if isinstance(r, str) else r[0]; tit = e['titulos']; k = len(tit)
    _, cx, cy = colocar(_checklist_pasos(tit, k), z, t0, t1); mw, mh = zona_caja(z, t0, t1)[2], zona_caja(z, t0, t1)[3] - zona_caja(z, t0, t1)[1]
    for i in range(k):
        a = t0 + .14 * i; b = t0 + .14 * (i + 1) if i + 1 < k else t1
        capa(encaja(_checklist_pasos(tit, i + 1), mw, mh), a, b, cx, cy, 'pop' if i == 0 else 'fijo', 1, 'corte' if i + 1 < k else 'fade')
    suena(t0, 'barrido', .45)


def paso_lista(e):    # cada paso: vuelve la checklist, el anterior se marca ✓ y el de ahora se resalta (Sharon)
    t0 = T(e['w']) - .05; t1 = fin_de(e, t0, 3)
    r = reservar('arriba', t0, t1, 'paso', ())
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1
    tit = e.get('titulos') or next((x['titulos'] for x in M['efectos'] if x['tipo'] == 'pasos'), None)   # los nombres salen del resumen: no se repiten en el mapa
    if not tit: LOG.append('paso lista: falta el resumen de pasos, va con cabecera'); return ef_paso(dict(e, estilo='cabecera'))
    n = e['n']; k = len(tit)
    _, cx, cy = colocar(_checklist_pasos(tit, k, n, n - 1), 'arriba', t0, t1); z = zona_caja('arriba', t0, t1); mw, mh = z[2], z[3] - z[1]
    capa(encaja(_checklist_pasos(tit, k, n, max(0, n - 2)), mw, mh), t0, t0 + .35, cx, cy, 'pop', 1, 'corte')   # entra con el anterior aún sin marcar
    capa(encaja(_checklist_pasos(tit, k, n, n - 1), mw, mh), t0 + .35, t1, cx, cy, 'fijo', 1, 'fade')
    suena(t0, 'pop_suave', .5)
    if n > 1: suena(t0 + .35, 'clic', .6)
    calla_texto(tit[n - 1], t0, t1)


def ef_pasos(e):       # RESUMEN DE PASOS al decir «son N pasos». estilo: casillas (hasta 4, en una fila, Yuyi) · checklist (5 o más, Sharon/Solange)
    if e.get('estilo', 'checklist' if len(e['titulos']) >= 5 else 'casillas') == 'checklist': return pasos_checklist(e)
    t0 = T(e['w']) - .05; t1 = fin_de(e, t0, 3)
    r = reservar('arriba', t0, t1, 'pasos', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1
    z = r if isinstance(r, str) else r[0]; tit = e['titulos']; k = len(tit)
    ref = _resumen_pasos(tit, k, filas=e.get('filas')); im0, cx, cy = colocar(ref, z, t0, t1); sc = im0.width / ref.width
    for i in range(k):
        a = t0 + .16 * i; b = t0 + .16 * (i + 1) if i + 1 < k else t1
        im = _resumen_pasos(tit, i + 1, filas=e.get('filas'))
        if sc != 1: im = im.resize((int(im.width * sc), int(im.height * sc)), Image.LANCZOS)
        capa(im, a, b, cx, cy, 'pop' if i == 0 else 'fijo', 1, 'corte' if i + 1 < k else 'fade')
    suena(t0, 'barrido', .45)


def ef_cabecera(e):    # cabecera fija en lo alto durante un tramo
    t0, t1 = T(e['w']), TE(e['hasta']) + .2
    capa(G.etiqueta(e['texto'], 54, 'crema', 'granate', 'P', -1), t0, t1, 540, TOP + 20, 'desliza', 4)


def ef_cifra(e):       # cifra o resultado grande con etiqueta
    t0 = T(e['w']); t1 = fin_de(e, t0)
    r = reservar(e.get('zona', 'arriba'), t0, t1, 'cifra', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    z = r if isinstance(r, str) else r[0]
    def _card(txt):
        card = G.tarjeta(560, 330, 'crema', 30); card.alpha_composite(G.texto(e['etiqueta'].upper(), 32, 'P', 'granate'), (40, 30))
        big = G.texto(txt, 190, 'G', 'cafe'); big = encaja(big, 500, 230); card.alpha_composite(big, (36, 80)); return G.shadow(card)
    im, cx, cy = colocar(_card(e['texto']), z, t0, t1)
    if 'desde' in e and str(e['texto']).isdigit():   # DEMOSTRACIÓN (15-12): «anima un número que suba de 0 a 62» → el número cuenta de verdad
        a, b = int(e['desde']), int(e['texto']); dur = min(e.get('cuenta', 1.0), (t1 - t0) * .6); k = 14; ts = [t0 + dur * (i / k) ** .6 for i in range(k + 1)]
        for i in range(k):
            capa(_card(str(round(a + (b - a) * i / k))), ts[i], ts[i + 1], cx, cy, 'pop' if i == 0 else 'fijo', 1, 'corte'); suena(ts[i], 'clic', .25) if i % 3 == 0 else None
        capa(im, ts[-1], t1, cx, cy, 'fijo'); suena(ts[-1], 'pop')
    else:
        capa(im, t0, t1, cx, cy, 'pop'); suena(t0, 'pop')
    adorno(cx, cy, im, t0, t1, 'asterisco')
    calla_texto(e['texto'] + ' ' + e['etiqueta'], t0, t1)


def ef_palabras(e):    # palabras que se suman (Apolonia): arriba, en pastilla. Antes iban en cursiva fina junto a la cabeza: PROHIBIDO
    return lista_palabras(e)


# ---------- LO NUESTRO: cuando nombra algo de su marca, se enseña LO DE VERDAD (Meg enseña su app, Elaine su web, Yuyi sus carpetas)
def _tarjeta_marca(cual, k_vis, titulo, img=None, w=900):
    from PIL import ImageDraw
    if cual == 'web':
        return G.ventana(img, w, titulo)
    card = G.tarjeta(w, 330, 'blanco', 30); d = ImageDraw.Draw(card)
    tt = G.texto(titulo, 34, 'P', 'granate'); card.alpha_composite(tt, (40, 24))
    if cual == 'colores':   # su paleta real, círculo a círculo, con su código
        cs = ['granate', 'crema', 'azul', 'cafe', 'papel']
        for i, c in enumerate(cs[:k_vis]):
            x = 40 + i * 168; d.ellipse([x + 4, 100, x + 144, 240], fill=G.col(c), outline=(*G.PAL['cafe'], 40), width=3)
            hx = '#%02X%02X%02X' % G.PAL[c]; ht = G.texto(hx, 26, 'P', 'cafe'); card.alpha_composite(ht, (x + 74 - ht.width // 2, 260))
    elif cual == 'letras':  # sus tres letras: «Aa» en cada una (la cursiva va sobre la tarjeta, nunca suelta)
        fs = [('G', 'Inter Tight'), ('P', 'Poppins'), ('C', 'Instrument Serif')]
        for i, (k, nm) in enumerate(fs[:k_vis]):
            x = 40 + i * 280; aa = G.texto('Aa', 130, k, 'granate' if k != 'P' else 'cafe'); card.alpha_composite(aa, (x + 120 - aa.width // 2, 90))
            nt = G.texto(nm, 26, 'P', 'cafe'); card.alpha_composite(nt, (x + 120 - nt.width // 2, 270))
    elif cual == 'pegatinas':   # sus adornos del kit
        ps = [G.destello(120), G.asterisco(120, 'granate'), G.chispas(150), G.etiqueta('crudo', 44, 'azul', 'cafe', 'P', 4), G.pastilla('comenta', 36, 'granate', 'crema')]
        for i, im in enumerate(ps[:k_vis]):
            x = 40 + i * 168; im = encaja(im, 160, 150); card.alpha_composite(im, (x + 80 - im.width // 2, 190 - im.height // 2))
    return G.shadow(card)


def ef_nuestro(e):     # LO NUESTRO. items [[w, "colores"|"letras"|"pegatinas"|"web"], …]; cada tarjeta entra al decirlo y deja paso a la siguiente
    its = e['items']; t0 = T(its[0][0]) - .05; t1 = fin_de(e, T(its[-1][0]))
    r = reservar('arriba', t0, t1, 'nuestro', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1
    z = r if isinstance(r, str) else r[0]
    tits = {'colores': 'Mis colores', 'letras': 'Mis letras', 'pegatinas': 'Mis pegatinas', 'web': e.get('titulo', 'Mi web')}
    for k, (w, cual) in enumerate(its):
        a = max(t0, T(w) - .05); b = T(its[k + 1][0]) - .05 if k + 1 < len(its) else t1
        img = None
        if cual == 'web':
            if not os.path.exists(e.get('img', '')): LOG.append('nuestro: falta la captura de la web, no se enseña'); continue
            img = Image.open(e['img']).convert('RGB')
        n = 1 if cual == 'web' else 5; pasos = [a + min(.09 * i, (b - a) * .5 / n * i) for i in range(n)]
        for i, pa in enumerate(pasos):
            pb = pasos[i + 1] if i + 1 < n else b
            im, cx, cy = colocar(_tarjeta_marca(cual, i + 1, tits[cual], img), z, t0, t1)
            capa(im, pa, pb, cx, cy, 'pop' if i == 0 else 'fijo', 1, 'fade' if (i + 1 == n and k + 1 == len(its)) else 'corte')
        suena(a, 'clic' if k else 'barrido', .35 if k else .4)
    calla_texto(' '.join(c for _, c in its), t0, t1)


def ef_trazo(e):       # subrayado / círculo / flecha en un punto concreto
    t0 = T(e['w']); t1 = fin_de(e, t0, 2)
    capa(('trazo', e['forma'], e.get('ancho', 380), e.get('alto', 120)), t0, t1, e['x'], e['y'], 'dibuja', 3); suena(t0, 'trazo')


def ef_imagen(e):      # meme o pegatina desde un archivo, en la esquina
    t0 = T(e['w']); t1 = fin_de(e, t0, 2.5)
    if not reservar('esquina', t0, t1, 'imagen'): return
    im = encaja(Image.open(e['img']).convert('RGBA'), 300, 300); capa(G.shadow(im, 8, (0, 5), 60).rotate(5, expand=True), t0, t1, 860, 1420, 'pop'); suena(t0, 'pop')


def ef_zoom(e):        # zoom en el corte (se hace en el montaje, a la vez sobre vídeo y silueta)
    t0 = T(e['w']) - .03; t1 = TE(e['hasta']) if 'hasta' in e else frase_fin(t0)
    f = cara(t0, t1); ZON['zoom'].append([round(t0, 3), round(t1, 3), e.get('escala', 1.1), (f['x0'] + f['x1']) / 2, (f['y0'] + f['y1']) / 2])


def ef_marco(e):       # lienzo de marca: el vídeo se encoge en un marco (el subtítulo va con la cara, dentro)
    t0 = T(e['w']); t1 = fin_bloque(e['hasta'], t0) or TE(e['hasta']) + .2
    for z in ('arriba', 'lado', 'pecho', 'esquina'):
        if not libre(z, t0, t1): LOG.append(f'marco: ojo, {z} ocupada')
        OCUP.append((z, t0, t1, 'marco'))
    OPS.append(dict(op='marco', t0=t0, t1=t1, cabecera=e.get('cabecera'), crudo=e.get('crudo', True), fondo=e.get('fondo', 'puntos')))
    suena(t0, 'barrido'); suena(t1 - .25, 'barrido', .7)


def ef_movil(e):
    t0 = T(e['w']); t1 = TE(e['hasta']) + .2
    for z in ('arriba', 'lado', 'pecho', 'esquina'): OCUP.append((z, t0, t1, 'movil'))
    OPS.append(dict(op='movil', t0=t0, t1=t1)); ZON['oculta'].append([t0, t1]); suena(t0, 'barrido')


def ef_antes(e):
    t0 = T(e['w']); t1 = TE(e['hasta']) + .2
    for z in ('arriba', 'lado', 'pecho', 'esquina'): OCUP.append((z, t0, t1, 'antes'))
    OPS.append(dict(op='antes', t0=t0, t1=t1, a=e.get('a', 'antes'), b=e.get('b', 'después'))); ZON['oculta'].append([t0, t1]); suena(t0, 'barrido')


def _toma(e, t0, t1):   # otra toma de la grabación original (segundos del original), para las demostraciones
    if 'toma' not in e or not os.environ.get('ORIGINAL'): return None
    return dict(seg=float(e['toma']), dur=round(t1 - t0 + .5, 2), arch=f"toma_{e['w']}.mp4")


def ef_partida(e):     # DEMOSTRACIÓN (15-12): «divide la pantalla y muestra dos tomas» → la pantalla se parte EN GRANDE con su barra
    t0 = T(e['w']); t1 = TE(e['hasta']) + .2
    for z in ('lado', 'pecho', 'esquina'): OCUP.append((z, t0, t1, 'partida'))
    OPS.append(dict(op='partida', t0=t0, t1=t1, a=e.get('a', 'toma 1'), b=e.get('b', 'toma 2'), toma=_toma(e, t0, t1)))
    ZON['oculta'].append([t0, t1]); suena(t0, 'barrido')


def ef_encima(e):      # DEMOSTRACIÓN (15-12): «pon un vídeo encima de este» → otra toma entra en una ventana a su lado
    t0 = T(e['w']); t1 = TE(e['hasta']) + .2
    OCUP.append(('lado', t0, t1, 'encima'))
    OPS.append(dict(op='encima', t0=t0, t1=t1, toma=_toma(e, t0, t1), lado=e.get('lado', 'derecha'))); suena(t0, 'barrido', .7)


def ef_papel(e):       # pantalla de papel: sale la cara, las palabras se colocan en la pantalla
    t0 = T(e['w']); t1 = TE(e['hasta']) + .2
    for z in ('arriba', 'lado', 'pecho', 'esquina'): OCUP.append((z, t0, t1, 'papel'))
    OPS.append(dict(op='papel', t0=t0, t1=t1, numero=e.get('numero'), icono=e.get('icono', 'calendario'), items=[(T(w), t) for w, t in e['items']]))
    ZON['oculta'].append([t0, t1]); suena(t0, 'barrido')
    for w, _ in e['items']: suena(T(w), 'pop_suave')


def ef_portada(e):
    t0 = T(e['w']); t1 = fin_de(e, t0)
    r = reservar(e.get('zona', 'arriba'), t0, t1, 'portada', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    im, cx, cy = colocar(G.portada(foto(e['t']), e.get('nombre', 'CARMEN'), e.get('linea', 'edición sin editar'), 560), r if isinstance(r, str) else r[0], t0, t1)
    capa(im, t0, t1, cx, cy, 'pop'); suena(t0, 'pop'); adorno(cx, cy, im, t0, t1, 'destello')


def ef_circulo(e):
    t0 = T(e['w']); t1 = fin_de(e, t0)
    r = reservar(e.get('zona', 'arriba'), t0, t1, 'circulo', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    im, cx, cy = colocar(G.circulo_texto(foto(e['t']), e['texto'], 360), r if isinstance(r, str) else r[0], t0, t1)
    capa(im, t0, t1, cx, cy, 'gira_entra'); suena(t0, 'pop')


def _barra_ventana(card, titulo, oscuro=False):
    from PIL import ImageDraw
    d = ImageDraw.Draw(card)
    for i, c in enumerate(('granate', 'crema', 'azul')): d.ellipse([28 + i * 34, 24, 50 + i * 34, 46], fill=G.col(c))
    card.alpha_composite(G.texto(titulo, 30, 'P', 'crema' if oscuro else 'cafe'), (140, 16)); return d


def _herr_escribe(titulo, filas, w=880):   # Arianmy «Whisper»: tus palabras salen con su segundo mientras las dices
    card = G.tarjeta(w, 120 + 64 * 6, 'cafe', 30); _barra_ventana(card, titulo, True)
    for k, (t, pal, nueva) in enumerate(filas[-6:]):
        card.alpha_composite(G.texto(f'[{t:5.2f}]', 40, 'P', 'azul'), (40, 86 + k * 64))
        card.alpha_composite(G.texto(f'"{pal}"', 40, 'P', 'crema' if not nueva else 'azul'), (230, 86 + k * 64))
    return G.shadow(card)


def _herr_corta(titulo, fotos, tachadas, w=920):   # tira de fotogramas; los trozos que sobran se tachan y se apagan
    from PIL import ImageDraw
    n = len(fotos); tw = (w - 60 - 14 * (n - 1)) // n; th = int(tw * 16 / 9)
    card = G.tarjeta(w, th + 150, 'blanco', 30); d = _barra_ventana(card, titulo)
    for k, f in enumerate(fotos):
        x = 30 + k * (tw + 14); y = 80; card.paste(f.resize((tw, th)), (x, y))
        if k in tachadas:
            card.alpha_composite(Image.new('RGBA', (tw, th), (255, 255, 255, 170)), (x, y))
            d.line([(x + 6, y + 6), (x + tw - 6, y + th - 6)], fill=G.col('granate'), width=8)
            fu = G.texto('fuera', 26, 'P', 'granate'); card.alpha_composite(fu, (x + (tw - fu.width) // 2, y + th + 10))
    return G.shadow(card)


def _herr_camara(titulo, f, ok):   # «mira si miro a cámara»: recuadro en tu cara y la marca cuando lo cumples
    from PIL import ImageDraw
    w = f.width + 60; H = f.height + 100; card = G.tarjeta(w, H, 'blanco', 30); d = _barra_ventana(card, titulo)
    card.paste(f, (30, 76)); x0, y0, x1, y1 = 30 + f.width * .36, 76 + f.height * .1, 30 + f.width * .64, 76 + f.height * .62
    for ax, ay, dx, dy in ((x0, y0, 1, 1), (x1, y0, -1, 1), (x0, y1, 1, -1), (x1, y1, -1, -1)):
        d.line([(ax, ay), (ax + dx * 40, ay)], fill=G.col('granate'), width=7); d.line([(ax, ay), (ax, ay + dy * 40)], fill=G.col('granate'), width=7)
    if ok:
        pl = G.pastilla('mirando a cámara', 32, 'granate', 'crema'); card.alpha_composite(pl, ((w - pl.width) // 2, H - pl.height - 34))
    return G.shadow(card)


def _herr_barra(titulo, linea, p, w=880):   # Arianmy «render»: la herramienta trabajando, barra que se llena
    from PIL import ImageDraw
    card = G.tarjeta(w, 300, 'cafe', 30); d = _barra_ventana(card, titulo, True)
    card.alpha_composite(G.texto(linea, 40, 'P', 'crema'), (40, 90))
    d.rounded_rectangle([40, 190, w - 40, 226], radius=18, fill=(*G.PAL['crema'], 60))
    if p > 0: d.rounded_rectangle([40, 190, 40 + (w - 80) * p, 226], radius=18, fill=G.col('azul'))
    pc = G.texto(f'{int(p * 100)} %', 32, 'P', 'azul'); card.alpha_composite(pc, (w - 40 - pc.width, 236))
    return G.shadow(card)


def _herr_icono(nombre, hace, w=860):   # Yuyi: icono de la app (su inicial en tus colores, nunca su logo) + nombre + lo que hace
    from PIL import ImageDraw
    card = G.tarjeta(w, 400, 'crema', 30); ic = G.tarjeta(170, 170, 'granate', 40)
    ImageDraw.Draw(ic).text((85, 88), nombre[0].upper(), font=G.font('G', 110), fill=G.col('crema'), anchor='mm')
    card.alpha_composite(G.shadow(ic, 8, (0, 5), 50), ((w - ic.width - 32) // 2 + 2, 20))
    nm = _ajusta(nombre, 56, 'P', 'cafe', w - 80); card.alpha_composite(nm, ((w - nm.width) // 2, 236))
    if hace: hc = _ajusta(hace, 34, 'P', 'granate', w - 80); card.alpha_composite(hc, ((w - hc.width) // 2, 318))
    return G.shadow(card)


def ef_herramienta(e):  # HERRAMIENTA: cuando la nombras o describes lo que hace.
    # estilo: accion (por defecto; hace = escribe · corta · camara · barra · teclea) · icono · captura
    est = e.get('estilo', 'icono' if e.get('nombre') and not e.get('hace') else 'accion')
    if est == 'captura': return ef_captura(dict(e, estilo='ventana'))
    t0 = T(e['w']); t1 = fin_de(e, t0, 3.5)
    r = reservar('arriba', t0, t1, 'herramienta', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1
    z = r if isinstance(r, str) else r[0]
    titulo = e.get('titulo') or e.get('nombre') or e.get('texto', '')
    hace = e.get('hace', 'teclea')
    def pon(k, a, b, im, ultimo):
        im, cx, cy = colocar(im, z, t0, t1); capa(im, a, b, cx, cy, 'pop' if k == 0 else 'fijo', 1, 'fade' if ultimo else 'corte')
    if est == 'icono':
        pon(0, t0, t1, _herr_icono(e['nombre'], e.get('texto', '')), True); suena(t0, 'pop_suave', .7)
        calla_texto(e['nombre'] + ' ' + e.get('texto', ''), t0, t1); return
    if hace == 'escribe':
        ws = [i for i, x in enumerate(WD) if t0 <= x['ns'] < t1 - .1] or [e['w']]; filas = []
        pon(0, t0, T(ws[0]) if T(ws[0]) > t0 + .02 else t0 + .02, _herr_escribe(titulo, []), False)
        for k, i in enumerate(ws):
            filas = [(f[0], f[1], False) for f in filas] + [(WD[i]['ns'], palabra(i).lower(), True)]
            pon(1, max(t0 + .02, T(i)), T(ws[k + 1]) if k + 1 < len(ws) else t1, _herr_escribe(titulo, filas), k + 1 == len(ws))
        suena(t0, 'barrido', .4)
    elif hace == 'corta':
        fotos = [foto(DUR * (k + .5) / 6).resize((216, 384)) for k in range(6)]; dur = t1 - t0
        for k, (a, tach) in enumerate(((t0, ()), (t0 + dur * .3, (1,)), (t0 + dur * .55, (1, 4)))):
            b = (t0 + dur * .3, t0 + dur * .55, t1)[k]; pon(k, a, b, _herr_corta(titulo, fotos, tach), k == 2)
            if k: suena(a, 'clic', .5)
        suena(t0, 'barrido', .4)
    elif hace == 'camara':
        f = foto((t0 + t1) / 2); c = cara(t0, t1); m = 120
        cx_, cy_ = (c['x0'] + c['x1']) / 2, (c['y0'] + c['y1']) / 2; f = f.crop((int(cx_ - 420), int(cy_ - 330), int(cx_ + 420), int(cy_ + 270))).resize((840, 600))
        tc = t0 + min(1.0, (t1 - t0) * .45)
        pon(0, t0, tc, _herr_camara(titulo, f, False), False); pon(1, tc, t1, _herr_camara(titulo, f, True), True)
        suena(t0, 'pop_suave', .7); suena(tc, 'clic', .5)
    elif hace == 'barra':
        n = 14; dur = (t1 - t0) * .8
        for k in range(n + 1):
            a = t0 + dur * k / n; b = t0 + dur * (k + 1) / n if k < n else t1
            pon(k, a, b, _herr_barra(titulo, e.get('linea', e.get('texto', '')), k / n), k == n)
        suena(t0, 'barrido', .4); suena(t0 + dur, 'clic', .5)
    else:   # teclea: el texto se escribe solo en la caja de chat de Claude (la misma que «pedir a la IA»), y se envía
        txt = e['texto']; n = len(txt); dur = min(1.4, .05 * n); pasos = 12; quien = e.get('titulo', 'Claude')
        for k in range(pasos + 1):
            a = t0 + dur * k / pasos; b = t0 + dur * (k + 1) / pasos if k < pasos else t1
            pon(k, a, b, G.caja_peticion(txt[:round(n * k / pasos)], k < pasos, quien, 900), k == pasos)
        suena(t0 + dur, 'clic', .4)
    calla_texto(e.get('texto', ''), t0, t1)


def ef_plano(e):       # cambio de plano para el cierre: necesita una toma extra
    import os
    if not os.path.exists(e.get('clip', '')): LOG.append('plano: falta la toma extra, no se hace'); return
    OPS.append(dict(op='plano', t0=T(e['w']), t1=TE(e['hasta']) + .2, clip=e['clip'])); suena(T(e['w']), 'barrido')


def palabra(i):
    w = WD[i]['w'].strip('.,?!¿¡'); return {'Cloud': 'Claude'}.get(w, w)


def ef_escrito(e):     # lo que le pides a Claude se ESCRIBE en una caja, letra a letra mientras lo dices (Yuyi, Sharon)
    lineas = e['lineas']; t0 = T(lineas[0][0]); t1 = fin_de(e, t0)
    r = reservar(e.get('zona', 'arriba'), t0 - .25, t1, 'escrito', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    z = r if isinstance(r, str) else r[0]
    hechas, pasos = [], []
    for a, b in lineas:
        cur = ''
        for i in range(a, b + 1):
            w = palabra(i); w = w[0].lower() + w[1:] if i == a else w; ns, ne = WD[i]['ns'], max(WD[i]['ne'], WD[i]['ns'] + .12)
            for k in range(1, len(w) + 1):
                ta = ns + (ne - ns) * (k - 1) / len(w); pasos.append((ta, '\n'.join(hechas + [(cur + ' ' + w[:k]).strip()]), k == 1))
            cur = (cur + ' ' + w).strip()
        hechas.append(cur)
    teclas = ['tecla1', 'tecla2', 'tecla3', 'tecla4']
    vacio = G.caja_peticion('', True, e.get('quien', 'Claude'), 900)
    im0, cx, cy = colocar(vacio, z, t0, t1)
    capa(vacio, t0 - .25, pasos[0][0], cx, cy, 'pop', 1, 'corte'); suena(t0 - .25, 'barrido', .5)
    for k, (ta, txt, nueva) in enumerate(pasos):
        tb = pasos[k + 1][0] if k + 1 < len(pasos) else t1
        im = G.caja_peticion(txt.replace('\n', ' '), True, e.get('quien', 'Claude'), 900); im = encaja(im, *zona_caja(z, t0, t1)[2:3], zona_caja(z, t0, t1)[3] - zona_caja(z, t0, t1)[1]) if False else im
        capa(im, ta, tb, cx, cy + (im.height - vacio.height) / 2, 'fijo', 1, 'corte' if k + 1 < len(pasos) else 'fade')
        pass   # escribir va en silencio (Yuyi, Elaine, Apolonia); solo suena el clic de enviar
    suena(pasos[-1][0] + .2, 'clic', .6)   # enviar
    for a, b in lineas: ZON['calla'].extend(range(a, b + 1))


def ef_versiones(e):   # versiones de vídeo que parecen versiones: reels que se reproducen, uno al lado del otro (Meg, Adabelis)
    t0 = T(e['w']); t1 = fin_de(e, t0)
    r = reservar(e.get('zona', 'arriba'), t0, t1, 'versiones', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    z = r if isinstance(r, str) else r[0]; cx, y0, mw, y1 = zona_caja(z, t0, t1); n = len(e['videos'])
    w = int(min((mw - 20) / n - 16, (y1 - y0 - 30) * 9 / 16)); step = w + 22
    for k, v in enumerate(e['videos']):
        x = 540 + (k - (n - 1) / 2) * step; ta = t0 + k * .14
        capa(('video', v, e.get('desde', 10) + k * .0, w, (e.get('etiquetas') or [None] * n)[k], [-3, 2, -2, 3][k % 4], True, False), ta, t1, x, (y0 + y1) / 2, 'pop', 1 + k)
        pass
    suena(t0, 'barrido', .5)   # un solo sonido para todo el grupo de tarjetas


def ef_flotantes(e):   # mis vídeos entran flotando (Sharon «vídeos flotantes», Meg)
    ws = e['w']; t0 = T(ws[0]); t1 = fin_de(e, t0)
    r = reservar(e.get('zona', 'arriba'), t0, t1, 'flotantes', ('pecho',))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    z = r if isinstance(r, str) else r[0]; cx, y0, mw, y1 = zona_caja(z, t0, t1); n = len(e['videos'])
    w = int(min(250, (y1 - y0 - 40) * 9 / 16))
    for k, (v, desde) in enumerate(e['videos']):
        x = [250, 540, 830][k % 3]; y = (y0 + y1) / 2 + [-15, 20, -5][k % 3]
        capa(('video', v, desde, w, None, [-8, 4, 9][k % 3], False, True), T(ws[k]), t1, x, y, 'pop', 1 + k); suena(T(ws[k]), 'pop', .8)


def ef_corte(e):       # el vídeo en bruto con la toma mala: tarjeta del crudo y una línea roja que corta (Arianmy)
    t0 = T(e['w']); t1 = fin_de(e, t0)
    r = reservar(e.get('zona', 'arriba'), t0, t1, 'corte', ('lado', 'pecho'))
    if not r: return
    if isinstance(r, tuple): t0 = max(t0, r[1]); t1 = r[2] if len(r) > 2 else t1   # espera al titular / se va cuando entra lo siguiente
    z = r if isinstance(r, str) else r[0]; cx, y0, mw, y1 = zona_caja(z, t0, t1)
    tam = e.get('estilo', e.get('tam', 'normal')); zc = 1   # estilo: normal (por defecto, pequeño arriba) · detras (grande, detrás de la cabeza)
    rec = None; f = cara(t0, t1)
    if tam == 'detras':   # más grande, detrás de la cabeza (como la ventana de los pasos): baja hasta la barbilla
        y0 = TOP + 30; y1 = f['y1']; w = int(min(600, (y1 - y0) * 9 / 16)); cx = 540; zc = -1; h = int(w * 16 / 9) + 16; cy = y0 + h / 2
    else: w = int(min(mw - 40, (y1 - y0) * 9 / 16, 250)); h = int(w * 16 / 9) + 16; cy = (y0 + y1) / 2
    capa(('video', 'limpio.mp4', e.get('desde', t0), w, None, 5, True, False) + ((rec,) if rec else ()), t0, t1, cx, cy, 'pop', zc); suena(t0, 'pop', .8)
    tc = T(e.get('corta', e['w'] + 1)); s = min(2, max(1, h / 460))
    linea = Image.new('RGBA', (int(8 * s), h + 40), (*G.PAL['granate'], 255)); capa(linea, tc, t1, cx + w * .1, cy, 'corta', -1 if zc < 0 else 2)
    capa(G.pastilla('corte', int(30 * s), 'granate', 'crema'), tc + .05, t1, cx + w * .1, cy - h / 2 + 10 * s, 'pop', -1 if zc < 0 else 3); suena(tc, 'clic')


EF = {k[3:]: v for k, v in globals().items() if k.startswith('ef_')}
for e in sorted(M['efectos'], key=lambda e: e.get('prioridad', 5)):
    CUR[0] = e['tipo']; EF[e['tipo']](e); CUR[0] = ''; ZON['calla'] += e.get('calla', [])
# lo de arriba que llega a la cabeza va DETRÁS de ella (se pinta y luego se vuelve a poner su silueta encima); el orden entre piezas se mantiene
for c in CAPAS:
    if c['z'] < 0 or not c.get('ef') or isinstance(c['img'], tuple) or not hasattr(c['img'], 'shape'): continue
    h = c['img'].shape[0]; f = cara(c['t0'], c['t1']); cr = coronilla(c['t0'], c['t1']) or f['y0']
    if c['cy'] < f['y0'] and c['cy'] + h / 2 > cr: c['z'] = c['z'] - 100

# sonido de las piezas de subtítulo (titulares, especiales): lo que se mueve, suena; el subtítulo de diario, nunca
for s in M.get('sonidos_titulares', []):
    s = [T(s[0])] + list(s[1:])
    if s[1] == 'tecleo_tramo':
        for k, t in enumerate(np.arange(s[0], s[2], .09)): suena(float(t), f'tecla{k % 4 + 1}', .5)
    else: suena(s[0], s[1], s[2] if len(s) > 2 else 1)

# piezas que caen donde va el subtítulo centrado (debajo de la cara): ahí el subtítulo se calla
ZON['pecho'] = []
for c in CAPAS:
    if isinstance(c['img'], tuple) or not hasattr(c['img'], 'shape') or c.get('z', 0) < 0: continue
    f = cara(c['t0'], c['t1']); sy = min(f['y0'] + (f['y1'] - f['y0']) * 1.55, BOTTOM - 150)
    h, w = c['img'].shape[:2]
    if c['cy'] - h / 2 < sy + 110 and c['cy'] + h / 2 > sy - 110 and c['cx'] - w / 2 < 900 and c['cx'] + w / 2 > 180: ZON['pecho'].append([round(c['t0'], 2), round(c['t1'], 2)])
json.dump(ZON, open(f'zonas_{VAR}.json', 'w'))
if MODO == 'plan':
    if os.environ.get('VER_ZONAS'): print('\n'.join(f'{z:8s} {a_:6.2f}-{b_:6.2f} {q}' for z, a_, b_, q in sorted(OCUP, key=lambda o: o[1])))   # quién ocupa cada zona
    print('\n'.join(LOG) or 'sin choques'); print(len(CAPAS), 'piezas ·', len(SONIDOS), 'sonidos ·', len(OPS), 'cambios de pantalla'); sys.exit()

# ---------------- adornos de los titulares (se buscan en el vídeo: letras granate encima de la cabeza)
def caja_titular(fr):
    hsv = fr.astype(np.int16); g = (abs(hsv[..., 0] - 107) < 40) & (hsv[..., 1] < 50) & (hsv[..., 2] < 55)
    g[int(LIM_Y):] = False; ys, xs = np.nonzero(g)
    if len(xs) < 800: return None
    return np.percentile(xs, 1), np.percentile(ys, 1), np.percentile(xs, 99), np.percentile(ys, 99)


_vc = cv2.VideoCapture(f'{NOMBRE}_{VAR}.mp4')
for a, cual in M.get('adornos_titulares', []):
    a = T(a) + (.5 if a < 3 else 0)
    _vc.set(cv2.CAP_PROP_POS_MSEC, (a + .6) * 1000); ok, fr = _vc.read()
    LIM_Y = cara(a, a + 1)['y0'] + 40   # solo letras por encima de la cara (no el pelo)
    bx = caja_titular(cv2.cvtColor(fr, cv2.COLOR_BGR2RGB)) if ok else None
    if not bx: LOG.append(f'adorno {a}: no encuentro el titular'); continue
    x0, y0, x1, y1 = bx; fin = next((b for z, aa, b, q in OCUP if q == 'titular' and aa <= a + .2 <= b), a + 1.2)
    if cual == 'destello': capa(G.destello(70), a + .1, fin, x1 + 18, y0 - 6, 'brillo', 3); capa(G.destello(40), a + .2, fin, x1 + 62, y0 + 40, 'brillo', 3)
    elif cual == 'asterisco': capa(G.asterisco(80, 'granate'), a + .1, fin, min(1030, x1 + 40), y0 + 30, 'gira', 3)
    elif cual == 'chispas': capa(G.chispas(120), a + .1, fin, x0 - 40, y0 - 20, 'pop', 3)

# ---------------- render
def ease(x): return 1 - (1 - x) ** 3
def pop_s(x):  # 0→1 con un pequeño rebote
    return 1.06 * math.sin(min(1, x) * math.pi / 2) if x < 1 else 1.0


_tr = {}
def trazo_img(spec, p):
    _, forma, w, h = spec; k = (forma, w, h, round(p * 12))
    if k not in _tr: _tr[k] = np.asarray(G.trazo(forma, w, h, 'granate', 9, max(.05, round(p * 12) / 12))).astype(np.float32) / 255
    return _tr[k]


def dibuja_todo(fr, t, m=None):   # capas con z < 0 van DETRÁS de Carmen: se pintan y luego se vuelve a poner su silueta encima
    atras = [c for c in CAPAS if c['z'] < 0 and c['t0'] <= t < c['t1'] + .5]
    if atras and m is not None:
        base = fr.copy()
        for c in atras: dibuja_capa(fr, c, t)
        a = (m.astype(np.float32) / 255)[..., None]; fr[:] = fr * (1 - a) + base * a
    else:
        for c in atras: dibuja_capa(fr, c, t)
    for c in CAPAS:
        if c['z'] >= 0: dibuja_capa(fr, c, t)


def pega(fr, img, cx, cy, s=1.0, a=1.0, rot=0):
    if s <= .02 or a <= .01: return
    if s != 1 or rot:
        h, w = img.shape[:2]; Mx = cv2.getRotationMatrix2D((w / 2, h / 2), rot, s)
        nw, nh = int(w * s * 1.15) + 2, int(h * s * 1.15) + 2; Mx[0, 2] += nw / 2 - w / 2; Mx[1, 2] += nh / 2 - h / 2
        img = cv2.warpAffine(img, Mx, (nw, nh), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    h, w = img.shape[:2]; x0, y0 = int(cx - w / 2), int(cy - h / 2)
    X0, Y0, X1, Y1 = max(0, x0), max(0, y0), min(W_, x0 + w), min(H_, y0 + h)
    if X1 <= X0 or Y1 <= Y0: return
    sub = img[Y0 - y0:Y1 - y0, X0 - x0:X1 - x0]; al = sub[..., 3:4] * a
    fr[Y0:Y1, X0:X1] = fr[Y0:Y1, X0:X1] * (1 - al) + sub[..., :3] * 255 * al


def dibuja_capa(fr, c, t):
    if not (c['t0'] <= t < c['t1']): return
    x = (t - c['t0']) / .28; o = (c['t1'] - t) / .1 if c['salida'] == 'fade' else 9
    if isinstance(c['img'], tuple) and c['img'][0] == 'video': img = video_img(c, t)
    elif isinstance(c['img'], tuple): img = trazo_img(c['img'], min(1, (t - c['t0']) / .35))
    else: img = c['img']
    s, a, dy, rot = 1.0, 1.0, 0, 0
    if c['anim'] == 'pop': s = .55 + .45 * pop_s(x); a = min(1, x * 2.5)
    elif c['anim'] == 'desliza': dy = -60 * (1 - ease(min(1, x))); a = min(1, x * 2)
    elif c['anim'] == 'brillo': s = (.4 + .6 * pop_s(x)) * (1 + .1 * math.sin(t * 6)); a = min(1, x * 2.5); rot = 8 * math.sin(t * 2)
    elif c['anim'] == 'gira': s = .5 + .5 * pop_s(x); rot = (t - c['t0']) * 40; a = min(1, x * 2.5)
    elif c['anim'] == 'gira_entra': s = .5 + .5 * pop_s(x); rot = -30 * (1 - min(1, x)); a = min(1, x * 2)
    elif c['anim'] == 'corta': h = img.shape[0]; img = img[:max(2, int(h * min(1, (t - c['t0']) / .2)))]; dy = -(h - img.shape[0]) / 2
    elif isinstance(c['anim'], tuple):
        _, x0, y0, te = c['anim']; p = ease(min(1, (t - c['t0']) / max(.05, te - c['t0'])))
        pega(fr, img, x0 + (c['cx'] - x0) * p, y0 + (c['cy'] - y0) * p, .9 if abs(t - te - .05) < .08 else 1, min(1, (c['t1'] - t) / .15)); return
    if isinstance(c['img'], tuple) and c['img'][0] == 'video':
        rot = c['img'][5]; dy += 10 * math.sin((t - c['t0']) * 2.2 + c['cx']) if c['img'][7] else 0
    if o < 1: a *= max(0, o); s *= .92 + .08 * max(0, o)
    pega(fr, img, c['cx'], c['cy'] + dy, s, a, rot)


_vids = {}
def video_img(c, t):
    _, src, desde, w, lab, rot, prog, flota = c['img'][:8]; k = id(c); rec = c['img'][8] if len(c['img']) > 8 else None
    if k not in _vids:
        v = cv2.VideoCapture(src); v.set(cv2.CAP_PROP_POS_MSEC, (desde + t - c['t0']) * 1000); _vids[k] = [v, None, v.get(cv2.CAP_PROP_FRAME_COUNT) / max(1, v.get(cv2.CAP_PROP_FPS))]
    v, last, dur = _vids[k]; ok, f = v.read()
    if ok:
        last = cv2.cvtColor(f, cv2.COLOR_BGR2RGB)
        if rec: last = np.ascontiguousarray(last[int(rec[1]):int(rec[3]), int(rec[0]):int(rec[2])])   # recorte (p. ej. apaisado alrededor de la cara)
        _vids[k][1] = last
    pr = ((desde + t - c['t0']) / dur) if prog else None
    return np.asarray(G.shadow(G.tarjeta_video(last, w, lab, pr), 12, (0, 8), 70)).astype(np.float32) / 255


PAPEL = {k: np.asarray(G.papel(1080, 1920, k).convert('RGB')).astype(np.float32) for k in ('puntos', 'cuadros')}
FONDO_G = np.full((H_, W_, 3), G.PAL['granate'], np.float32)


def redondea(img, r):
    h, w = img.shape[:2]; m = np.zeros((h, w), np.uint8); cv2.rectangle(m, (r, 0), (w - r, h), 255, -1); cv2.rectangle(m, (0, r), (w, h - r), 255, -1)
    for cx, cy in ((r, r), (w - r, r), (r, h - r), (w - r, h - r)): cv2.circle(m, (cx, cy), r, 255, -1)
    return np.dstack([img / 255, m[..., None] / 255]).astype(np.float32)


def palabras_dichas(t, n=3):
    i = max([k for k, w in enumerate(WD) if w['ns'] <= t] or [0]); j = i
    while j > 0 and i - j < n - 1 and WD[j]['ns'] - WD[j - 1]['ne'] < .35: j -= 1
    return ' '.join(WD[k]['w'].strip('.,?!¿¡') for k in range(j, i + 1)) if WD[i]['ne'] + .4 >= t else ''


_txt = {}
def txt_img(s, size, k, c):
    key = (s, size, k, c)
    if key not in _txt: _txt[key] = np.asarray(G.texto(s, size, k, c)).astype(np.float32) / 255
    return _txt[key]


_CARA = json.load(open('cara.json', encoding='utf-8')) if os.path.exists('cara.json') else {}
CARA_CX = float(np.median([c['x'] + c['w'] / 2 for c in _CARA])) if isinstance(_CARA, list) and _CARA else W_ / 2   # centro de la cara (para partir la pantalla por ella)


def frame_toma(op, t):   # lee la otra toma fotograma a fotograma (la saca del original la primera vez)
    tm = op['toma']
    if 'cap' not in tm:
        if not os.path.exists(tm['arch']):
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(tm['seg']), '-i', os.environ['ORIGINAL'], '-t', str(tm['dur']), '-an',
                            '-vf', f'scale={W_}:{H_}:force_original_aspect_ratio=increase,crop={W_}:{H_},fps={FPS}', '-c:v', 'libx264', '-crf', '18', '-preset', 'fast', tm['arch']])
        tm['cap'] = cv2.VideoCapture(tm['arch']); tm['i'] = -1; tm['f'] = None
    i = int((t - op['t0']) * FPS)
    if i < tm['i']: tm['cap'].set(cv2.CAP_PROP_POS_FRAMES, i); tm['i'] = i - 1
    while tm['i'] < i:
        ok, f = tm['cap'].read()
        if not ok: break
        tm['f'] = cv2.cvtColor(f, cv2.COLOR_BGR2RGB).astype(np.float32); tm['i'] += 1
    return tm['f']


def aplica_op(fr, raw, t, op):
    x = min(1, (t - op['t0']) / .35, (op['t1'] - t) / .3); e = ease(max(0, x))
    if op['op'] == 'marco':
        s = 1 - .3 * e; bg = PAPEL[op['fondo']].copy()
        if op['crudo'] and e > .5:
            cr = redondea(cv2.resize(raw, (int(W_ * .36), int(H_ * .36))), 26); pega(bg, cr, 215, 640, 1, min(1, (e - .5) * 3), 5)
            pega(bg, np.asarray(G.etiqueta('crudo', 44, 'azul', 'cafe', 'P', 4)).astype(np.float32) / 255, 200, 300, 1, min(1, (e - .5) * 3))
        sm = redondea(cv2.resize(fr, (int(W_ * s), int(H_ * s))), int(40 * e)); pega(bg, sm, 540 + 120 * e, 960 + 110 * e, 1, 1, -2 * e)
        out = bg * e + fr * (1 - e) if e < .05 else bg
        if op['cabecera'] and e > .6: pega(out, np.asarray(G.etiqueta(op['cabecera'], 64, 'crema', 'granate', 'P', -2)).astype(np.float32) / 255, 620, 250, 1, min(1, (e - .6) * 3))
        return out
    if op['op'] == 'movil':
        bg = PAPEL['puntos'].copy(); ph = np.asarray(G.movil(Image.fromarray(fr.astype(np.uint8)), 560)).astype(np.float32) / 255
        pega(bg, ph, 540, 1040 + 600 * (1 - e)); cap = palabras_dichas(t)
        if cap: pega(bg, txt_img(cap, 60, 'P', 'cafe'), 540, 230)
        return bg
    if op['op'] == 'antes':
        bg = FONDO_G.copy(); w2 = 500; h2 = int(w2 * 16 / 9)
        for k, (src, lab) in enumerate(((raw, op['a']), (fr, op['b']))):
            cx = 280 + 520 * k; pega(bg, redondea(cv2.resize(src, (w2, h2)), 24), cx, 1010 + 900 * (1 - e))
            pega(bg, np.asarray(G.etiqueta(lab, 50, 'crema', 'granate', 'P', [-2, 2][k])).astype(np.float32) / 255, cx, 470)
        cap = palabras_dichas(t)
        if cap: pega(bg, txt_img(cap, 58, 'P', 'crema'), 540, 1700)
        return bg
    if op['op'] in ('partida', 'encima'):
        otra = frame_toma(op, t) if op['toma'] else None
        if otra is None: otra = raw
    if op['op'] == 'partida':   # izquierda: la otra toma · derecha: esta; la barra entra desde la izquierda y se va
        cx_cara = int(np.clip(CARA_CX, 270, W_ - 270)); out = raw.copy()
        izq = otra[:, cx_cara - 270:cx_cara + 270]; der = raw[:, cx_cara - 270:cx_cara + 270]
        out[:, :540] = izq; out[:, 540:] = der
        xb = int(540 * e); res = raw.copy(); res[:, :xb] = out[:, :xb]
        if xb >= 540: res = out
        res[:, max(0, xb - 7):xb + 7] = G.PAL['crema']
        if e > .6:
            al = min(1, (e - .6) * 3)
            for k, lab in enumerate((op['a'], op['b'])): pega(res, np.asarray(G.etiqueta(lab, 56, 'crema', 'granate', 'P', [-2, 2][k])).astype(np.float32) / 255, 270 + 540 * k, 330, 1, al)
        cap = palabras_dichas(t)
        if cap: pega(res, txt_img(cap, 58, 'P', 'crema'), 540, 1560)
        return res
    if op['op'] == 'encima':    # ventana con la otra toma, al lado de la cara (nunca encima de ella)
        w2 = 330; h2 = int(w2 * 16 / 9); v = redondea(cv2.resize(otra, (w2, h2)), 26)
        x = (W_ - 40 - w2 / 2) if op['lado'] == 'derecha' else (40 + w2 / 2); y = 420 + h2 / 2 + 80 * (1 - e)
        out = fr.copy(); pega(out, v, x, y, .85 + .15 * e, e, 2 if op['lado'] == 'derecha' else -2); return out
    if op['op'] == 'lista_papel':   # Solange: cabecera grande, puntos grandes, todo el bloque centrado en la pantalla
        bg = PAPEL['cuadros'].copy(); n = len(op['items']); lh = 150
        y0 = 960 - (n * lh + (200 if op['titulo'] else 0)) / 2
        if op['titulo']:
            hdr = txt_img(op['titulo'], 130, 'G', 'granate'); ic = None if op['icono'] in (None, 'ninguno') else np.asarray(G.icono(op['icono'], 140, 'cafe')).astype(np.float32) / 255
            hw = hdr.shape[1] + (160 if ic is not None else 0); x0 = 540 - hw / 2; sp = .6 + .4 * pop_s((t - op['t0']) / .25)
            if ic is not None: pega(bg, ic, x0 + 70, y0 + 70, sp)
            pega(bg, hdr, x0 + hw - hdr.shape[1] / 2, y0 + 70, sp); y0 += 200
        for k, (ta, dur, s) in enumerate(op['items']):
            if t < ta: continue
            ws = s.split(); nv = max(1, min(len(ws), int((t - ta) / max(.05, dur) * len(ws)) + 1))
            sc = min(1, min(820 / txt_img(q, 104, 'G', 'cafe').shape[1] for _, _, q in op['items'])); y = y0 + k * lh + lh / 2   # mismo tamaño para todos los puntos
            hablando = t <= ta + dur
            pega(bg, np.asarray(G.asterisco(60, 'granate')).astype(np.float32) / 255, 110, y)
            part = txt_img(' '.join(ws[:nv]), 104, 'G', 'granate' if hablando else 'cafe')
            pega(bg, part, 170 + part.shape[1] * sc / 2, y, sc)
        sl = int(W_ * (1 - e)); out = bg.copy()
        if sl > 0: out[:, W_ - sl:] = fr[:, W_ - sl:]
        return out
    if op['op'] == 'papel':
        bg = PAPEL['cuadros'].copy(); pega(bg, np.asarray(G.icono(op['icono'], 170)).astype(np.float32) / 255, 250, 560)
        if op['numero']: pega(bg, txt_img(op['numero'], 150, 'G', 'granate'), 600, 560)
        for k, (ta, s) in enumerate(op['items']):
            if t >= ta:
                y = 820 + k * 150; pega(bg, np.asarray(G.asterisco(56, 'granate')).astype(np.float32) / 255, 170, y)
                pega(bg, txt_img(s, 96, 'G', 'cafe'), 240 + txt_img(s, 96, 'G', 'cafe').shape[1] / 2, y, .6 + .4 * pop_s((t - ta) / .25))
        sl = int(W_ * (1 - e)); out = bg.copy()
        if sl > 0: out[:, W_ - sl:] = fr[:, W_ - sl:]
        return out
    return fr


if MODO == 'muestra':   # fotogramas sueltos para comprobar plantillas sin montar el vídeo entero
    vf, vr = cv2.VideoCapture(f"{NOMBRE}_{M.get('base', VAR)}.mp4"), cv2.VideoCapture('limpio.mp4'); ims = []
    vm = cv2.VideoCapture('mask_multiclass.mp4') if os.path.exists('mask_multiclass.mp4') else None
    for t in M['muestra']:
        for v in (vf, vr) + ((vm,) if vm else ()): v.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        m = cv2.cvtColor(vm.read()[1], cv2.COLOR_BGR2GRAY) if vm else None
        fr = cv2.cvtColor(vf.read()[1], cv2.COLOR_BGR2RGB).astype(np.float32); raw = cv2.cvtColor(vr.read()[1], cv2.COLOR_BGR2RGB).astype(np.float32)
        for op in OPS:
            if op['t0'] <= t < op['t1']: fr = aplica_op(fr, raw, t, op)
        CAPAS.sort(key=lambda c: c['z']); dibuja_todo(fr, t, m)
        im = cv2.resize(np.clip(fr, 0, 255).astype(np.uint8), (540, 960) if os.environ.get('MUESTRA_GRANDE') else (360, 640))
        if not os.environ.get('MUESTRA_GRANDE'): cv2.putText(im, f'{t}', (6, 630), 0, .6, (0, 255, 0), 2)
        ims.append(im[..., ::-1])
    while len(ims) % 6 and not os.environ.get('MUESTRA_GRANDE'): ims.append(np.zeros_like(ims[0]))
    cv2.imwrite(f'muestra_{VAR}.jpg', np.hstack(ims) if os.environ.get('MUESTRA_GRANDE') else np.vstack([np.hstack(ims[i:i + 6]) for i in range(0, len(ims), 6)]), [cv2.IMWRITE_JPEG_QUALITY, 85])
    print('\n'.join(LOG)); sys.exit()

if MODO == 'clip':   # trocito en movimiento de un efecto (para la página del kit): clip_VAR.mp4, 540x960, sin sonido
    ts = [c['t0'] for c in CAPAS] + [o['t0'] for o in OPS]; te = [c['t1'] for c in CAPAS] + [o['t1'] for o in OPS]
    a = max(0, min(ts) - .5); b = min(DUR, max(te) + .35, a + 5.5)
    rd = lambda p: subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{a:.3f}', '-i', p, '-t', f'{b - a:.3f}', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
    pin, praw = rd(f"{NOMBRE}_{M.get('base', VAR)}.mp4"), rd('limpio.mp4')
    pm = subprocess.Popen(['ffmpeg', '-v', 'error', '-ss', f'{a:.3f}', '-i', 'mask_multiclass.mp4', '-t', f'{b - a:.3f}', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE) if os.path.exists('mask_multiclass.mp4') else None
    pout = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W_}x{H_}', '-r', str(FPS), '-i', '-', '-vf', 'scale=540:960',
                             '-c:v', 'libx264', '-crf', '27', '-preset', 'medium', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', '-an', f'clip_{VAR}.mp4'], stdin=subprocess.PIPE)
    CAPAS.sort(key=lambda c: c['z']); n = 0; FB = W_ * H_ * 3
    while True:
        bb = pin.stdout.read(FB); rr = praw.stdout.read(FB)
        if len(bb) < FB: break
        t = a + n / FPS; fr = np.frombuffer(bb, np.uint8).reshape(H_, W_, 3).astype(np.float32)
        raw = np.frombuffer(rr, np.uint8).reshape(H_, W_, 3).astype(np.float32) if len(rr) == FB else fr
        mm = pm.stdout.read(W_ * H_) if pm else b''; m = np.frombuffer(mm, np.uint8).reshape(H_, W_) if len(mm) == W_ * H_ else None
        for op in OPS:
            if op['t0'] <= t < op['t1']: fr = aplica_op(fr, raw, t, op)
        dibuja_todo(fr, t, m)
        pout.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes()); n += 1
    pout.stdin.close(); pout.wait(); print('\n'.join(LOG)); sys.exit()

# vídeo de entrada (con subtítulos) + vídeo sin editar (para «crudo» y «antes»)
cmd_in = lambda p: subprocess.Popen(['ffmpeg', '-v', 'error', '-i', p, '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], stdout=subprocess.PIPE)
pin, praw = cmd_in(f'{NOMBRE}_{VAR}.mp4'), cmd_in('limpio.mp4')
pm = subprocess.Popen(['ffmpeg', '-v', 'error', '-i', 'mask_multiclass.mp4', '-f', 'rawvideo', '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE) if os.path.exists('mask_multiclass.mp4') else None
out_v = f'_efx_{VAR}.mp4'
pout = subprocess.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W_}x{H_}', '-r', str(FPS), '-i', '-',
                         '-c:v', 'libx264', '-crf', '19', '-preset', 'medium', '-pix_fmt', 'yuv420p', out_v], stdin=subprocess.PIPE)
CAPAS.sort(key=lambda c: c['z']); n = 0; FB = W_ * H_ * 3
while True:
    b = pin.stdout.read(FB); r = praw.stdout.read(FB)
    if len(b) < FB: break
    t = n / FPS; fr = np.frombuffer(b, np.uint8).reshape(H_, W_, 3).astype(np.float32)
    raw = np.frombuffer(r, np.uint8).reshape(H_, W_, 3).astype(np.float32) if len(r) == FB else fr
    for op in OPS:
        if op['t0'] <= t < op['t1']: fr = aplica_op(fr, raw, t, op)
    mm = pm.stdout.read(W_ * H_) if pm else b''; m = np.frombuffer(mm, np.uint8).reshape(H_, W_) if len(mm) == W_ * H_ else None
    dibuja_todo(fr, t, m)
    pout.stdin.write(np.clip(fr, 0, 255).astype(np.uint8).tobytes()); n += 1
pout.stdin.close(); pout.wait()

# sonido: voz + efectos cortos (al nivel que miden las referencias: se oyen, pero no tapan)
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{NOMBRE}_{VAR}.mp4', '-vn', '-ac', '1', '-ar', '48000', '_voz.wav'])
with wave.open('_voz.wav') as w: voz = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32767
lib = S.cargar(); mix = voz.copy(); GRAN_SFX = .25 * np.percentile(np.abs(voz), 99.7)   # normas de Pablo: los efectos al menos 10 dB por debajo de la voz
for t, nm, g in SONIDOS:
    s = lib[nm] / (np.abs(lib[nm]).max() + 1e-9) * g * GRAN_SFX; i = int(t * S.SR)
    if 0 <= i < len(mix): mix[i:i + len(s)] += s[:len(mix) - i]
mix /= max(1, np.abs(mix).max() / .98); S.write('_mezcla.wav', mix)
def _lineal():   # -15 LUFS con UNA ganancia fija (dos pasadas): no sube el ruido de fondo de las pausas ni del final
    o = subprocess.run(['ffmpeg', '-hide_banner', '-i', '_mezcla.wav', '-af', 'loudnorm=I=-15:TP=-1:LRA=20:print_format=json', '-f', 'null', '-'], capture_output=True, text=True).stderr
    j = json.loads(o[o.rindex('{'):o.rindex('}') + 1])
    return (f"loudnorm=I=-15:TP=-1:LRA=20:linear=true:measured_I={j['input_i']}:measured_TP={j['input_tp']}:"
            f"measured_LRA={j['input_lra']}:measured_thresh={j['input_thresh']}:offset={j['target_offset']}")
subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', out_v, '-i', '_mezcla.wav', '-map', '0:v', '-map', '1:a', '-c:v', 'copy', '-af', _lineal(), '-ar', '48000', '-c:a', 'aac', '-b:a', '192k', '-shortest', '-movflags', '+faststart', f'{NOMBRE}_{VAR}_efx.mp4'])   # volumen objetivo -15 LUFS
# para la comprobación automática: dónde está cada pieza y cada sonido
json.dump({'capas': [dict(t0=round(c['t0'], 2), t1=round(c['t1'], 2), x0=round(c['cx'] - c['img'].shape[1] / 2), y0=round(c['cy'] - c['img'].shape[0] / 2), x1=round(c['cx'] + c['img'].shape[1] / 2), y1=round(c['cy'] + c['img'].shape[0] / 2), z=c['z']) for c in CAPAS if not isinstance(c['img'], tuple) and hasattr(c['img'], 'shape')],
           'sonidos': [dict(t=round(t, 3), n=nm, dur=round(len(lib[nm]) / S.SR, 3), g=g) for t, nm, g in SONIDOS], 'gran': float(GRAN_SFX)}, open(f'piezas_{VAR}.json', 'w'))
print('\n'.join(LOG) or 'sin choques'); print(n, 'fotogramas ·', len(CAPAS), 'piezas ·', len(SONIDOS), 'sonidos')
