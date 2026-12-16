# Normas de funcionamiento del kit (de Pablo, 14-12-2026; aprobadas por Carmen)

Cómo se CORTA, se TRANSCRIBE y se COMPRUEBA cada vídeo. La marca (letras, colores, plantillas, efectos) está en `KIT.md` y no se toca.
Junto a cada norma, dónde está hecha en el programa.

## 1. Principios
- Lo que Carmen graba es lo definitivo; no hay guion que mande. No se quita contenido con sentido: lo espontáneo se queda.
- Todo debe entenderse sin sonido y a la primera. Solo paran la entrega los fallos graves; lo demás son avisos.

## 2. Transcripción — `transcribir.py`
- Palabra a palabra, una vez por toma, con large-v3-turbo; se guarda (`words.json`) y no se repite.
- Se transcribe POR TROZOS de ≤20 s partidos en los silencios (14-12): con el audio entero de una vez se saltaba los arranques repetidos y el corte no podía quitarlos. Las frases que se inventa en silencios («Gracias por ver el vídeo») se quitan en `tomas.json`.
- Vocabulario de nombres propios en la transcripción; palabras mal oídas en `correcciones.json`.
- Los subtítulos usan las palabras del vídeo ya cortado (`cortes.json`).

## 3. Cortes — `cortar2.py`
- Se quitan tomas falsas, frases a medias y repeticiones: de una frase repetida, SIEMPRE la última toma (`tomas.json`, lo decide la IA).
  Una frase repetida a más de 12 palabras de distancia se da por buscada: solo avisa (`comprobar.py`).
- Se cortan pausas de más de 0,18 s. Las micropausas de dentro de la frase NO.
- Cada unión (15-12, «forma D», elegida por Carmen de oído frente a A/B/C): SIN hueco de silencio, como las 9 referencias. El trozo acaba donde acaba la voz y el siguiente empieza donde empieza; dentro de la frase las voces se tocan, entre frases queda como mucho 0,06 s. Sustituye a los 0,10-0,15 s entre frases de Pablo.
- Se corta en silencio medido en el sonido real, sin margen (lo protege el fundido); nunca dentro de una palabra (si hay sonido, el corte se mueve).
- Las palabras que la transcripción «estira» sobre una pausa o una relectura se recortan a su último trozo con voz.
- Un corte NUNCA se alarga dentro de la palabra siguiente de la grabación, aunque esa palabra se quite (14-12, «Ca-casi»: el final de un trozo se comía la primera sílaba de la toma repetida).
- Fundido de sonido de 40 ms en cada unión (mezcla el final de una palabra con el arranque de la siguiente); el final se funde (ni en seco ni con cola).
- 20-30 cortes por minuto, ningún trozo de menos de medio segundo. Cortar cada micropausa (más de 80 por minuto) está descartado.
- Corte limpio de imagen, sin transiciones.

## 4. Audio — `efectos.py`
- Efectos de sonido al menos 10 dB por debajo de la voz, escasos y suaves; nunca «ding» ni golpes.
- Un sonido a menos de 0,3 s de una palabra que pueda taparla bloquea el vídeo.
- Volumen final: -15 LUFS.

## 5. Imagen — `efectos.py`, `subs.py`
- Nada sobre la cara ni la boca: más de 1 s seguido bloquea.
- Franjas de Instagram libres: 220 px arriba, 420 abajo, 120 a la derecha (el programa mueve o encoge la pieza que se sale).
- Subtítulo al lado de la cara solo si hay sitio para 2 palabras (≥300 px, como en los vídeos del 13-12); si no, centrado debajo de la cara (14-12: con la cara a un lado salían cortados en el borde). Cuando una pieza (pastilla del comenta, tarjeta) cae donde va el subtítulo centrado, el subtítulo se calla: nunca texto sobre texto.
- PANTALLAS DETRÁS DE LA CABEZA (14-12, Carmen): ventanas, capturas, documentos, cifras y tarjetas van más grandes, bajan hasta la frente y quedan detrás de la cabeza (silueta). Las listas de texto también van detrás, pero solo con el borde de abajo tras el pelo: la cabeza nunca tapa una línea.
- Letra mínima 40 px. Solo letras de la marca; capturas reales y nada inventado. Cada gráfico entra al decir su palabra.

## 6. Comprobación automática — `comprobar.py` (informe_NOMBRE.txt)
- BLOQUEA: falta o sobra una palabra (se transcribe el audio ya cortado y se compara), repetición, silencio largo, final en seco o con cola,
  sonido sobre la voz, cara o boca tapada más de 1 s, archivo roto, truncado o con duración incorrecta.
- AVISA: uniones con más silencio del previsto, voz justo en el corte, clics, saltos de volumen, márgenes justos, cara tapada menos de 1 s, volumen fuera de -15 LUFS.
- Termina en ENTREGADO / ENTREGADO CON N AVISOS / BLOQUEADO y dice lo que no puede certificar.

## 7. Muestra de uniones — `muestra_uniones.py`
- Unos 20 s con solo las uniones, para escucharlas. Cuando Carmen o Pablo aprueben el ajuste, los valores del punto 3 quedan fijos.

## 8. Eficiencia
- La IA escribe solo `tomas.json` y `mapa_V.json`. Todo se guarda por vídeo; se rehace solo lo que cambia.
- La silueta se guarda por fotograma de la grabación original (`silueta_cache_multiclass/`): si cambian tomas o cortes solo se calculan los fotogramas nuevos (14-12).
- La silueta no pierde calidad: un atajo solo vale si la máscara es igual y la cabeza no se mueve más de 2 px.
- Orden: transcribir (una vez) → tomas → cortar → silueta EN PARALELO mientras la IA escribe el mapa → montaje → comprobación y muestra. Para recortar de nuevo basta borrar `limpio.mp4`.
- El tiempo de cada etapa queda en `tiempos_etapas.txt`. Cada corrección de Carmen o Pablo se apunta como norma nueva.
