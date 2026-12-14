# leer.py — la transcripción en formato corto, para que la IA decida gastando poco.
#   python leer.py bruto   -> transcripcion_bruta.txt: vídeo original, con segundos y pausas (para marcar tomas falsas en tomas.json)
#   python leer.py limpio  -> transcripcion.txt: tras el corte, una frase por línea con el número de cada palabra (para escribir el mapa)
import json, sys

modo = sys.argv[1] if len(sys.argv) > 1 else 'limpio'
if modo == 'bruto':
    W = json.load(open('words.json', encoding='utf-8')); out, linea, t0 = [], [], None
    for i, w in enumerate(W):
        if linea and (w['s'] - W[i - 1]['e'] > .35):
            out.append(f"[{t0:6.1f}-{W[i - 1]['e']:6.1f}] " + ' '.join(linea)); linea = []
        if not linea: t0 = w['s']
        linea.append(w['w'])
    if linea: out.append(f"[{t0:6.1f}-{W[-1]['e']:6.1f}] " + ' '.join(linea))
    open('transcripcion_bruta.txt', 'w', encoding='utf-8').write('\n'.join(out) + '\n')
else:
    W = json.load(open('cortes.json', encoding='utf-8'))['words']; out, linea = [], []
    for i, w in enumerate(W):   # frase nueva igual que subs.py: punto o pausa >0,35 s en la grabación original
        if linea and (w['s'] - W[i - 1]['e'] > .35 or W[i - 1]['w'].rstrip()[-1:] in '.?!'):
            out.append(' '.join(linea)); linea = []
        linea.append(f"{i}:{w['w']}")
    if linea: out.append(' '.join(linea))
    open('transcripcion.txt', 'w', encoding='utf-8').write(f"duración {W[-1]['ne']:.1f} s · {len(W)} palabras\n" + '\n'.join(out) + '\n')
print('ok', modo)
