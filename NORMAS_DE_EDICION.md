# Normas de edición de Carmen: todas en un sitio (16-12-2026)

Este es el resumen de **cómo se edita hoy** cada vídeo. Cada norma remite al documento que la desarrolla y a la pieza del programa que la cumple.
Si algo de aquí choca con un documento más antiguo, manda esto, y después `marca/NORMAS_FUNCIONAMIENTO.md` y `marca/KIT.md`.

## 0. Reglas de fondo
- **Eficiencia (regla de Pablo):** en cada vídeo, la IA escribe solo `tomas.json` y `mapa_V.json`. Todo lo demás lo hace el programa.
- **No hay guion como entrada.** Lo que Carmen graba es lo definitivo. Los titulares, la cursiva y las letras grandes salen de la transcripción y de su entonación, nunca de un texto previo.
- **La marca no se toca:** letras, tamaños, colores, plantillas y sonidos (`marca/KIT.md`).
  - Estudiar las referencias sirve para decidir *cuándo y dónde* sale cada cosa, no para cambiar cómo se ve.
  - Solo se cambia lo que Carmen pide de forma concreta.
- **Lo nuevo se suma, no sustituye.** Una capacidad nueva (por ejemplo, las demostraciones) solo actúa cuando el mapa la pide. Los vídeos que no la usan se editan exactamente igual que antes.
- **Un cambio cada vez**, y antes de entregar se miran la hoja de fotogramas (`_revision.jpg`) y la muestra de uniones.

## 1. Tomas (`tomas.json`, lo escribe la IA)
- **Si repite una frase, SIEMPRE se queda la ÚLTIMA toma**, aunque una anterior parezca mejor. Las anteriores se quitan enteras, también los trozos que la última repite.
- Fuera también las frases a medias, los «vale, vale» del principio y del final, y las frases que la transcripción se inventa en los silencios («Gracias por ver el vídeo»).
- Lo espontáneo con sentido se queda.
- Una repetición a más de 12 palabras de distancia se considera buscada: el programa solo avisa.
- Más detalle: `editor/COMO_ESCRIBIR_EL_MAPA.md`, apartado 1.

## 2. Cortes: «forma D» (15-12, elegida por Carmen de oído entre A, B, C y D) — `editor/cortar2.py`
- **Cuánto se corta:** 20-30 cortes por minuto.
  - Se cortan solo las tomas repetidas, las respiraciones y las pausas de más de ~0,18 s.
  - Las micropausas dentro de la frase NO se cortan. Cortarlas daba más de 80 cortes por minuto y el vídeo saltaba sin sentido (probado y rechazado).
  - Ningún trozo dura menos de medio segundo.
- **Cómo es cada unión (forma D):** sin hueco de silencio, como en las 9 referencias, que miden 0 ms en el corte.
  - El trozo acaba donde acaba la voz y el siguiente empieza donde empieza la voz.
  - Dentro de la frase, las voces se tocan. Entre frases queda como mucho 0,06 s.
  - **Sustituye** a la norma anterior de 0,10-0,15 s entre frases.
- **Dónde se corta:** en el silencio medido en el sonido real, sin margen.
  - Nunca dentro de una palabra: si hay sonido, el corte se mueve.
  - Nunca dentro de la palabra siguiente de la grabación, aunque esa palabra se quite (caso «Ca-casi»).
  - Al apretar la unión, el corte no puede saltarse una palabra suave que se queda (caso de la «Y» perdida en IMG_5640). El programa le pone suelo y techo.
- **Palabras «estiradas»:** las que la transcripción alarga sobre una pausa o una relectura se recortan a su último trozo con voz.
- **Sonido de la unión:** fundido de 40 ms en cada unión (sustituye a los 16 ms anteriores). El final se funde, ni en seco ni con cola.
- **Imagen:** corte limpio, sin transiciones.
- **Valores en `cortar2.py`:** `HUECO = 0`, `COLA = ENTRADA = 0`, `HUECO_FRASE = .06`, `FUNDE = .04`.
- **Resultados en los últimos vídeos:**

  | Vídeo | Cortes por minuto | Silencio por unión: mediana | Silencio por unión: máximo |
  |---|---|---|---|
  | IMG_5640 | 31 | 0 ms | 10 ms |
  | IMG_5643 | 31 | 0 ms | 10 ms |

