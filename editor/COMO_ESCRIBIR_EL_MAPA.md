# Cómo escribir el mapa de un vídeo (lo único que decide la IA)

Leer SOLO `transcripcion.txt` (cada palabra lleva su número: `53:revista`). No ver el vídeo. Escribir `mapa_V.json`.
El estilo, los colores, las fuentes, la colocación y los sonidos los pone el programa: el mapa solo dice QUÉ y EN QUÉ PALABRA.

## 1. Tomas falsas — `tomas.json` (antes del corte, leyendo `transcripcion_bruta.txt`)
Lista de `[inicio, fin]` en segundos del original. Si una frase se repite, se queda SIEMPRE la ÚLTIMA toma, aunque una anterior parezca mejor o diga algo distinto (Carmen, 14-12): todas las anteriores fuera, también los trozos de la toma anterior que la última repite. Las pausas largas en que relee y las palabras «estiradas» las quita solo el programa de cortes. Quitar también las frases que la transcripción **se inventa en los silencios** («Gracias por ver el vídeo», «Gracias», «Subtítulos por…») y los «vale, vale» de antes de empezar o después de acabar.
Quitar también las frases a medias, «espera, otra vez», y lo que se dice mirando fuera. Si no hay nada que quitar: `[]`.

**Palabras mal oídas — `correcciones.json`** (mismo momento): `{"9": "Claude.", "146": "IA"}` = nº de palabra en `words.json` → texto bueno. Típicas: «Cloud» → «Claude», «la guía» cuando dice «la IA».

## 2. Subtítulos — `"subtitulos"`
```json
"subtitulos": {
  "gancho":   {"peq": "este vídeo lo editó", "ids": [0,1,2,3], "gigante": "Claude", "w_gigante": 1, "hasta": 12, "modo": "escrito"},
  "momentos": [
    {"forma": "cursiva", "w": 53, "texto": "revista"},
    {"forma": "gigante", "w": 72, "fin_w": 73, "texto": "En bruto"},
    {"forma": "bloque",  "peq": "lo mío es", "ids": [109,110,111], "w": 114, "texto": "Distinto"},
    {"forma": "lista",   "w": 124, "como": "nota"},
    {"forma": "cta",     "w": 180, "texto": "Edita", "calla": [181]}
  ],
  "cursivas": [7, 8, 18, 27],
  "color": {"calido": [35, 79], "oscuro": [93, 93]},
  "nunca": 150
}
```
- **gancho**: la primera frase como titular. Si `peq` tiene más de 3 palabras, pártela con ` | ` y repite en `ids` el número de antes de la barra (`"me he montado | mi propio"`, ids `[0,1,2,3,3,4]`). `peq` = palabras pequeñas de arriba (sus números en `ids`), `gigante` = la palabra fuerte (su número en `w_gigante`), `hasta` = número de la palabra en la que se va.
- **momentos**: 1 cada 7–10 s, nunca dos seguidos de la misma forma. `w` = palabra en la que sale.
  - `cursiva`: una palabra con carga, en cursiva grande.  ·  `gigante`: 1–2 palabras en grande detrás de la cabeza.
  - `bloque`: frase corta + palabra gigante que la remata.  ·  `cta`: el «comenta / sígueme» del final, escrito detrás.
  - `lista` (u otra forma de efecto): solo se apunta aquí para que el subtítulo deje sitio; el efecto va en `efectos`.
  - `calla`: palabras que no salen en el subtítulo porque ya las enseña el titular.
  - **Nunca un momento (`cursiva`, `gigante`, `bloque`) dentro de un `zoom`**: con la cara acercada no cabe arriba y caería sobre el cuerpo. Esa palabra va en `cursivas` (dentro del subtítulo).
- **cursivas**: palabras sueltas que van en cursiva dentro del subtítulo normal (la más importante de algunas frases, no de todas).
- **color**: dónde pide «más cálido» u «oscuro» (palabras de inicio y fin). Si no lo dice, no poner `color`.
- **nunca**: palabra donde dice «nunca» o similar con fuerza (opcional).

