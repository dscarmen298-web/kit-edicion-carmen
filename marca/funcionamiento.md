# Normas de funcionamiento de los subtítulos · PROPUESTA 12-12-2026

Explican cómo decide el sistema qué sale, dónde y cuándo. Están pendientes de que Carmen las revise.
Las capas y los colores están en `subtitulos.md` y `colores.md`.

## 0 · De dónde saca la información
1. **La voz:** faster-whisper da cada palabra con su segundo exacto de inicio y fin.
2. **El sonido:** se mide el volumen y el tono de cada palabra para encontrar los **golpes**, las palabras que Carmen remarca: más fuertes, más lentas o seguidas de una pausa.
3. **La imagen:** MediaPipe encuentra en cada fotograma la cara (ojos y boca), las manos y la silueta, y con eso localiza los huecos libres.
4. **Sin guion:** el guion de Carmen es solo para ella; el sistema no lo recibe. Todo se decide **a partir de la transcripción y de la voz**, y Carmen corrige en el mapa del vídeo antes de montar.

## 1 · Cómo sabe qué es un momento especial
Claude lee la transcripción y marca cada frase en el **mapa del vídeo**. Carmen revisa el mapa antes de montar; si cambia algo, se monta con su cambio.

| Tipo de frase | Cómo la reconoce | Qué recurso le toca |
|---|---|---|
| **Gancho** | La primera frase (los primeros ~3 s) | Siempre letras grandes: bloque o palabra suelta |
| **Idea clave** | La promesa o la tesis del vídeo; frases como «la clave es», «nadie te cuenta», «lo que cambió todo»; un contraste («no es X, es Y»); una palabra que se repite; un golpe fuerte de voz | Letras grandes o cursiva sola |
| **Cifra** | Un número que importa: resultado, tiempo o dinero («30.000», «5 minutos») | Letras grandes, con la cifra como gigante |
| **Punto de lista** | «primero», «el número dos», «#3» | Letras grandes (más adelante, tarjeta de papel) |
| **Negación** | «ya no», «nunca», «dejé de» | Palabra tachada (pendiente: ahora o con los efectos) |
| **Cierre** | «comenta…», «guarda…» | Letras grandes con la palabra que hay que comentar |
| **Frase normal** | Todo lo demás | Solo subtítulo, con cursiva si tiene una palabra con peso |

## Lo medido en las referencias (12-12-2026, fotograma a fotograma)

### Cuántas veces sale (medido)
- **Gancho, siempre denso:** una palabra grande por cada golpe de voz, casi una por segundo. Yulimar mete 5 en los primeros 5 s («empecé», «subir», «así», «muchísimos seguidores», «ventas en automático»); Adabelis, 3 en 3 s.
- **Durante el vídeo, dos estilos:**
  - **Titular continuo** (Adabelis y Elaine): casi siempre hay uno en pantalla (≈70-80 % del tiempo) y cambia con cada frase, cada 3-6 s.
  - **Marcas sueltas** (Yulimar, Solange y Meg): salen en ráfagas al empezar una idea o un punto de lista y después vuelve el subtítulo solo. Yulimar tiene 12 en 51 s, la mitad en el gancho; Solange, una por punto, cada ≈10 s.
- **Sí salen seguidas:** en ráfagas de 2-4 («tu tipografía → tus colores → tus ideas → publicados» en 4 s; «subo → 30 min»). La regla «nunca dos seguidas» era un error.
- **Ceden el sitio:** cuando entra una captura o un vídeo encima, las letras grandes desaparecen.

### Cómo entran (medido a 10 fotogramas por segundo)
- **Nadie usa rebotes ni giros.** Entran de golpe o con un fundido muy corto (≤0,1-0,2 s) y salen en seco.
- **Dos momentos de entrada:**
  - **Frase entera** (Adabelis y Elaine): el bloque sale completo al empezar la frase, incluso 0,1-0,2 s antes de la primera palabra; se queda toda la frase (2-3 s) y lo sustituye el siguiente sin hueco.
  - **Al golpe** (Yulimar, Meg en el gancho): cada palabra sale exactamente cuando se dice (±0,1 s). Dentro de una frase se apilan hasta 3 líneas («ventas / en / automático», «muchísimos / seguidores») y se borran juntas en la pausa. **Estas son las líneas cayendo.**
