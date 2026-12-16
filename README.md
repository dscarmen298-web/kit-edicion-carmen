# Kit de edición de Carmen (@carmen_estrategia) — para el Claude de Pablo

Kit cerrado el 13-12-2026 y **actualizado el 16-12-2026** (ver «Qué cambió desde el 14-12» al final). Edita los reels de Carmen de principio a fin: corta, subtitula, pone efectos y plantillas, y añade sonidos.
Está hecho con tu regla de **máxima eficiencia y mínimo gasto de IA**: las plantillas y los efectos se hicieron una vez. En cada vídeo, la IA solo escribe dos ficheros pequeños; todo lo demás es programa.

**Empieza por `NORMAS_DE_EDICION.md`:** son todas las normas de edición en un solo sitio (tomas, cortes en «forma D», lo que se ve, demostraciones, sonido y comprobación).

## 1. Qué hay en el paquete
| Carpeta | Qué es |
|---|---|
| `editor/` | El programa entero (Python + ffmpeg), las letras, los modelos y los sonidos. Aquí están también este LÉEME, `CATALOGO.md` (todas las funciones y opciones) y `COMO_ESCRIBIR_EL_MAPA.md` (lo único que lee la IA en cada vídeo). |
| `NORMAS_DE_EDICION.md` | Resumen de cómo se edita hoy. Si algo choca con un documento más antiguo, manda este. |
| `marca/` | Las normas de Carmen (`KIT.md`: la fuente de verdad de la marca; `NORMAS_FUNCIONAMIENTO.md`: cómo se corta, transcribe y comprueba), el estudio de efectos, los colores, las letras, la esencia y los gráficos de cada decisión (`graficos/`). |
| `pagina/` | La página visual del kit: abre `index.html` en un navegador. Enseña cada subtítulo, efecto y plantilla en movimiento, sobre un vídeo real de Carmen. |
| `ejemplo/` | Vídeos ya editados, solo los ficheros de texto: transcripciones, `tomas.json`, `cortes.json` y `mapa_V.json`. Sirven de ejemplo de lo que escribe la IA. `IMG_5639` (13-12, cortes antiguos), `IMG_5640` (16-12, forma D y **demostraciones**: pantalla partida, vídeo encima, cifra que cuenta) e `IMG_5643` (16-12, forma D, pasos y herramientas). |
| `referencias/ANALISIS.md` | El análisis de las 9 creadoras de referencia: de ahí sale cada decisión. |

## 2. Cómo se usa
```
sh editor/edita_todo.sh VIDEO.mov NOMBRE
```
El programa se para solo dos veces. Son los **únicos dos puntos donde se gasta IA**:
1. **`tomas.json`**: qué tomas falsas o repetidas se quitan. Se decide leyendo `transcripcion_bruta.txt` (texto corto).
2. **`mapa_V.json`**: qué titular, efecto y cursiva va en cada palabra. Se escribe leyendo `transcripcion.txt` y `COMO_ESCRIBIR_EL_MAPA.md`.

Tras cada parada, se relanza el mismo comando: los pasos ya hechos se saltan. Salen `edicion/NOMBRE_editado.mp4`, la hoja de revisión (`_revision.jpg`), el informe de la comprobación (`_informe.txt`: ENTREGADO / CON AVISOS / BLOQUEADO) y la muestra de uniones (`_muestra_uniones.mp4`, unos 20 s para oír solo los cortes). Para volver a cortar, basta con borrar `limpio.mp4`.

Necesita: Python 3.11 o superior con numpy, opencv-python, Pillow y faster-whisper, y ffmpeg 7 o superior (usa `-/filter_complex`).
MediaPipe (97 MB) no se sube al repositorio. Instálalo dentro del kit una vez: `pip install mediapipe==1.4.0 --target editor/mp_lib` (o pon `MP_LIB` apuntando a otra carpeta donde esté). Los modelos (`editor/mp_models`) sí van incluidos.
En Windows, la carpeta del kit tiene que estar en una ruta corta (p. ej. `C:/kit`).