## 3. Efectos — `"efectos"` (lista; solo cuando lo que dice lo pide, ≈1 cada 6–10 s)
Todos van ARRIBA solos; no poner `zona`. El programa decide solo si algo espera, baja al pecho o va detrás de su cabeza (la ventana del paso siempre va detrás). Cada uno se va cuando se va su frase.
**El catálogo completo con todas las opciones está en `CATALOGO.md`.** `estilo` es opcional: sin él sale el de Carmen (el primero). Para dar variedad, cambia el estilo, nunca el mismo dos veces seguidas.
| tipo | cuándo | estilos (1º por defecto) | campos |
|---|---|---|---|
| `pasos` | dice «son N pasos» | sale solo: fila hasta 4, checklist con 5 o más | `w`, `titulos [...]`, `hasta` |
| `paso` | empieza cada paso («primero, …»). NUNCA solo «1/5» | `cabecera` · `lista` (con 5 o más: la checklist se va marcando; no repetir los nombres) · `etiqueta` (si debajo va una tarjeta) · `ventana` | `w`, `n`, `de`, `titulo` (sus palabras), `hasta` |
| `herramienta` | NOMBRA una herramienta («Whisper») o DESCRIBE lo que hace («una escucha y escribe») | `accion` (describe) · `icono` (nombra) · `captura` (hay imagen) | accion: `w, hace (escribe/corta/camara/barra/teclea), titulo` (sus palabras), `hasta` · icono: `w, nombre, texto` · captura: `w, img` o `t`, `titulo` |
| `nuestro` | nombra algo SUYO de marca: «mis colores, mis letras, mis pegatinas», «mi web/landing» | — | `items [[w,"colores"],[w,"letras"],[w,"pegatinas"],[w,"web"]]`, `hasta`, `img` (solo web) |
| `lista` | enumera puntos | `puntos` · `carpetas` (archivos) · `palabras` (palabras sueltas, ver abajo) · `tarjeta` | `titulo`, `items [[w,"texto"],…]`, `hasta` |
| `etiquetas` | niega cosas («ni X ni Y») | papel con tachado | `items [[w,"texto"],…]`, `tacha` w, `calla [ws]` |
| `cifra` | da un número o resultado | cifra grande · **cuenta** (si pide «que suba de 0 a 62»: añadir `desde`) | `w, texto, etiqueta` (etiqueta de 2-3 palabras suyas, si no se sale) · `desde`, `cuenta` (segundos, 0,9) |
| `escrito` / `burbuja` | dice lo que le pide a la IA | caja que se escribe / chat | `lineas [[w_ini,w_fin],…]` / `w, texto, quien` |
| `texto` | quita una palabra de un guion | guion con cursor | `w, clic, frase, quita, titulo, hasta` |
| `notificaciones` | mensajes/ventas que llegan | — | `items [[w,"quién","texto"],…]` |
| `documento` | menciona una guía | — | `w, titulo, hasta` |
| `corte` / `antes` / `marco` | bruto contra editado | corte: `normal` · `detras` (más grande, detrás de su cabeza) | `w, corta, hasta` / `w, hasta` / `w, hasta, cabecera, crudo` |
| `perfil` / `cta` | «sígueme» / «comenta X» | — | `w, clic, hasta` / `w, texto` |
| `zoom` | frase clave, para acercar | — | `w, hasta` |
| `partida` | DEMOSTRACIÓN: pide «divide la pantalla», «dos tomas», «antes y después» | la pantalla se parte en grande por la cara, con barra que entra; izquierda otra toma, derecha esta | `w, hasta, toma` (segundo del ORIGINAL de otra toma: una de las quitadas), `a`, `b` (etiquetas, por defecto «toma 1»/«toma 2») |
| `encima` | DEMOSTRACIÓN: pide «pon un vídeo encima» | otra toma en una ventana a su lado (nunca sobre la cara) | `w, hasta, toma`, `lado` (derecha/izquierda) |
| `flotantes` / `versiones` | SOLO si hay vídeos suyos en la carpeta | — | `w, videos, hasta` |

**Herramientas: cómo detectarlas leyendo la transcripción.** Nombre propio de app o programa (Whisper, CapCut, Claude, Drive…) → `icono`. Frase que explica qué hace algo («una corta el vídeo», «escucha y escribe», «mira si miro a cámara», «quita los silencios») → `accion` con el `hace` que mejor encaje. Si nombra y describe a la vez, `accion` con `titulo` = el nombre.

Además (opcional): `"adornos_titulares": [[w,"destello"|"asterisco"|"chispas"]]` y `"sonidos_titulares": [[w,"pop",0.6]]` (solo 3–4 en todo el vídeo).

## Reglas que no se rompen (KIT.md)
NUNCA texto suelto en cursiva fina sobre el vídeo ni encima del cuerpo: `palabras` sale arriba en pastillas (la plantilla ya lo hace).
Nada se inventa: textos de tarjetas = palabras que ella dice. Sin logos de otras empresas. Si dudas, menos efectos, no más.

### Palabras sueltas: cómo detectarlas en cualquier vídeo
- **Cuándo:** dice 2 o 3 palabras sueltas seguidas, una por idea, normalmente nombres («las tomas, mi estilo y los terminados», «silencios, gráficos»). Cada una sale como UNA palabra (quita «mis», «las», «los»), en el segundo en que la dice.
- **No si son frases** («quita los silencios»): eso va en el subtítulo o, si son puntos, en `lista` `puntos`.
- **No si son cosas de su marca** (colores, letras, pegatinas, su web, su guía…): eso es `nuestro`.
- **No si son 4 o más:** eso es `lista` `puntos`.
- **Forma:** `pastillas` por defecto; `apiladas` para variar, como mucho una vez por vídeo. Los colores de `apiladas` rotan solos: no pongas `colores` salvo que Carmen pida una pareja.
- Ejemplo: `{"tipo":"lista","estilo":"palabras","items":[[29,"tomas"],[33,"estilo"],[38,"terminados"]],"hasta":38}`

### Demostraciones (15-12): lo que le pide a Claude, PASA en pantalla
Si dice lo que le pide a Claude, lo pedido se enseña justo después (como «más cálido» → `color`). Una `escrito` por petición (`lineas` de una sola petición, `hasta` = su última palabra) y detrás su respuesta:
«divide la pantalla / dos tomas» → `partida` · «pon un vídeo encima» → `encima` · «un número que suba» → `cifra` con `desde` · «añade el logo de X» → `lista` `palabras` con los nombres ESCRITOS (nunca logos) · «más cálido/oscuro» → `color`.
Si las peticiones van muy seguidas (menos de ~2 s), se quita la caja de esa petición y queda solo la respuesta.