- **Escrita:** letra a letra en ≈0,3-0,5 s, para títulos (Elaine) y la llamada final («WAITLIST», Adabelis).

### Detrás de la cabeza (medido)
- La gigante va **justo encima de la cabeza**: la línea de abajo de las letras queda a la altura de la coronilla.
- El pelo o la parte alta de la cabeza tapan **como mucho un 20 % de la letra, y siempre la parte de abajo**. Nunca se tapa una letra por la mitad ni la cara.
- Ocupa un ≈85 % del ancho, centrada sobre la cabeza, entre el 25 y el 40 % de la altura de la pantalla (Adabelis «mi sistema», «5 videos», «pedirle»; Sharon «DETRÁS»).
- Si no hay hueco encima de la cabeza (plano muy cerrado, manos arriba), no sale detrás.

### La cursiva (medido en Meg y Elaine)
- **Meg, dentro del subtítulo:** la palabra clave cambia a cursiva en el mismo sitio, **≈1,5 veces más grande** que el subtítulo normal (no un 20 %). Sale exactamente cuando la dice y dura lo que dura la palabra (0,3-0,6 s).
  - Sale **cada 4-5 s** (≈10 en 50 s) y a veces dos casi seguidas («carousel» → «story»).
  - Va en sustantivos clave y adjetivos con fuerza: «favorite», «lookbook», «brand», «impactful», «engine».
- **Elaine, en los títulos:** una palabra en cursiva por título («completely *free*», «do it *once*»), cada 6-8 s, escrita a máquina con el resto.
- **No hay ninguna referencia con una cursiva sola gigante.** La «cursiva sola como momento especial» sería nuestra; lo más cercano es la cursiva grande de Meg.

## Propuesta ajustada a lo medido · DECIDIDO 12-12-2026
- **Gancho:** denso, una palabra grande por golpe, en «al golpe» con líneas que se apilan (Yulimar) o como bloque de frase entera (Adabelis).
- **Durante el vídeo, solo cuando el momento encaja** (idea clave, cifra, punto de lista, cierre): un momento especial, y se elige uno de estos recursos:
  - letras grandes (pueden ir en ráfaga de 1-3 seguidas);
  - cursiva sola y grande;
  - la palabra detrás de Carmen.
  Después, el subtítulo solo otra vez.
- **Cursiva de diario dentro del subtítulo:** ≈1,5 veces más grande (como Meg, opción B), justo con la palabra.
  - Más o menos **una cada 2-3 frases (cada 6-10 s)**, solo en la palabra que Carmen remarca al hablar (por la entonación).
  - Nunca en los 2 s de antes ni de después de un momento especial.
  - Claude la marca en el mapa y Carmen la cambia si no le convence.
- **Detrás de la cabeza:** como mucho un 20 % tapado, solo la parte de abajo de las letras.
- **Entradas:** de golpe o fundido ≤0,15 s; salida en seco; nada de rebotes.

## 4 · Lo que nunca se tapa
- **La cara:** ningún texto toca la zona entre los ojos y la barbilla, con un margen alrededor. La única excepción es la gigante de detrás, porque queda por detrás de ella.
- **La boca:** nunca, ni siquiera de lado.
- **Las manos y lo que enseña:** si Carmen muestra algo a cámara (móvil, libro, producto), el texto se aparta de esa zona.
- **La interfaz de Instagram:** nada en la franja de arriba (≈12 %), la de abajo (≈20 %) ni el borde derecho (≈15 %), donde están los botones.
- **Un texto encima de otro:** el subtítulo y las letras grandes nunca se pisan; si no caben, el subtítulo pasa al otro lado o al centro.
- **Capturas y vídeos encima:** el subtítulo se aparta de ellos. Si ocupan toda la pantalla, se esconde.

## 5 · Que siempre se lea
- Se mide el fondo real detrás de cada texto.
  - **Texto pequeño:** contraste de al menos 4,5 a 1.
  - **Letras grandes:** al menos 3 a 1.
- Si no llega, primero se cambia el color dentro de la paleta (granate ↔ crema ↔ azul). Si sigue sin llegar, se busca otro hueco más liso, y como último recurso se le pone una sombra chocolate suave.
- **Fondos con mucho dibujo** (cuadros, estanterías): se evitan para las letras grandes.

