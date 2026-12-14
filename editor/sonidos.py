# sonidos.py — biblioteca pequeña de sonidos del kit, fabricados con código (sin descargas ni licencias).
# Cortos (<0,35 s), suaves, pensados para oírse en el móvil. Se generan una vez en sonidos/*.wav (48 kHz).
import numpy as np, wave, os
SR = 48000
rng = np.random.default_rng(7)


def env(n, a=.003, r=.08):
    t = np.arange(n) / SR; e = np.minimum(1, t / a) * np.exp(-t / r); return e


def tone(f0, f1, dur, r=.06, a=.002, harm=(1,)):
    n = int(dur * SR); t = np.arange(n) / SR; f = np.geomspace(f0, f1, n); ph = 2 * np.pi * np.cumsum(f) / SR
    y = sum(np.sin(ph * h) / h for h in harm); return y * env(n, a, r)


def noise(dur, lo, hi, r=.05, a=.002):
    n = int(dur * SR); x = rng.standard_normal(n); X = np.fft.rfft(x); fr = np.fft.rfftfreq(n, 1 / SR)
    X[(fr < lo) | (fr > hi)] = 0; return np.fft.irfft(X, n) * env(n, a, r)


def sweep_noise(dur, f0, f1, q=.35):
    """barrido: ruido filtrado cuya banda se mueve y que sube y baja de volumen"""
    n = int(dur * SR); x = rng.standard_normal(n); out = np.zeros(n); hop = 512
    for i in range(0, n, hop):
        seg = x[i:i + hop * 2].copy(); m = len(seg)
        if m < 8: break
        fc = f0 * (f1 / f0) ** (i / n); X = np.fft.rfft(seg * np.hanning(m)); fr = np.fft.rfftfreq(m, 1 / SR)
        X *= np.exp(-((np.log(fr + 1) - np.log(fc)) / q) ** 2); out[i:i + m] += np.fft.irfft(X, m)
    t = np.linspace(0, 1, n); return out * np.sin(np.pi * t) ** 1.6


def norm(y, peak=.7): return y / (np.abs(y).max() + 1e-9) * peak


def mix(*ys):
    n = max(len(y) for y in ys); out = np.zeros(n)
    for y in ys: out[:len(y)] += y
    return out


import json as _json
PERF = _json.load(open('perfil_sonidos.json'))   # forma media de cada sonido, medida en las 9 referencias


def con_perfil(n, clase, extra=None):
    """ruido con el reparto de graves y agudos que miden los sonidos de las referencias (no se copia ningún sonido)"""
    x = rng.standard_normal(n); X = np.fft.rfft(x); fr = np.fft.rfftfreq(n, 1 / SR)
    bd = np.array(PERF[clase]['bandas']); db = np.array(PERF[clase]['db'])
    if extra: db = db + np.interp(np.log(bd), np.log([e[0] for e in extra]), [e[1] for e in extra])
    g = 10 ** (np.interp(np.log(fr + 1), np.log(bd), db, left=db[0] - 12, right=db[-1] - 12) / 20)
    return np.fft.irfft(X * g, n)


def env2(n, a, d1, d2, k=.3):   # subida a, caída rápida d1 hasta k, cola d2
    t = np.arange(n) / SR; e = np.where(t < a, t / max(a, 1e-4), 0)
    tt = np.maximum(0, t - a); e = np.where(t >= a, (1 - k) * np.exp(-tt / d1) + k * np.exp(-tt / d2), e); return e


def _pop():
    n = int(.16 * SR); y = con_perfil(n, 'pop') * env2(n, .0012, .006, .035)
    t = np.arange(n) / SR; blip = np.sin(2 * np.pi * (1800 * t + 9000 * t * t)) * np.exp(-t / .012) * .25   # «pop» brillante, corto
    return norm(y + blip, .8)


def _clic(seed=0, brillo=0):
    r = np.random.default_rng(seed); n = int(.07 * SR)
    y = con_perfil(n, 'click', [(1000, -6), (2600, 3 + brillo), (6000, brillo), (12000, -4)]) * env2(n, .0006, .004, .018, .15)
    return norm(y * r.uniform(.8, 1), .7)


def _barrido(dur=.42, alto=False):
    n = int(dur * SR); out = np.zeros(n); x = rng.standard_normal(n); hop = 1024
    for i in range(0, n, hop):
        seg = x[i:i + hop * 2]; m = len(seg)
        if m < 16: break
        p = i / n; fc = (900 if not alto else 2200) * (3.2 if not alto else 2.4) ** math.sin(p * math.pi)
        X = np.fft.rfft(seg * np.hanning(m)); fr = np.fft.rfftfreq(m, 1 / SR)
        X *= np.exp(-((np.log(fr + 1) - np.log(fc)) / .9) ** 2) + (0 if alto else .25 * np.exp(-((np.log(fr + 1) - np.log(220)) / .7) ** 2))
        out[i:i + m] += np.fft.irfft(X, m)
    t = np.linspace(0, 1, n); return norm(out * (t ** .9) * (1 - t) ** 1.4, .6)


import math
LIB = {
    'pop': _pop,                                   # entra algo pequeño o una palabra (Solange, Yulimar, Apolonia)
    'clic': lambda: _clic(1),                      # clic de ratón en un botón (Meg, Arianmy)
    'tecla1': lambda: _clic(2, 2), 'tecla2': lambda: _clic(3, 4), 'tecla3': lambda: _clic(4, 0), 'tecla4': lambda: _clic(5, 3),   # una por letra (Sharon)
    'barrido': lambda: _barrido(.42),              # cambia la pantalla o entra una tarjeta grande (Yuyi, Arianmy)
    'barrido_largo': lambda: _barrido(.75),
    'brillo': lambda: _barrido(.6, True),          # destellos (Apolonia «hermosa»)
}
ALIAS = {'pop_suave': 'pop', 'golpe': 'pop', 'notificacion': 'barrido', 'ding': 'clic', 'trazo': 'barrido', 'tecleo': 'tecla1'}
GAN = {k: 1.0 for k in LIB}  # volumen relativo de cada uno (se ajusta aquí, una vez)


def write(path, y):
    y16 = (np.clip(y, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(y16.tobytes())


def cargar():
    os.makedirs('sonidos', exist_ok=True); out = {}
    for k, f in LIB.items():
        p = f'sonidos/{k}.wav'
        write(p, f())
        with wave.open(p) as w: out[k] = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32767
    for k, v in ALIAS.items(): out[k] = out[v]
    return out


if __name__ == '__main__':
    s = cargar(); print({k: round(len(v) / SR, 2) for k, v in s.items()})