## 3. Cadena de piezas (lo que entra y lo que sale)
Cada pieza solo se comunica con las demás mediante ficheros. **Se puede cambiar una pieza por otra mejor sin tocar el resto, siempre que escriba los mismos ficheros con el mismo formato.**

| Paso | Pieza | Lee | Escribe |
|---|---|---|---|
| Transcribir | `transcribir.py` (faster-whisper, palabra a palabra) | `audio.wav` | `words.json` |
| Texto para decidir tomas | `leer.py bruto` | `words.json` | `transcripcion_bruta.txt` |
| **Tomas** (IA) | — | `transcripcion_bruta.txt` | `tomas.json` = `[[ini, fin], …]` en segundos del original, lo que se QUITA |
| **Cortes** | `cortar2.py` | `words.json`, `tomas.json`, `audio.wav` | `corte.txt` (filtro de ffmpeg: trim + atrim por trozo y concat) y `cortes.json` |
| Cara | `cara.py` (YuNet) | `limpio.mp4` | `cara.json` |
| Silueta | `silueta_mp.py multiclass` (MediaPipe) | `limpio.mp4` | `mask_multiclass.mp4` + `coronilla_multiclass.json` |
| Texto para el mapa | `leer.py limpio` | `cortes.json` | `transcripcion.txt` (palabras numeradas) |
| **Mapa** (IA) | — | `transcripcion.txt` | `mapa_V.json` |
| Plan de efectos | `efectos.py plan` | mapa, cara, cortes | `zonas_V.json` (qué tiene que hacer el subtítulo) |
| Subtítulos | `subs.py` (ASS + libass) | mapa, zonas, cortes, coronilla | `subs_V.ass`, `detras_V.ass`, `tiempos.json` |
| Montaje | `editar.sh` | todo lo anterior | `NOMBRE_V.mp4` (subtítulos, zoom, cálido u oscuro) |
| Efectos y sonido | `efectos.py render` | mapa, `NOMBRE_V.mp4`, `limpio.mp4`, máscara (y el original, solo si el mapa pide `partida` o `encima`) | `NOMBRE_V_efx.mp4` |
| Comprobación | `comprobar.py` | el vídeo final, `cortes.json`, cara | `informe_NOMBRE.txt` |
| Muestra de uniones | `muestra_uniones.py` | el vídeo final, `cortes.json` | `muestra_uniones_NOMBRE.mp4` |

**Formato de `cortes.json`** (lo usan todas las piezas posteriores):
```
{"segs": [[ini, fin], …],   // trozos del original que se quedan, en segundos
 "dur": 52.967,              // duración del vídeo cortado
 "words": [{"w": "Me", "s": 2.12, "e": 2.72,   // palabra y su tiempo en el ORIGINAL
            "p": 0.91, "db": -22.7,            // seguridad de whisper y volumen
            "ns": 0.0, "ne": 0.22}, …]}        // su tiempo en el vídeo CORTADO
```
`limpio.mp4` es el original pasado por `corte.txt`. Tiene que durar `dur` y estar a 1080×1920 y 30 fps.

## 4. Qué puedes ajustar y qué no
**Puedes ajustar libremente (es técnica, no estilo):**
- **Cortes.** Si tu sistema corta mejor, cambia `cortar2.py` por el tuyo. Solo tiene que escribir `corte.txt` y `cortes.json` con el formato de arriba. El resto del kit seguirá funcionando igual.
- La transcripción, la cara y la silueta: más rápidas o más precisas, con los mismos ficheros de salida.
- La velocidad del montaje, el uso de memoria y la calidad de exportación.
- Lo que la IA lee: si ves forma de gastar menos (resumir la transcripción, partir el mapa…), adelante. Mira primero `COMO_ESCRIBIR_EL_MAPA.md`.

