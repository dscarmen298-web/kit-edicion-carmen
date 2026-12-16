# Catálogo del kit de Carmen: funciones, opciones y para qué sirve cada una (13-12-2026)

El kit se ordena por **lo que ella quiere comunicar**. Cada función tiene varias opciones (estilos), igual que los subtítulos.
- La **primera opción** de cada fila es la suya, la sobria. Sale si el mapa no dice `estilo`.
- Las demás dan **variedad sin romper las normas**. Regla de uso: no repetir el mismo estilo dos veces seguidas en un vídeo.
- Cada plantilla se construyó **una vez**. En cada vídeo, la IA solo escribe **una línea en el mapa** (qué, en qué palabra y, si quiere, qué estilo).
- La página del kit (`kit/index.html`) enseña cada opción **en movimiento** (clips en `kit/clips/`, hechos con `clips.py`).
- Las muestras de todas las opciones sobre su vídeo están en `marca/graficos/catalogo_herramientas_pasos.jpg` y `marca/graficos/catalogo_resto.jpg`.

## Normas que valen para todo
- Los gráficos van **arriba**, por encima de la cabeza. Si arriba hay algo, la pieza espera o se recorta (lo hace el programa); solo baja si no hay otra.
- **Nunca** texto suelto en cursiva fina sobre el vídeo, y nunca nada encima del cuerpo. La cursiva solo va en el subtítulo o sobre un fondo sólido.
- **No se repite el texto**: lo que enseña un gráfico se calla en el subtítulo.
- Un gráfico **entra cuando se dice y se va cuando cambia la frase**.
- **Nada se inventa**: los textos son sus palabras. Nunca logos de otras empresas: las apps salen con su inicial en los colores de Carmen.
- Hay que elegir **menos efectos, no más**: unos 1 cada 6–10 s.

## A. Subtítulos (subs.py, sección `"subtitulos"` del mapa)
| Función | Opciones | En el mapa |
|---|---|---|
| Gancho (primera frase) | **escrito** · construye · entero | `gancho {peq, ids, gigante, w_gigante, hasta, modo}` |
| Subtítulo de diario | **detrás de la cabeza, por trozos** (no se elige) | — |
| Destacar una palabra dentro del subtítulo | **cursiva en el subtítulo** | `cursivas [w,…]` |
| Momento fuerte | **cursiva grande** · gigante detrás de la cabeza · bloque (frase + palabra gigante) | `momentos [{forma, w, texto…}]` |
| Cierre escrito | **cta** (palabra gigante detrás) | `momentos [{forma:"cta", w, texto}]` |
| Tono | **cálido** · oscuro | `color {calido:[w1,w2], oscuro:[w1,w2]}` |

