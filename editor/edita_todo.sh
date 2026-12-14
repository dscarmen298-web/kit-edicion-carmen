#!/bin/sh
# edita_todo.sh VIDEO NOMBRE — edita un vídeo de principio a fin con el kit de Carmen.
# Todo lo mecánico lo hace el programa. Se para solo en los dos puntos en que hace falta decidir (lo hace la IA, leyendo poco):
#   1) tomas.json   : qué tomas falsas o repetidas se quitan   (lee transcripcion_bruta.txt)
#   2) mapa_V.json  : qué titular, efecto y cursiva va en cada palabra (lee transcripcion.txt + COMO_ESCRIBIR_EL_MAPA.md)
# Se puede relanzar cuantas veces haga falta: cada paso hecho se salta.
# Salida: ../videos/NOMBRE/ (trabajo) y ../edicion/NOMBRE_editado.mp4 + NOMBRE_revision.jpg
K=$(cd "$(dirname "$0")" && pwd); V=$1; N=$2
[ -f "$V" ] && [ -n "$N" ] || { echo "uso: sh edita_todo.sh VIDEO NOMBRE"; exit 1; }
D="$K/../videos/$N"; mkdir -p "$D" "$K/../edicion"; cd "$D" || exit 1
[ -d fonts ] || cp -r "$K/fonts" .; mkdir -p sonidos; cp -n "$K/perfil_sonidos.json" . 2>/dev/null
export NOMBRE=$N
if [ ! -f words.json ]; then
  echo "· transcribiendo"; ffmpeg -v error -y -i "$V" -vn -ac 1 -ar 16000 audio.wav || exit 1
  python -I "$K/transcribir.py" audio.wav words.json || exit 1
fi
[ -f transcripcion_bruta.txt ] || python -I "$K/leer.py" bruto
[ -f tomas.json ] || { echo "PARA: falta tomas.json (decidir tomas falsas leyendo $D/transcripcion_bruta.txt)"; exit 2; }
if [ ! -f mask_multiclass.mp4 ]; then
  echo "· cortando"; python -I "$K/cortar2.py" || exit 1
  ffmpeg -v error -y -i "$V" -/filter_complex corte.txt -map "[v]" -map "[a]" -r 30 -c:v libx264 -crf 18 -preset fast -pix_fmt yuv420p -c:a aac -b:a 192k limpio.mp4 || exit 1
  ffmpeg -v error -y -i limpio.mp4 -ac 1 -ar 16000 limpio.wav
  echo "· cara y silueta"; python -I "$K/cara.py" || exit 1
  python -I "$K/silueta_mp.py" multiclass 2>&1 | grep -v -i -E "warn|w0000|i0000|inference|feedback|gl_context" | tail -1
  [ -f coronilla_multiclass.json ] || { echo "ERROR: no salió la silueta"; rm -f mask_multiclass.mp4; exit 4; }
  python -I "$K/leer.py" limpio
fi
[ -f mapa_V.json ] || { echo "PARA: falta mapa_V.json (escribirlo leyendo $D/transcripcion.txt y $K/COMO_ESCRIBIR_EL_MAPA.md)"; exit 3; }
echo "· montando"; sh "$K/editar.sh" V 2>&1 | grep -v -i warn | tail -3
[ -f "${N}_V_efx.mp4" ] || { echo "ERROR: no salió el vídeo"; exit 4; }
python -I - "$N" <<'PY'
import cv2, numpy as np, sys   # hoja de revisión: un fotograma cada ~2 s
cap = cv2.VideoCapture(f'{sys.argv[1]}_V_efx.mp4'); d = cap.get(7) / cap.get(5); ims = []
for k in range(27):
    t = .5 + k * (d - 1) / 26; cap.set(0, t * 1000); ok, f = cap.read()
    if ok: f = cv2.resize(f, (240, 426)); cv2.putText(f, f'{t:.1f}', (4, 418), 0, .55, (0, 255, 0), 2); ims.append(f)
while len(ims) % 9: ims.append(np.zeros_like(ims[0]))
cv2.imwrite('revision.jpg', np.vstack([np.hstack(ims[i:i + 9]) for i in range(0, len(ims), 9)]), [cv2.IMWRITE_JPEG_QUALITY, 75])
PY
cp "${N}_V_efx.mp4" "$K/../edicion/${N}_editado.mp4"; cp revision.jpg "$K/../edicion/${N}_revision.jpg"
echo "HECHO: edicion/${N}_editado.mp4"
