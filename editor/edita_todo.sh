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
export NOMBRE=$N ORIGINAL="$V"   # ORIGINAL: las demostraciones (partida, encima) sacan de ahí otra toma
T0=$(date +%s); etapa() { t=$(date +%s); echo "$1: $((t - T0)) s" >> tiempos_etapas.txt; T0=$t; }   # tiempo de cada etapa (normas de Pablo)
if [ ! -f words.json ]; then
  echo "· transcribiendo"; ffmpeg -v error -y -i "$V" -vn -ac 1 -ar 16000 audio.wav || exit 1
  python -I "$K/transcribir.py" audio.wav words.json || exit 1; etapa transcribir
fi
[ -f transcripcion_bruta.txt ] || python -I "$K/leer.py" bruto
[ -f tomas.json ] || { echo "PARA: falta tomas.json (decidir tomas falsas leyendo $D/transcripcion_bruta.txt)"; exit 2; }
if [ ! -f limpio.mp4 ]; then
  : > tiempos_etapas.txt; T0=$(date +%s); rm -f mask_multiclass.mp4 coronilla_multiclass.json
  echo "· cortando"; python -I "$K/cortar2.py" || exit 1
  ffmpeg -v error -y -i "$V" -/filter_complex corte.txt -map "[v]" -map "[a]" -r 30 -c:v libx264 -crf 18 -preset fast -pix_fmt yuv420p -c:a aac -b:a 192k limpio.mp4 || exit 1
  ffmpeg -v error -y -i limpio.mp4 -ac 1 -ar 16000 limpio.wav; etapa cortar
  echo "· cara"; python -I "$K/cara.py" || exit 1; etapa cara
  python -I "$K/leer.py" limpio
fi
# SILUETA EN PARALELO (14-12): se calcula mientras la IA escribe el mapa (el mapa no la necesita; solo el montaje).
# Reaprovecha silueta_cache_multiclass/: tras cambiar tomas solo calcula los fotogramas nuevos.
if [ ! -f coronilla_multiclass.json ] && [ ! -f silueta.en_marcha ]; then
  echo "· silueta (en paralelo)"; : > silueta.en_marcha
  ( t=$(date +%s); ORIGINAL="$V" python -I "$K/silueta_mp.py" multiclass > silueta.log 2>&1
    echo "silueta (en paralelo con el mapa): $(( $(date +%s) - t )) s" >> tiempos_etapas.txt; rm -f silueta.en_marcha ) &
  echo $! > silueta.en_marcha
elif [ -f silueta.en_marcha ] && ! kill -0 "$(cat silueta.en_marcha)" 2>/dev/null; then   # se cortó (ordenador dormido, app cerrada): se rehace aquí
  echo "· silueta (se había interrumpido)"; rm -f silueta.en_marcha
  ORIGINAL="$V" python -I "$K/silueta_mp.py" multiclass > silueta.log 2>&1; etapa silueta
fi
[ -f mapa_V.json ] || { echo "PARA: falta mapa_V.json (escribirlo leyendo $D/transcripcion.txt y $K/COMO_ESCRIBIR_EL_MAPA.md; la silueta sigue calculándose)"; exit 3; }
if [ -f silueta.en_marcha ]; then echo "· esperando a la silueta"; T0=$(date +%s); while [ -f silueta.en_marcha ]; do sleep 5; done; etapa "espera a la silueta"; fi
[ -f coronilla_multiclass.json ] || { echo "ERROR: no salió la silueta (ver silueta.log)"; rm -f mask_multiclass.mp4; exit 4; }
T0=$(date +%s); echo "· montando"; sh "$K/editar.sh" V 2>&1 | grep -v -i "warn\|broken pipe\|trailer\|rawvideo" | tail -3; etapa "subtitulos, efectos y montaje"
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
echo "· comprobando"; python -I "$K/comprobar.py" "$N" V | tail -1; etapa comprobar
python -I "$K/muestra_uniones.py" "$N" V; etapa "muestra de uniones"
cp "informe_$N.txt" "$K/../edicion/${N}_informe.txt"; cp "muestra_uniones_$N.mp4" "$K/../edicion/${N}_muestra_uniones.mp4"; cp tiempos_etapas.txt "$K/../edicion/${N}_tiempos.txt"