## B. Efectos (efectos.py, lista `"efectos"` del mapa: `{"tipo": …, "estilo": …, "w": …, "hasta": …}`)
| Función | Cuándo | Opciones (la 1ª por defecto) | Campos |
|---|---|---|---|
| **Pasos: resumen** | «son N pasos» | **hasta 4: casillas en una fila** (Yuyi) · **5 o más: checklist** hacia abajo (Sharon, Solange). Sale solo según el número | `pasos`: `w, titulos[], hasta` |
| **Paso: cada uno** | «primero…», «segundo…» | **cabecera** «2. las herramientas» (Elaine/Yuyi) · **lista**: vuelve la checklist, los hechos se marcan y el de ahora se resalta (Sharon; solo con 5 o más, coge los nombres del resumen) · **etiqueta** «02/05» (Sharon, deja sitio debajo) · **ventana** fija (Yuyi) | `paso`: `w, n, de, titulo, hasta, estilo` |
| **Herramienta** | la nombra O describe lo que hace | **accion**: se ve trabajando · **icono**: inicial + nombre + qué hace (cuando la nombra) · **captura**: imagen suya en una ventana | `herramienta`: `w, estilo, hasta` + ver abajo |
| ↳ accion, según `hace` | | **escribe** (sus palabras con su segundo, como Whisper) · **corta** (fotogramas que se tachan) · **camara** (recuadro en la cara + «mirando a cámara») · **barra** (barra que se llena) · **teclea** (texto que se escribe en la ventana) | `hace, titulo` (+ `linea` en barra, `texto` en teclea) |
| ↳ icono | | — | `nombre, texto` (lo que hace, con sus palabras) |
| ↳ captura | | — | `img` (archivo suyo) o `t` (segundo de su vídeo), `titulo` |
| **Lo nuestro** | habla de algo de su marca: colores, letras, pegatinas, web | **tarjetas de verdad**: su paleta con códigos, sus tres letras, sus adornos; web en ventana (necesita la imagen) · solo las palabras en pastillas | `nuestro`: `items[[w,"colores"|"letras"|"pegatinas"|"web"]], hasta, img (web)` |
| **Palabras sueltas** | dice 2–3 palabras sueltas (no frases) que NO son de su marca (si lo son → Lo nuestro) | **pastillas** (Apolonia, en pastilla crema) · **apiladas** (Yulimar: letra gruesa que cae y se apila, oscuro y claro alternos; las parejas rotan solas) | `lista`, estilo `palabras`, `forma`: `pastillas`/`apiladas`, `items [[w,"texto"],…]`, `hasta` |
| **Enumerar** | dice 2–5 cosas | **puntos** (nota del móvil) · **carpetas** (si son archivos, Yuyi) · **tarjeta** (Sharon) | `lista`: `estilo, titulo, items[[w,"texto"]], hasta` |
| **Negar** | «ni X ni Y», «no sé editar» | **papel roto con tachado** (Adabelis) | `etiquetas`: `items, tacha, calla` |
| **Cifra o resultado** | da un número | **cifra grande con etiqueta** | `cifra`: `w, texto, etiqueta` |
| **Pedirle algo a la IA** | dice lo que le pide | **caja** que se escribe mientras habla · **chat** (burbuja) · herramienta **teclea** | `escrito`: `lineas[[w1,w2]]` · `burbuja`: `w, texto, quien` |
| **Editar tocando el texto** | quita una palabra de un guion | **guion** con cursor (Meg) | `texto`: `w, frase, quita, clic` |
| **Prueba / resultados** | mensajes, ventas, vídeos | **notificaciones** (Yulimar) · **versiones** (reels lado a lado) · **flotantes** (sus vídeos, Sharon) · **collage** de fotos | `notificaciones` · `versiones` · `flotantes` · `collage` |
| **Documento / guía** | menciona una guía o plantilla | **documento** | `documento`: `w, titulo` |
| **Antes / después** | bruto contra editado | **corte** (la toma mala se corta, Arianmy) · **lado a lado** (pantalla granate) · **marco** (se encoge en un lienzo con el crudo) | `corte` · `antes` · `marco` |
| **Demostración** (15-12) | le pide algo a Claude y tiene que verse | **pantalla partida** en grande con barra (otra toma / esta) · **vídeo encima** (otra toma en ventana a su lado) · **número que cuenta** · nombres de apps **escritos** (nunca logos) | `partida` · `encima` · `cifra` con `desde` · `lista palabras` |
| **Cierre** | «sígueme», «comenta X» | **perfil** «Seguir → Siguiendo» · **tarjeta** de la palabra clave | `perfil`: `w, clic` · `cta`: `w, texto` |
| **Ritmo** | frase clave, cambio de tono | **zoom** · sonidos y adornos de titular | `zoom`: `w, hasta` · `sonidos_titulares` · `adornos_titulares` |

## Ocasionales (existen, pero solo si hay material)
`plano` (necesita una toma extra) · `imagen` (meme o pegatina de un archivo) · `portada` · `circulo` · `movil` · `papel` · `cabecera` · `trazo`.

## Retirado
- **Contador «1/5» suelto**: Carmen no lo quiere. Para pasos se usa `paso` (cabecera, etiqueta o ventana).
- **Palabras en cursiva fina junto a la cabeza**: prohibido. `palabras` ahora sale en pastillas arriba.

## Cómo mantenerlo
- Si algo sale una sola vez, va en el mapa. Si se repite en varios vídeos, se convierte en una opción nueva de su función (no en un efecto suelto).
- Toda opción nueva se prueba sobre un vídeo suyo con `hoja.py` (muestra de un fotograma) antes de entrar en el catálogo.

- **Ventana fija del paso (Yuyi):** va siempre detrás de la cabeza (capa con z = -1: se pinta y se vuelve a poner la silueta encima). Necesita `mask_multiclass.mp4` en la carpeta del vídeo; sin ella sale delante.
- **Papel de Solange en listas:** quitado (13-12, Carmen). Si un mapa lo pide, sale como nota con puntos.
- **Herramienta · teclea:** usa la caja de chat de Claude (la de «pedir a la IA»), no la ventana gris antigua.
- **Cierre (perfil, cta):** esperan al titular y entran arriba (como antes).
- **Corte:** `estilo` normal (por defecto) · `detras` (más grande, detrás de la cabeza).
