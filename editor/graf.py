# graf.py — elementos gráficos del kit de Carmen (en su paleta). Todo se dibuja con código: se hace una vez y no gasta IA.
import math, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

PAL = {'blanco': (255, 255, 255), 'crema': (255, 248, 202), 'granate': (107, 11, 12), 'cafe': (45, 18, 13), 'azul': (205, 227, 232),
       'papel': (250, 244, 228)}
FONT = {'P': 'fonts/Poppins-SemiBold.ttf', 'G': 'fonts/InterTight-ExtraBold.ttf', 'C': 'fonts/InstrumentSerif-Italic.ttf'}
SS = 3  # se dibuja a 3x y se reduce: bordes suaves


def font(k, s): return ImageFont.truetype(FONT[k], int(s))


def _down(im, s=SS):
    return im.resize((max(1, im.width // s), max(1, im.height // s)), Image.LANCZOS)


def canvas(w, h): return Image.new('RGBA', (int(w * SS), int(h * SS)), (0, 0, 0, 0))


def col(c, a=255): return (*PAL[c], a) if isinstance(c, str) else (*c[:3], a)


def shadow(im, r=14, off=(0, 8), a=70):
    """sombra suave debajo de una pieza (como las tarjetas de las referencias)"""
    pad = r * 2 + max(abs(off[0]), abs(off[1]))
    out = Image.new('RGBA', (im.width + pad * 2, im.height + pad * 2), (0, 0, 0, 0))
    sh = Image.new('RGBA', im.size, (*PAL['cafe'], 0)); sh.putalpha(im.getchannel('A').point(lambda v: v * a // 255))
    out.alpha_composite(sh, (pad + off[0], pad + off[1])); out = out.filter(ImageFilter.GaussianBlur(r))
    out.alpha_composite(im, (pad, pad)); return out


# ---------- adornos
def destello(size=70, c='granate', puntas=4):
    """la estrellita de 4 puntas (Adabelis, Arianmy, Yulimar)"""
    im = canvas(size, size); d = ImageDraw.Draw(im); S = size * SS; m = S / 2
    pts = []
    for i in range(puntas * 2):
        a = math.pi / puntas * i - math.pi / 2; r = m * (.98 if i % 2 == 0 else .2)
        pts.append((m + r * math.cos(a), m + r * math.sin(a)))
    d.polygon(pts, fill=col(c)); return _down(im)


def chispas(size=110, c='granate', n=3):
    """3 trazos cortos que salen de una esquina (Yulimar «carrusel», Sharon)"""
    im = canvas(size, size); d = ImageDraw.Draw(im); S = size * SS; w = int(S * .07)
    for i in range(n):
        a = math.radians(200 + i * 35)
        r0, r1 = S * .22, S * .48
        p0 = (S / 2 + r0 * math.cos(a) + S * .2, S / 2 + r0 * math.sin(a) + S * .2)
        p1 = (S / 2 + r1 * math.cos(a) + S * .2, S / 2 + r1 * math.sin(a) + S * .2)
        d.line([p0, p1], fill=col(c), width=w)
        for p in (p0, p1): d.ellipse([p[0] - w / 2, p[1] - w / 2, p[0] + w / 2, p[1] + w / 2], fill=col(c))
    return _down(im)


def asterisco(size=80, c='cafe', rayos=8):
    """sol / asterisco dibujado (Solange: al final del titular y como viñeta)"""
    im = canvas(size, size); d = ImageDraw.Draw(im); S = size * SS; m = S / 2
    pts = []
    for i in range(rayos * 2):
        a = math.pi / rayos * i; r = m * (.98 if i % 2 == 0 else .36)
        pts.append((m + r * math.cos(a), m + r * math.sin(a)))
    d.polygon(pts, fill=col(c)); return _down(im)


def cinta(w=150, h=46, c='azul', a=200, ang=0):
    """cinta adhesiva con los extremos rotos (Sharon, polaroids)"""
    rnd = random.Random(int(w * 7 + h)); im = canvas(w, h); d = ImageDraw.Draw(im); W, H = int(w * SS), int(h * SS)
    zig = lambda x0, s: [(x0 + s * rnd.uniform(0, H * .18), y) for y in np.linspace(0, H, 7)]
    left = zig(0, 1); right = zig(W, -1)
    d.polygon(left + right[::-1], fill=col(c, a))
    for y in range(0, H, SS * 3): d.line([(0, y), (W, y)], fill=(255, 255, 255, 18), width=SS)
    out = _down(im); return out.rotate(ang, expand=True, resample=Image.BICUBIC) if ang else out


def etiqueta(txt, size=48, c='azul', tc='cafe', k='P', ang=-2):
    """recorte de papel liso con el texto y un trocito de cinta arriba (Sharon: «polaroid print», contador)"""
    f = font(k, size * SS); bb = f.getbbox(txt); tw = bb[2] - bb[0]
    W, H = tw / SS + size * .9, size * 1.5; pad = 14
    im = canvas(W + pad * 2, H + pad * 2); d = ImageDraw.Draw(im); rnd = random.Random(len(txt) * 31 + size)
    x0, y0, x1, y1 = pad * SS, pad * SS, (W + pad) * SS, (H + pad) * SS
    pts = [(x0 + rnd.uniform(0, 4) * SS, y0 + rnd.uniform(0, 3) * SS), (x1 - rnd.uniform(0, 4) * SS, y0 + rnd.uniform(0, 3) * SS),
           (x1 - rnd.uniform(0, 4) * SS, y1 - rnd.uniform(0, 3) * SS), (x0 + rnd.uniform(0, 4) * SS, y1 - rnd.uniform(0, 3) * SS)]
    d.polygon(pts, fill=col(c))
    d.text(((x0 + x1) / 2, (y0 + y1) / 2), txt, font=f, fill=col(tc), anchor='mm')
    tp = _down(im)
    cw = min(110, W * .35); tape = Image.new('RGBA', (int(cw), int(size * .42)), col('crema', 190))
    tp.alpha_composite(tape.rotate(-8, expand=True, resample=Image.BICUBIC), (int(pad + W * .08), 0))
    return shadow(tp, 8, (0, 4), 45).rotate(ang, expand=True, resample=Image.BICUBIC)


def papel_roto(w, h, c='blanco', seed=5):
    """trozo de papel arrancado: bordes de arriba y abajo rotos a mano, sin cinta ni adornos"""
    rnd = random.Random(seed); im = canvas(w, h); d = ImageDraw.Draw(im); W, H = w * SS, h * SS; m = 10 * SS
    top = [(x, m + rnd.uniform(-1, 1) * 6 * SS) for x in np.linspace(0, W, 26)]
    bot = [(x, H - m + rnd.uniform(-1, 1) * 6 * SS) for x in np.linspace(W, 0, 26)]
    d.polygon(top + bot, fill=col(c)); return shadow(_down(im), 10, (0, 5), 40)


def pastilla(txt, size=40, c='crema', tc='cafe', k='P', borde=None):
    """pastilla redonda: contador «01/05», botón «comenta», resaltado"""
    f = font(k, size * SS); bb = f.getbbox(txt); tw = bb[2] - bb[0]
    W, H = tw / SS + size * 1.2, size * 1.7
    im = canvas(W, H); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, W * SS - 1, H * SS - 1], radius=H * SS / 2, fill=col(c), outline=col(borde) if borde else None, width=SS * 3 if borde else 0)
    d.text((W * SS / 2, H * SS / 2), txt, font=f, fill=col(tc), anchor='mm'); return _down(im)


def trazo(kind, w, h, c='granate', grosor=9, prog=1.0, seed=3):
    """trazo a mano que se dibuja: subrayado, tachado, círculo, flecha. prog 0..1 = cuánto lleva dibujado"""
    rnd = random.Random(seed); im = canvas(w, h); d = ImageDraw.Draw(im); W, H = w * SS, h * SS; g = grosor * SS
    if kind in ('subrayado', 'tachado'):
        y = H * (.75 if kind == 'subrayado' else .52)
        pts = [(W * .02 + W * .96 * i / 20, y + rnd.uniform(-1, 1) * g * .35 + (i / 20) * g * (-.6)) for i in range(21)]
    elif kind == 'circulo':
        pts = [(W / 2 + (W / 2 - g) * math.cos(a) * (1 + .04 * math.sin(3 * a)), H / 2 + (H / 2 - g) * math.sin(a))
               for a in np.linspace(math.radians(200), math.radians(200 + 380), 60)]
    else:  # flecha curva
        pts = [(W * .08 + W * .8 * t, H * .8 - H * .55 * math.sin(t * math.pi * .75)) for t in np.linspace(0, 1, 30)]
    n = max(2, int(len(pts) * prog))
    d.line(pts[:n], fill=col(c), width=g, joint='curve')
    for p in (pts[0], pts[n - 1]): d.ellipse([p[0] - g / 2, p[1] - g / 2, p[0] + g / 2, p[1] + g / 2], fill=col(c))
    if kind == 'flecha' and prog >= 1:
        x, y = pts[-1]; px, py = pts[-4]; a = math.atan2(y - py, x - px)
        for s in (2.5, -2.5):
            d.line([(x, y), (x - g * 4 * math.cos(a + s / 3.5), y - g * 4 * math.sin(a + s / 3.5))], fill=col(c), width=g)
    return _down(im)


def icono(kind, size=150, c='cafe'):
    """iconos dibujados sencillos (Solange: calendario en la pantalla de papel)"""
    im = canvas(size, size); d = ImageDraw.Draw(im); S = size * SS; g = int(S * .055); C = col(c)
    if kind == 'calendario':
        d.rounded_rectangle([S * .1, S * .2, S * .9, S * .9], radius=S * .08, outline=C, width=g)
        d.line([(S * .1, S * .38), (S * .9, S * .38)], fill=C, width=g)
        for x in (.32, .68): d.line([(S * x, S * .1), (S * x, S * .28)], fill=C, width=g)
        for i in range(3):
            for j in range(2): d.ellipse([S * (.25 + .2 * i) - g, S * (.55 + .18 * j) - g, S * (.25 + .2 * i) + g, S * (.55 + .18 * j) + g], fill=C)
    elif kind == 'check':
        d.rounded_rectangle([S * .1, S * .1, S * .9, S * .9], radius=S * .14, outline=C, width=g)
        d.line([(S * .28, S * .52), (S * .44, S * .68), (S * .74, S * .34)], fill=C, width=int(g * 1.4), joint='curve')
    elif kind == 'carpeta':
        d.polygon([(S * .08, S * .25), (S * .38, S * .25), (S * .46, S * .34), (S * .92, S * .34), (S * .92, S * .82), (S * .08, S * .82)], outline=C, width=g)
        d.line([(S * .08, S * .44), (S * .92, S * .44)], fill=C, width=g)
    elif kind == 'movil':
        d.rounded_rectangle([S * .27, S * .06, S * .73, S * .94], radius=S * .09, outline=C, width=g)
        d.line([(S * .43, S * .14), (S * .57, S * .14)], fill=C, width=g)
    return _down(im)


# ---------- fondos y tarjetas
def papel(w=1080, h=1920, tipo='puntos'):
    """fondos de papel: punteado (Arianmy, Adabelis) o cuadriculado (Solange)"""
    im = Image.new('RGBA', (w, h), col('papel')); d = ImageDraw.Draw(im)
    if tipo == 'puntos':
        for y in range(30, h, 46):
            for x in range(30, w, 46): d.ellipse([x - 3, y - 3, x + 3, y + 3], fill=(*PAL['granate'], 60))
    else:
        for x in range(0, w, 72): d.line([(x, 0), (x, h)], fill=(*PAL['azul'], 255), width=3)
        for y in range(0, h, 72): d.line([(0, y), (w, y)], fill=(*PAL['azul'], 255), width=3)
    return im


def polaroid(img, w=360, pie=None, ang=-5):
    """captura tipo polaroid con cinta arriba (Sharon, Yulimar); pie opcional escrito en cursiva"""
    img = img.convert('RGBA'); r = (w - 36) / img.width; ph = int(img.height * r)
    H = ph + 18 + (78 if pie else 26)
    card = Image.new('RGBA', (w, H), col('blanco')); card.alpha_composite(img.resize((w - 36, ph), Image.LANCZOS), (18, 18))
    if pie:
        t = canvas(w, 70); ImageDraw.Draw(t).text((w * SS / 2, 34 * SS), pie, font=font('C', 50 * SS), fill=col('cafe'), anchor='mm')
        card.alpha_composite(_down(t), (0, ph + 18))
    out = shadow(card, 12, (0, 8), 80); t = cinta(130, 40, 'azul', 210)
    out.alpha_composite(t, ((out.width - t.width) // 2, max(0, (out.height - H) // 2 - 22)))
    return out.rotate(ang, expand=True, resample=Image.BICUBIC)


def tarjeta(w, h, c='crema', radio=34, borde=None):
    im = canvas(w, h); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * SS - 1, h * SS - 1], radius=radio * SS, fill=col(c), outline=col(borde) if borde else None, width=SS * 3 if borde else 0)
    return _down(im)


def texto(txt, size, k='P', c='cafe', maxw=None, borde=None):
    f = font(k, size * SS); bb = f.getbbox(txt); g = int(size * .06) if borde else 0
    im = canvas((bb[2] - bb[0]) / SS + 8 + 2 * g, size * 1.35 + 2 * g)
    ImageDraw.Draw(im).text(((4 + g) * SS, (size * .66 + g) * SS), txt, font=f, fill=col(c), anchor='lm',
                            stroke_width=g * SS, stroke_fill=col(borde) if borde else None); return _down(im)


def lista_card(items, hechos, titulo=None, w=760):
    """tarjeta de lista que se construye: los puntos ya dichos llevan check (Sharon «lo que ya has visto», Solange)"""
    lh = 74; H = 60 + (70 if titulo else 0) + lh * len(items)
    card = tarjeta(w, H, 'crema'); y = 40
    if titulo: card.alpha_composite(texto(titulo.upper(), 34, 'P', 'granate'), (44, y - 6)); y += 70
    for i, it in enumerate(items):
        if i >= hechos: break
        card.alpha_composite(icono('check', 52, 'granate'), (40, y)); card.alpha_composite(texto(it, 44, 'P', 'cafe'), (110, y - 4)); y += lh
    return shadow(card)


def burbuja(txt, quien='Claude', w=820, lado='izq'):
    """burbuja de chat / notificación (Adabelis, Sharon)"""
    f = font('P', 58 * SS); lines, cur = [], ''
    for wd in txt.split():
        if f.getlength((cur + ' ' + wd).strip()) / SS > w - 120 and cur: lines.append(cur); cur = wd
        else: cur = (cur + ' ' + wd).strip()
    lines.append(cur); H = 110 + 74 * len(lines)
    card = tarjeta(w, H, 'blanco', 40)
    card.alpha_composite(texto(quien, 34, 'P', 'granate'), (46, 22))
    for i, l in enumerate(lines): card.alpha_composite(texto(l, 58, 'P', 'cafe'), (46, 70 + 74 * i))
    return shadow(card)


def perfil(usuario='@carmen_estrategia', siguiendo=False, w=900):
    """tarjeta de perfil «Seguir → Siguiendo» (Arianmy, Yulimar)"""
    card = tarjeta(w, 150, 'blanco', 75); d = ImageDraw.Draw(card)
    d.ellipse([22, 22, 128, 128], fill=col('granate')); card.alpha_composite(texto('C', 64, 'C', 'crema'), (52, 30))
    card.alpha_composite(texto(usuario, 40, 'P', 'cafe'), (150, 46))
    b = pastilla('Siguiendo' if siguiendo else 'Seguir', 32, 'azul' if siguiendo else 'granate', 'cafe' if siguiendo else 'crema')
    card.alpha_composite(b, (w - b.width - 26, (150 - b.height) // 2)); return shadow(card)


def ventana(img, w=900, titulo=None):
    """ventana de herramienta / pantalla arriba (Yuyi, Meg): marco claro con barra y la imagen dentro"""
    img = img.convert('RGBA'); iw = w - 36; ih = int(img.height * iw / img.width)
    H = ih + 84; card = tarjeta(w, H, 'blanco', 30); d = ImageDraw.Draw(card)
    for i, c in enumerate(('granate', 'crema', 'azul')): d.ellipse([28 + i * 34, 24, 50 + i * 34, 46], fill=col(c))
    if titulo: card.alpha_composite(texto(titulo, 28, 'P', 'cafe'), (140, 16))
    card.alpha_composite(img.resize((iw, ih), Image.LANCZOS), (18, 66)); return shadow(card)


def movil(img, w=420):
    """marco de móvil (Solange, Yulimar)"""
    img = img.convert('RGBA'); iw = w - 36; ih = int(iw * 16 / 9)
    body = tarjeta(w, ih + 36, 'cafe', 56); scr = img.resize((iw, ih), Image.LANCZOS)
    m = Image.new('L', (iw, ih), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, iw - 1, ih - 1], radius=40, fill=255)
    body.paste(scr, (18, 18), m); ImageDraw.Draw(body).rounded_rectangle([w / 2 - 60, 30, w / 2 + 60, 58], radius=14, fill=col('cafe'))
    return shadow(body)


def circulo_texto(img, txt, d=420, c='granate'):
    """recorte en círculo con texto curvo alrededor (Adabelis «Edita sin editar»)"""
    S = d + 160; im = Image.new('RGBA', (S, S)); m = Image.new('L', (d, d)); ImageDraw.Draw(m).ellipse([0, 0, d - 1, d - 1], fill=255)
    sq = img.convert('RGBA'); s = min(sq.size); sq = sq.crop(((sq.width - s) // 2, (sq.height - s) // 4, (sq.width + s) // 2, (sq.height - s) // 4 + s)).resize((d, d))
    ring = Image.new('RGBA', (d + 24, d + 24)); ImageDraw.Draw(ring).ellipse([0, 0, d + 23, d + 23], fill=col(c)); im.alpha_composite(ring, (68, 68))
    im.paste(sq, (80, 80), m); f = font('P', 46); txt = (txt + ' · ') * 3; R = d / 2 + 50; n = len(txt)
    for i, ch in enumerate(txt):
        a = 2 * math.pi * i / n - math.pi / 2; g = Image.new('RGBA', (70, 70)); ImageDraw.Draw(g).text((35, 35), ch, font=f, fill=col(c), anchor='mm')
        g = g.rotate(-math.degrees(a) - 90, resample=Image.BICUBIC); im.alpha_composite(g, (int(S / 2 + R * math.cos(a) - 35), int(S / 2 + R * math.sin(a) - 35)))
    return im


def portada(img, nombre='CARMEN', linea='edición sin editar', w=760):
    """portada de revista con su foto (Sharon «portada de revista»)"""
    img = img.convert('RGBA'); h = int(w * 1.3); s = max(w / img.width, h / img.height)
    ph = img.resize((int(img.width * s), int(img.height * s)), Image.LANCZOS); card = Image.new('RGBA', (w, h))
    card.alpha_composite(ph, ((w - ph.width) // 2, 0))
    ttl = texto(nombre, 170, 'G', 'granate'); ttl = ttl.resize((w - 40, int(ttl.height * (w - 40) / ttl.width)))
    card.alpha_composite(ttl, (20, 10)); card.alpha_composite(texto(linea, 64, 'C', 'crema'), (34, h - 120))
    card.alpha_composite(pastilla('nº 1', 30, 'crema', 'granate'), (w - 150, h - 200))
    return shadow(card).rotate(-3, expand=True, resample=Image.BICUBIC)


# ---------- piezas nuevas (vistas en Meg, Yuyi, Sharon, Arianmy)
def caja_peticion(txt, cursor=True, quien='Claude', w=900, lineas_max=2):
    """caja donde se escribe lo que le pides a Claude (Yuyi, Sharon): cabecera pequeña y el texto que se va escribiendo"""
    f = font('P', 50 * SS); words = txt.split(); lines, cur = [], ''
    for wd in words:
        if f.getlength((cur + ' ' + wd).strip()) / SS > w - 150 and cur: lines.append(cur); cur = wd
        else: cur = (cur + ' ' + wd).strip()
    lines.append(cur); lines = lines[-lineas_max:]; H = 104 + 66 * max(1, len(lines)) + 26
    card = tarjeta(w, H, 'blanco', 28, borde=(232, 222, 205)); d = ImageDraw.Draw(card)
    d.ellipse([30, 24, 74, 68], fill=col('granate')); card.alpha_composite(texto('C', 40, 'C', 'crema'), (40, 16))
    card.alpha_composite(texto(quien, 32, 'P', 'cafe'), (88, 26))
    d.line([(30, 88), (w - 30, 88)], fill=(*PAL['cafe'], 30), width=2)
    y = 104
    for i, l in enumerate(lines):
        im = texto(l, 50, 'P', 'cafe'); card.alpha_composite(im, (30, y))
        if cursor and i == len(lines) - 1: d.rectangle([30 + im.width - 2, y + 12, 34 + im.width, y + 62], fill=col('granate'))
        y += 66
    b = 64; d.ellipse([w - 30 - b, H - 26 - b, w - 30, H - 26], fill=col('granate'))
    d.polygon([(w - 30 - b * .62, H - 26 - b * .7), (w - 30 - b * .62, H - 26 - b * .3), (w - 30 - b * .28, H - 26 - b * .5)], fill=col('crema'))
    return shadow(card, 16, (0, 10), 60)


def cursor_flecha(size=58):
    """flecha de ratón (Meg, Solange, Arianmy: hace clic en botones)"""
    im = canvas(size, size); d = ImageDraw.Draw(im); S = size * SS
    pts = [(S * .1, S * .05), (S * .1, S * .8), (S * .3, S * .62), (S * .45, S * .95), (S * .58, S * .89), (S * .44, S * .58), (S * .72, S * .58)]
    d.polygon(pts, fill=col('cafe'), outline=col('blanco'), width=SS * 3); return _down(im)


def tarjeta_video(fr_rgb, w=250, etiqueta_txt=None, prog=None, borde=8):
    """fotograma de vídeo como tarjeta vertical de reel (Meg «trial reels», Adabelis, Sharon): bordes redondos, marco blanco, barra de progreso"""
    h = int(w * fr_rgb.shape[0] / fr_rgb.shape[1]); img = Image.fromarray(fr_rgb).resize((w, h), Image.BILINEAR).convert("RGBA")   # respeta la forma (vertical o apaisado)
    card = Image.new('RGBA', (w + 2 * borde, h + 2 * borde)); m = Image.new('L', card.size, 0)
    ImageDraw.Draw(m).rounded_rectangle([0, 0, card.width - 1, card.height - 1], radius=26, fill=255)
    bg = Image.new('RGBA', card.size, col('blanco')); card.paste(bg, (0, 0), m)
    m2 = Image.new('L', (w, h), 0); ImageDraw.Draw(m2).rounded_rectangle([0, 0, w - 1, h - 1], radius=20, fill=255); card.paste(img, (borde, borde), m2)
    d = ImageDraw.Draw(card)
    if prog is not None:
        d.rounded_rectangle([borde + 14, h + borde - 20, w + borde - 14, h + borde - 14], radius=3, fill=(255, 255, 255, 120))
        d.rounded_rectangle([borde + 14, h + borde - 20, borde + 14 + (w - 28) * prog, h + borde - 14], radius=3, fill=col('blanco'))
    if etiqueta_txt:
        p = pastilla(etiqueta_txt, 26, 'granate', 'crema'); card.alpha_composite(p, (borde + 12, borde + 12))
    return card
