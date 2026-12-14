{
// Pantallitas animadas: fotograma de Carmen + texto detrás de su silueta + texto delante.
// Coordenadas en el espacio del vídeo (1080 × 1920). Tiempos en segundos dentro de cada bucle.
const W = 1080, H = 1920, GR = '#6b0b0c', CR = '#fff8ca', BL = '#ffffff';
const SL = { x: 345, y: 830, a: 'r' }, SC = { x: 540, y: 1260, a: 'c' };

// subtítulo de diario: trozos [inicio, fin, [[palabra, tiempo], ...]]; '*palabra*' = cursiva
const SL2 = { x: 40, y: 830, a: 'l' };
// como el programa: al lado caben ≈11 letras por trozo (la cursiva cuenta 1,75); en el centro ≈22
const pack = (w, max) => { const out = [[]]; let n = 0; for (const x of w) { const l = x[0].replace(/\*/g, '').length * (x[0][0] === '*' ? 1.75 : 1) + 1; if (n + l > max && out[out.length - 1].length) { out.push([]); n = 0; } out[out.length - 1].push(x); n += l; } return out; };
const sub = (chunks, p = SL, one = false) => chunks.flatMap(([t0, t1, w]) => {
  if (one) return [{ L: 'f', f: 'P', s: 52, c: BL, x: SL2.x, y: SL2.y, a: 'l', t0, t1, w, one }];
  const lat = p === SL, parts = pack(w, lat ? 12 : 22), q = lat ? SL2 : p;
  return parts.map((ws, k) => ({ L: 'f', f: 'P', s: 52, c: BL, x: q.x, y: q.y, a: q.a, t0: k ? ws[0][1] : t0, t1: k < parts.length - 1 ? parts[k + 1][0][1] : t1, w: ws }));
});
const line = (txt, y, t0, t1, o = {}) => Object.assign({ L: 'b', f: 'P', s: 95, c: GR, x: 540, y, a: 'c', t0, t1, txt }, o);
const giant = (txt, t0, t1, o = {}) => Object.assign({ L: 'b', f: 'G', s: 300, c: GR, x: 540, y: 565, a: 'c', t0, t1, txt }, o);
const curB = (txt, t0, t1, o = {}) => Object.assign({ L: 'b', f: 'C', s: 260, c: GR, x: 540, y: 545, a: 'c', t0, t1, txt }, o);

const HOOKSUB = sub([[.2, 1.5, [['No', .2], ['he', .4], ['editado', .6], ['ni', 1.1]]], [1.5, 2.8, [['un', 1.5], ['segundo', 1.7], ['de', 2.2], ['este', 2.4]]], [2.8, 3.6, [['*vídeo*', 2.8]]], [3.6, 4.7, [['lo', 3.6], ['ha', 3.75], ['hecho', 3.9], ['Claude', 4.3]]]]);
const DSUB = [[.2, 1.6, [['y', .2], ['lo', .4], ['mejor', .6], ['es', 1.1]]], [1.6, 3.1, [['que', 1.6], ['no', 1.8], ['tienes', 2.1], ['que', 2.5]]], [3.1, 4.3, [['tocar', 3.1], ['nada', 3.5]]]];

const PIECES = [
 { n: 'Gancho', map: 'gancho (peq, gran, ids)', when: 'Los primeros 3-5 s, uno por vídeo. Es un titular escrito (la promesa), no lo que dices.',
   fixed: 'Siempre detrás de la cabeza y se queda todo el gancho. El subtítulo de diario va a la vez con tus palabras (8 de 9 referencias) y nunca repite el titular. Se va antes de que digas su palabra grande.',
   d: [
    { t: 'Entero', base: 1, how: 'Todo el titular sale de golpe en el primer fotograma.', use: 'Promesa clara y corta; arranque fuerte.', ref: 'Adabelis, Solange, Yuyi, Apolonia', dur: 5,
      it: [line('este vídeo lo editó', 395, .15, 4.25), giant('Claude', .15, 4.25), ...HOOKSUB] },
    { t: 'Escrito', how: 'Se escribe letra a letra: primero la línea pequeña y después la grande.', use: 'Titular tipo «cómo…», lista o tutorial; tono tranquilo.', ref: 'Meg, Elaine, Arianmy', dur: 5,
      it: [line('este vídeo lo editó', 395, .15, 4.25, { wr: .6 }), giant('Claude', .8, 4.25, { wr: .45 }), ...HOOKSUB] },
    { t: 'Se construye', how: 'Cada pieza entra con tu voz, palabra a palabra, y se queda.', use: 'Cuando quieres que el titular vaya al ritmo de la primera frase.', ref: 'Sharon, Yulimar', dur: 5,
      it: [line('este vídeo lo editó', 395, .2, 4.25, { w: [['este', .2], ['vídeo', .45], ['lo', .65], ['editó', 1.1]] }), giant('Claude', 1.6, 4.25), ...HOOKSUB] },
    { t: 'Tres pisos', how: 'Línea pequeña + grande + un remate en cursiva que entra después.', use: 'Cuando el titular tiene giro o remate.', ref: 'Solange, Sharon', dur: 5,
      it: [line('este vídeo', 395, .15, 4.25), giant('Claude', .15, 4.25), { L: 'f', f: 'C', s: 100, c: GR, x: 1035, y: 770, a: 'r', t0: 1.0, t1: 4.25, txt: 'lo editó solo' }, ...HOOKSUB] },
    { t: 'Con cursiva grande', how: 'La palabra grande va en cursiva en lugar de Inter Tight.', use: 'Si la grande no cabe detrás (pelo alto, encuadre cerrado) o el tono es suave.', ref: 'Elaine, Meg (mezclan cursiva en el titular)', dur: 5,
      it: [line('este vídeo lo editó', 360, .15, 4.25), curB('Claude', .15, 4.25), ...HOOKSUB] }
   ] },
 { n: 'Subtítulo de diario', map: 'nada: sale solo de la transcripción', when: 'Todo el vídeo mientras hablas, también durante el gancho.',
   fixed: 'Siempre Poppins SemiBold ≈52 px, blanco, una sola línea, cada palabra al decirla (nunca escrito antes), minúsculas salvo la primera letra.',
   d: [
    { t: 'Al lado, en trozos', base: 1, how: 'Junto a la cabeza, en el mismo lado todo el vídeo. Las palabras se suman hasta 4.', use: 'Por defecto.', ref: 'Solange, Apolonia, Yulimar', dur: 4.8, it: sub(DSUB) },
    { t: 'Centro, en el pecho', how: 'Debajo de la cara, centrado.', use: 'Solo cuando al lado no cabe: manos delante, encuadre cerrado o un efecto en el lateral.', ref: 'Adabelis, Elaine, Yuyi, Meg', dur: 4.8, it: sub(DSUB, SC) },
    { t: 'Una palabra cada vez', how: 'Cada palabra sustituye a la anterior.', use: 'Tramos muy rápidos o con mucho efecto alrededor.', ref: 'Yuyi, Meg, Solange, Apolonia', dur: 4.8, it: sub([[.2, 4.3, DSUB.flatMap(c => c[2])]], SL, true) },
    { t: 'Con cursiva dentro', how: 'La palabra con peso cambia a cursiva crema, más grande, en la misma línea.', use: 'Cada 2-3 frases.', ref: 'Arianmy, Meg', dur: 4.8, it: sub([DSUB[0], DSUB[1], [3.1, 4.3, [['tocar', 3.1], ['*nada*', 3.5]]]]) }
   ] },
 { n: 'Cursiva', map: 'cursivas (números de palabra)', when: 'Para la palabra con peso. Nunca a menos de 2 s de un momento especial.',
   fixed: 'Siempre Instrument Serif cursiva, engordada, al decir la palabra. Es la única letra grande que puede ir delante.',
   d: [
    { t: 'Dentro del subtítulo', base: 1, how: 'Crema, ≈1,75 × el subtítulo, en la misma línea.', use: 'Cada 2-3 frases, en la palabra clave.', ref: 'Arianmy, Meg', dur: 4,
      it: sub([[.2, 1.6, [['porque', .2], ['el', .6], ['fondo', .8]]], [1.6, 3.4, [['es', 1.6], ['muy', 1.85], ['*oscuro*', 2.2]]]]) },
    { t: 'Grande detrás', how: 'Cursiva ≈260 px detrás de la cabeza, como momento especial.', use: 'Palabra emocional o adjetivo que merece momento.', ref: 'Adabelis («¡Échale bolas!»)', dur: 4,
      it: [...sub([[.2, 1.4, [['queda', .2], ['tipo', .7]]], [2.7, 3.6, [['y', 2.7], ['eso', 2.95]]]]), curB('revista', 1.4, 2.7)] },
    { t: 'Grande delante, en el pecho', how: 'Debajo de la cara; si son dos líneas, cada una entra con su palabra.', use: 'Cuando detrás no cabe.', ref: 'Meg («favorite», «lookbook»), Adabelis («tu Reel»)', dur: 4,
      it: [...sub([[.2, 1.0, [['lo', .2], ['hace', .45]]], [2.8, 3.7, [['y', 2.8], ['no', 3.0]]]]), { L: 'f', f: 'C', s: 190, c: CR, x: 540, y: 1200, a: 'c', t0: 1.0, t1: 2.8, txt: 'mucha' }, { L: 'f', f: 'C', s: 190, c: CR, x: 540, y: 1390, a: 'c', t0: 1.35, t1: 2.8, txt: 'gente' }] }
   ] },
 { n: 'Momentos especiales', map: 'momentos (forma: cursiva · gigante · bloque)', when: '5-6 por vídeo, uno cada 8-10 s, en las ideas más fuertes (más fuerte, más lento o seguido de pausa).',
   fixed: 'Siempre detrás de la cabeza, al decir la palabra, ≈1 s (mínimo 0,8 s). Mientras está, el subtítulo no repite esa palabra. Nunca dos formas iguales seguidas.',
   d: [
    { t: 'Grande sola', base: 1, how: 'Una palabra Inter Tight ≈300 px aparece de golpe.', use: 'Idea clave o cifra.', ref: 'Yulimar, Sharon', dur: 4,
      it: [...sub([[.2, 1.2, [['lo', .2], ['grabo', .45]]], [2.5, 3.6, [['con', 2.5], ['luz', 2.75]]]]), giant('En bruto', 1.2, 2.5)] },
    { t: 'Grande escrita', how: 'La palabra se escribe letra a letra en ≈0,4 s.', use: 'Para variar; mejor en palabras cortas.', ref: 'Elaine', dur: 4,
      it: [...sub([[.2, 1.2, [['eso', .2], ['no', .5], ['pasa', .7]]], [2.6, 3.6, [['ni', 2.6], ['una', 2.8]]]]), giant('Nunca', 1.2, 2.6, { wr: .4 })] },
    { t: 'Bloque', how: 'Línea pequeña que se va formando + la grande al decirla.', use: 'Idea que necesita contexto.', ref: 'Adabelis', dur: 4.5,
      it: [line('lo mío es', 395, .3, 2.9, { w: [['lo', .3], ['mío', .55], ['es', .8]] }), giant('Distinto', 1.2, 2.9), ...sub([[.2, 1.2, [['porque', .2]]], [2.9, 4, [['nada', 2.9], ['de', 3.2]]]])] },
    { t: 'Lista', how: 'Los puntos se suman en la línea pequeña (dos líneas si es larga) y la grande remata.', use: 'Una enumeración; una sola vez por vídeo.', ref: 'Sharon, Solange', dur: 5,
      it: [line('una frase · una palabra', 330, .3, 3.9, { s: 66, w: [['una', .3], ['frase', .5], ['·', .9], ['una', .9], ['palabra', 1.1]] }), line('miro fuera', 405, 1.6, 3.9, { s: 66, w: [['miro', 1.6], ['fuera', 1.85]] }), giant('Lo para', 2.5, 3.9), ...sub([[3.9, 4.8, [['y', 3.9], ['sigo', 4.1]]]])] },
    { t: 'Cursiva grande', how: 'Cursiva ≈260 px detrás.', use: 'Emoción, adjetivo.', ref: 'Meg', dur: 4,
      it: [...sub([[.2, 1.2, [['un', .2], ['tono', .45]]], [2.5, 3.5, [['como', 2.5], ['el', 2.8]]]]), curB('cálido', 1.2, 2.5)] }
   ] },
 { n: 'Llamada final', map: 'momentos (forma: cta) + efectos perfil o cta', when: 'Cuando pides que comenten.',
   fixed: 'La palabra que tienen que comentar siempre se escribe o aparece grande; nunca solo en el subtítulo.',
   d: [
    { t: 'Grande escrita detrás', base: 1, how: 'La palabra se escribe letra a letra detrás de la cabeza.', use: 'Por defecto.', ref: 'Elaine («comment ROADMAP»)', dur: 4.5,
      it: [...sub([[.2, 1.3, [['comenta', .2]]], [3.0, 4.2, [['y', 3.0], ['te', 3.2], ['lo', 3.35], ['mando', 3.5]]]]), giant('Edita', 1.3, 3.0, { wr: .5 })] },
    { t: 'Bloque «comenta»', how: 'Línea pequeña «comenta» + la palabra grande, de golpe.', use: 'Cuando la palabra es corta y quieres que se lea al instante.', ref: 'Adabelis', dur: 4.5,
      it: [line('comenta', 395, .3, 3.0), giant('Edita', 1.3, 3.0), ...sub([[3.0, 4.2, [['y', 3.0], ['te', 3.2], ['lo', 3.35], ['mando', 3.5]]]])] },
    { t: 'Tarjeta «comenta»', how: 'Recuadro granate en el pecho con la palabra. Llegará con los efectos.', use: 'Cuando haya efectos en el vídeo.', ref: 'Arianmy, Yuyi', dur: 4.5,
      it: [...sub([[.2, 1.3, [['comenta', .2]]], [3.4, 4.3, [['y', 3.4], ['te', 3.6]]]]), { L: 'f', card: 1, s: 46, x: 540, y: 1330, a: 'c', t0: 1.3, t1: 3.4, txt: 'Comenta <b>«Edita»</b><br>y te lo mando' }] }
   ] }
];

const esc = s => s.replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const host = document.getElementById('pcs');
const all = [];
host.innerHTML = PIECES.map((p, i) => `<article class="piece2"><div class="ph"><h3>${p.n}</h3><p class="when">${p.when}</p></div>
  <div class="phones">${p.d.map((d, j) => `<figure class="demo${d.base ? ' base' : ''}"><div class="scr" id="s${i}_${j}"><img src="img/fondo.jpg" alt=""><div class="lay b"></div><img class="sil" src="img/silueta.webp" alt=""><div class="lay f"></div></div>
   <figcaption><h4>${d.t}${d.base ? '<small>base</small>' : ''}</h4><p><b>Cómo:</b> ${d.how}</p><p><b>Cuándo:</b> ${d.use}</p><p class="ref">${d.ref}</p></figcaption></figure>`).join('')}</div>
  <p class="fixed">${p.fixed}</p><p class="ref soft" style="margin-top:12px">En el mapa: <code>${p.map}</code></p></article>`).join('');

PIECES.forEach((p, i) => p.d.forEach((d, j) => {
  const scr = document.getElementById(`s${i}_${j}`), lb = scr.querySelector('.lay.b'), lf = scr.querySelector('.lay.f');
  const items = d.it.map(it => {
    const el = document.createElement('div');
    el.className = 'it ' + (it.card ? 'card' : 'f' + it.f);
    el.style.left = it.x / W * 100 + '%'; el.style.top = it.y / H * 100 + '%';
    el.style.transform = it.a === 'r' ? 'translate(-100%,-50%)' : it.a === 'l' ? 'translate(0,-50%)' : 'translate(-50%,-50%)';
    el.style.color = it.c || ''; el.dataset.s = it.s;
    if (it.card) el.innerHTML = it.txt;
    else if (it.w) el.innerHTML = it.w.map(([w]) => w.startsWith('*') ? `<span class="cw">${esc(w.slice(1, -1))}</span>` : `<span>${esc(w)}</span>`).join(' ');
    else if (it.wr) el.innerHTML = `<span class="v"></span><span class="h">${esc(it.txt)}</span>`;
    else el.textContent = it.txt;
    (it.L === 'b' ? lb : lf).appendChild(el);
    return { it, el, sp: it.w ? [...el.children] : null };
  });
  all.push({ d, scr, items });
}));

// tamaño: en unidades del ancho de la pantallita; lo grande se encoge para no pasar del 85 % del ancho
const size = () => all.forEach(({ scr, items }) => {
  const cw = scr.clientWidth; if (!cw) return;
  items.forEach(({ it, el }) => {
    const px = it.s / W * cw; el.style.fontSize = px + 'px';
    if (it.s >= 150 && !it.card) { const keep = el.style.visibility; el.style.visibility = 'hidden'; el.style.display = '';
      if (it.wr) { el.firstChild.textContent = it.txt; el.lastChild.textContent = ''; }
      const k = Math.min(1, .85 * cw / el.offsetWidth); el.style.fontSize = px * k + 'px'; el.style.visibility = keep; }
  });
});
const ro = new ResizeObserver(size); all.forEach(a => ro.observe(a.scr));
document.fonts && document.fonts.ready.then(size);

const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
const frame = now => {
  for (const { d, items } of all) {
    const t = still ? d.dur * .55 : (now / 1000) % d.dur;
    for (const { it, el, sp } of items) {
      const on = t >= it.t0 && t < it.t1;
      el.style.display = on ? '' : 'none';
      if (!on) continue;
      if (sp) {
        if (it.one) { let last = -1; it.w.forEach(([, wt], k) => { if (t >= wt) last = k; }); sp.forEach((s, k) => s.style.display = k === last ? '' : 'none'); }
        else sp.forEach((s, k) => s.style.visibility = t >= it.w[k][1] ? 'visible' : 'hidden');
      } else if (it.wr) {
        const n = Math.max(1, Math.min(it.txt.length, Math.ceil((t - it.t0) / it.wr * it.txt.length)));
        el.firstChild.textContent = it.txt.slice(0, n); el.lastChild.textContent = it.txt.slice(n);
      }
    }
  }
  if (!still) requestAnimationFrame(frame);
};
requestAnimationFrame(frame);
}
