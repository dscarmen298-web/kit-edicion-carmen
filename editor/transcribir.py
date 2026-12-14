import json, sys, wave
import numpy as np
from faster_whisper import WhisperModel

wav = sys.argv[1]
out = sys.argv[2]
model = WhisperModel("large-v3-turbo", device="cpu", compute_type="int8")
# prompt con titubeos para que NO los limpie al transcribir
prompt = "Eh, pues, o sea, la, la marca... co-construye, este, bueno. Vale, vale, a ver."
w = wave.open(wav); sr = w.getframerate(); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768
segs, info = model.transcribe(a, language="es", word_timestamps=True, vad_filter=False,
                              condition_on_previous_text=False, initial_prompt=prompt,
                              beam_size=5)
words = []
for s in segs:
    for x in s.words:
        seg = a[int(x.start * sr):max(int(x.end * sr), int(x.start * sr) + 1)]
        rms = float(np.sqrt(np.mean(seg ** 2))) if len(seg) else 0.0
        words.append({"w": x.word.strip(), "s": round(x.start, 3), "e": round(x.end, 3), "p": round(x.probability, 2), "db": round(20 * np.log10(rms + 1e-9), 1)})
json.dump(words, open(out, "w", encoding="utf-8"), ensure_ascii=False)
print("palabras", len(words))