## 6 · La revisión automática antes de enseñárselo a Carmen
Al terminar, el programa comprueba cada fotograma y lista lo que falle:
- No falta ninguna palabra dicha y no aparece ninguna palabra que no se haya dicho.
- Nada toca la cara, la boca ni las zonas de Instagram.
- Ningún texto pisa a otro.
- El contraste llega al mínimo.
- Se respetan los límites de momentos especiales.

Después Carmen lo revisa una vez. **Cada corrección suya se convierte en una norma nueva** en este archivo.

## Comprobación con cómo trabaja un editor profesional (12-12-2026)
Se ha comparado con la crítica del chat de Pablo («el kit funciona al revés de cómo trabaja un buen editor»):
- **Parte de lo que dice Carmen**, frase a frase, a partir de la transcripción y la voz: cumple.
- **Estilo fijo** (misma letra, colores y tipo de subtítulo) como fuente de coherencia: cumple; es justo lo que define esta norma.
- **Los recursos solo entran cuando la frase lo pide**, nunca para rellenar: cumple (momentos especiales).
- **Cara despejada, ningún rótulo pisando el subtítulo, ninguna frase perdida**: cumple (puntos 4 y 6).
- **Una sola revisión, y cada corrección pasa a ser norma**: cumple.
- **Corregido:** las entradas ya no van rotando por variedad, las decide el momento.
- **Fuera de esta norma, para la siguiente fase:** el mapa de «qué tiene que ver quien mira» en cada frase (la herramienta funcionando, una cifra, un ejemplo real), las recetas por tipo de vídeo y los efectos que grabó Carmen como muestrario.

## Catálogo de opciones de funcionamiento (de las referencias, 12-12-2026)
Solo dice **cuándo y cómo aparece** cada cosa. Las letras, tamaños y colores son siempre los del kit: subtítulo en Poppins, grandes en Inter Tight y cursiva en Instrument Serif. Estudio completo en `formulas.md`.

### Subtítulo de diario (siempre una línea)
| Opción | Cuándo y cómo aparece | Referencia |
|---|---|---|
| Una palabra | sale solo la palabra que se dice y la sustituye la siguiente | Yulimar, Apolonia, Solange, Meg |
| Frase corta | 2-3 palabras que se van completando; al acabar, entra la siguiente | Adabelis, Elaine, Sharon |

### Cursiva de diario
| Opción | Cuándo y cómo aparece | Referencia |
|---|---|---|
| En el sitio | la palabra remarcada cambia a cursiva justo al decirla, dentro del subtítulo | Meg |
| Dentro del titular | una palabra del titular va en cursiva | Elaine, Arianmy |

### Gancho (primeros 3-6 s)
| Opción | Cuándo y cómo aparece | Referencia |
|---|---|---|
| Titular de revista | el bloque pequeña + gigante + cursiva sale entero al empezar y se queda todo el gancho | Adabelis, Solange, Elaine |
| Gigantes al golpe | cada palabra fuerte sale gigante al decirla; se apilan hasta 3 y se borran juntas en la pausa | Yulimar |
| Gigante detrás | una palabra gigante detrás de la cabeza, con una línea pequeña encima | Sharon |

### Especiales durante el vídeo
| Opción | Cuándo y cómo aparece | Referencia |
|---|---|---|
| Titular continuo | casi siempre hay un bloque detrás de la cabeza y cambia con cada idea (cada 3-6 s) | Adabelis |
| Marcas sueltas | una gigante o una cursiva especial solo en ideas clave, cifras, listas y cierre (cada 7-10 s); después, subtítulo solo | Yulimar, Meg |
| Palabras flotantes | palabras pequeñas que se van sumando alrededor de la cabeza en una enumeración | Apolonia |
| Pantalla completa | el vídeo se va y queda la frase sola a pantalla completa (1-2 veces por vídeo) | Solange |

### Combinar sin chocar
- En cada vídeo se elige una opción de cada pieza.
- Titular continuo **o** marcas sueltas, nunca los dos.
- Las palabras flotantes y la pantalla completa se suman a la opción de especiales, como mucho una o dos veces por vídeo.
- Si el subtítulo va en el pecho, se calla mientras haya una gigante en el pecho.