**No cambiar sin hablarlo con Carmen (son decisiones suyas, en `marca/KIT.md`):**
- Cómo se ve y dónde va cada cosa:
  - todo arriba, nada encima de la cara ni del cuerpo;
  - nunca cursiva fina suelta;
  - el cierre espera al titular y entra arriba;
  - la ventana del paso va detrás de la cabeza.
- Las opciones de cada función y cuál sale por defecto (`CATALOGO.md`).
- Los colores, las letras y los sonidos (escasos y suaves; nunca «ding» ni golpes).
- Los cortes que ella aprobó de oído, la **forma D** (15-12):
  - 20-30 cortes por minuto: solo tomas repetidas (siempre la última), respiraciones y pausas de más de ~0,18 s;
  - cada unión SIN hueco de silencio: dentro de la frase las voces se tocan, y entre frases queda como mucho 0,06 s;
  - se corta en silencio y nunca dentro de una palabra;
  - fundido de sonido de 40 ms;
  - las micropausas de dentro de la frase no se cortan.

  Ojo: cortar cada micropausa da más de 80 cortes por minuto y el vídeo salta sin sentido; ya se probó y Carmen lo rechazó.

Si cambias los cortes, respeta esos tiempos y el fundido, o enséñale antes la diferencia con `muestra_uniones.py`. Para medirlo igual que en las referencias: `medir_cortes.py`.

## 5. Cómo comprobar que no se ha roto nada
1. Abre `pagina/index.html`: es lo que Carmen aprobó.
2. Pasa `comprobar.py`: tiene que dar ENTREGADO (o solo avisos).
3. Edita `ejemplo/IMG_5639` con tu versión (hace falta el vídeo original, que tiene Carmen) y compara con `IMG_5639_editado_v4.mp4` (te lo pasa Carmen junto con el original).
4. `python efectos.py plan V mapa_V.json` debe acabar sin errores e indicar cuántas piezas y sonidos hay. Con `VER_ZONAS=1` lista qué ocupa cada zona y cuándo.
5. Para revisar plantillas sin montar el vídeo entero, usa `hoja.py DEMOS.json SALIDA.jpg` (un fotograma por opción) o `clips.py DEMOS.json CARPETA` (un trocito en movimiento por opción).

## 6. Qué cambió desde el 14-12 (lo que no tenías)
- **Normas de edición escritas** (`NORMAS_DE_EDICION.md`) y las de funcionamiento (`marca/NORMAS_FUNCIONAMIENTO.md`): tomas, cortes, transcripción, sonido y comprobación. Antes solo iba el kit de marca.
- **Cortes en «forma D»** (`cortar2.py`, 15-12): Carmen comparó cuatro formas (A, B, C y D) en un vídeo entero y eligió la D.
  - Uniones sin hueco, entre frases ≤0,06 s y fundido de 40 ms. Sustituye a los 0,10-0,15 s entre frases y a los 16 ms de fundido.
  - Arreglo del 16-12: al apretar la unión, el corte ya no se salta una palabra suave que se queda.
- **Transcripción por trozos** con vocabulario de nombres propios (`transcribir.py`): antes se saltaba los arranques repetidos.
- **Comprobación automática** (`comprobar.py`) y **muestra de uniones** (`muestra_uniones.py`), dentro de `edita_todo.sh`.
- **Demostraciones** (`efectos.py`, 15-12). Son nuevas y solo actúan si el mapa las pide:
  - `partida`: antes y después con la pantalla partida;
  - `encima`: otra toma en una ventana al lado de la cara;
  - `cifra` con `desde`: un número que cuenta.

  Están explicadas en `COMO_ESCRIBIR_EL_MAPA.md` y `CATALOGO.md`.
- **Subtítulos** (`subs.py`): si una sola palabra no cabe al lado de la cara, el subtítulo se centra.
- **Silueta** (`silueta_mp.py`): se guarda por fotograma del original, y al recortar de nuevo solo se calculan los fotogramas nuevos.
