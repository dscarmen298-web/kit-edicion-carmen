import json, sys, wave
import numpy as np
from faster_whisper import WhisperModel

wav = sys.argv[1]
out = sys.argv[2]
model = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8")
# prompt con titubeos para que NO los limpie al transcribir
prompt = "Eh, pues, o sea, la, la marca... co-construye, este, bueno. Vale, vale, a ver. Claude, Instagram, Reels, Drive, CapCut, Whisper, IA."   # titubeos + nombres propios (vocabulario)
w = wave.open(wav); sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
# Por TROZOS (14-12): con el audio entero de una vez la transcripción se salta los arranques repetidos y las tomas a medias
# («y me ayudó a definir… y me ayudó a definir…»), y el corte no puede quitarlos. Se parte en trozos de ≤20 s por los silencios.
hop = sr // 100; db = 20 * np.log10(np.array([np.sqrt(np.mean(a[i:i + hop] ** 2) + 1e-12) for i in range(0, len(a) - hop, hop)]))
cal = db < np.percentile(db, 97) - 35
cortes = [0]; k = 0; run = 0
while k < len(cal):
    run = run + 1 if cal[k] else 0
    if run >= 40 and (k - run // 2) / 100 - cortes[-1] >= 4: cortes.append((k - run // 2) / 100); run = 0   # silencio ≥0,4 s
    elif (k / 100) - cortes[-1] >= 20:   # trozo largo sin silencio: se parte en el punto más callado de los últimos 4 s
        j = int(cortes[-1] * 100) + 1600 + int(np.argmin(db[int(cortes[-1] * 100) + 1600:k]))
        cortes.append(j / 100)
    k += 1
cortes.append(len(a) / sr)
words = []
for t0, t1 in zip(cortes, cortes[1:]):
    if t1 - t0 < .3: continue
    seg_a = a[int(t0 * sr):int(t1 * sr)]
    segs, info = model.transcribe(seg_a, language="es", word_timestamps=True, vad_filter=False,
                                  condition_on_previous_text=False, initial_prompt=prompt, beam_size=5)
    for s_ in segs:
        for x in s_.words:
            xs, xe = t0 + x.start, t0 + x.end
            seg = a[int(xs * sr):max(int(xe * sr), int(xs * sr) + 1)]
            rms = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
            words.append({"w": x.word.strip(), "s": round(xs, 3), "e": round(xe, 3), "p": round(x.probability, 2), "db": round(20 * np.log10(rms + 1e-9), 1)})
json.dump(words, open(out, "w", encoding="utf-8"), ensure_ascii=False)
print("palabras", len(words))