- Para medir: `medir_cortes.py`. Para oír solo las uniones: `muestra_uniones.py`.

## 3. Transcripción — `editor/transcribir.py`
- Palabra a palabra, por trozos de 20 s como máximo, partidos en los silencios. Con el audio entero se saltaba los arranques repetidos.
- Lleva un vocabulario de nombres propios (Claude, Instagram, Reels, Drive, CapCut…). Lo mal oído se corrige en `correcciones.json`.

## 4. Lo que se ve (detalle en `marca/KIT.md` y `editor/CATALOGO.md`)
- **Todo arriba.** Abajo solo si arriba está ocupado.
  - Nada encima de la cara ni de la boca: más de 1 s seguido bloquea el vídeo.
  - Nunca texto sobre texto: si una pieza cae donde va el subtítulo, el subtítulo se calla.
- **Nunca cursiva fina suelta** flotando sobre el vídeo ni sobre el cuerpo.
  - La cursiva va solo dentro del subtítulo o sobre un fondo sólido (pastilla, tarjeta, papel).
  - Las palabras añadidas van arriba, en pastillas crema con letra granate.
- **Subtítulo:** al lado de la cara solo si caben 2 palabras (≥300 px); si no, centrado debajo de la cara. Si una sola palabra no cabe a un lado, se centra (caso de «herramientas» en IMG_5643).
- **Pantallas detrás de la cabeza:** ventanas, capturas, documentos, cifras y tarjetas van grandes y bajan hasta la frente, detrás de la silueta. Las listas también van detrás, pero la cabeza nunca tapa una línea.
- **Listas:** nota blanca con puntos que se escriben, o carpetas si habla de archivos.
  - Nunca texto escrito en el aire.
  - El papel tipo Solange no le gusta.
  - Para negar una herramienta: papel blanco roto y tachado.
- **Variedad dentro del mismo vídeo:** zonas distintas, cosas detrás de la cabeza, color con motivo. Un vídeo hecho con un solo recurso le parece «simplón».
- **Márgenes de Instagram libres:** 220 px arriba, 420 abajo y 120 a la derecha. Letra mínima de 40 px.
- **El cierre** espera al titular y entra arriba.

## 5. Demostraciones (15-12): lo que le pide a Claude PASA en pantalla
- Si en el vídeo dice lo que le pide a Claude, lo pedido se enseña justo después, siempre desde el mapa:

  | Lo que pide | Cómo se enseña |
  |---|---|
  | Un antes y después | `partida`: pantalla partida grande con barra |
  | Ver otra toma | `encima`: vídeo pequeño al lado de la cara |
  | Una cifra que sube | `cifra` con `desde`: el número cuenta hasta el final |
  | Nombres de apps | Escritos en pastillas (`lista` `palabras`) |
  | «Más cálido» | `color` |

- **Sin logos:** los nombres de las apps salen escritos.
- La petición va en una caja `escrito` por cada petición, con su respuesta justo detrás. Si las peticiones van a menos de ~2 s unas de otras, se quita la caja de alguna.
- Detalle: `editor/COMO_ESCRIBIR_EL_MAPA.md`, apartado «Demostraciones». Ejemplo completo: `ejemplo/IMG_5640/mapa_V.json`.

## 6. Sonido — `editor/efectos.py`
- Efectos escasos y suaves (nunca «ding» ni golpes), al menos 10 dB por debajo de la voz. Escribir es en silencio.
- Un efecto de sonido a menos de 0,3 s de una palabra que pueda taparla bloquea el vídeo.
- Volumen final: -15 LUFS.

## 7. Comprobación antes de entregar — `editor/comprobar.py` y `editor/muestra_uniones.py`
- **Bloquea** el vídeo si:
  - falta o sobra una palabra (se vuelve a transcribir el vídeo cortado y se compara);
  - hay una repetición o un silencio largo;
  - el final queda en seco o con cola;
  - un sonido cae encima de la voz;
  - la cara queda tapada;
  - el archivo está roto.
- **Avisa** de:
  - uniones sin silencio limpio;
  - clics;
  - saltos de volumen;
  - márgenes justos.
- Resultado: ENTREGADO / ENTREGADO CON N AVISOS / BLOQUEADO. Va junto a la muestra de uniones (unos 20 s) y la hoja de fotogramas.
- Las comprobaciones con trocitos cortos de audio no son fiables. Vale la del vídeo entero.
