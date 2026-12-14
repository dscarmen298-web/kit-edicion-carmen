{
// Parte 2 del kit: efectos y plantillas por función. Cada clip es el resultado real del programa sobre un vídeo de Carmen (IMG_5639), sin sonido.
// b: 1 = la opción por defecto (la que sale si el mapa no dice estilo).
const FX = [
 { n: 'Pasos', when: 'Dice «son N pasos» y luego «primero…», «segundo…». El resumen sale solo según cuántos pasos son.', map: 'pasos · paso (estilo)',
   o: [['pasos-fila-4', 'Hasta 4 pasos: en fila', 'Al decir «son cuatro pasos»: las casillas entran una a una, en una fila.', 'Yuyi', 1],
       ['pasos-checklist', '5 o más: checklist', 'Al decir «son cinco pasos»: un paso por línea.', 'Sharon, Solange', 1],
       ['paso-cabecera-la-tuya', 'Cada paso: cabecera', 'El número en cursiva y su nombre, que se escribe. Va con cualquier resumen.', 'Elaine, Yuyi', 1],
       ['paso-lista-2', 'Cada paso: checklist', 'Con 5 o más: vuelve la lista, el anterior se marca y el de ahora se resalta.', 'Sharon'],
       ['paso-etiqueta-02-05', 'Cada paso: etiqueta «02/05»', 'Ocupa poco: para cuando debajo va una tarjeta.', 'Sharon'],
       ['paso-ventana-fija', 'Cada paso: ventana fija', 'Portada del paso en una ventana grande detrás de tu cabeza; puede ir cambiando de pantalla.', 'Yuyi']] },
 { n: 'Herramienta', when: 'Nombras una herramienta («Whisper») o describes lo que hace («otra escucha y escribe»).', map: 'herramienta (estilo, hace)',
   o: [['herramienta-en-accion-escribe', 'En acción · escribe', 'Tus palabras salen con su segundo, mientras las dices.', 'Arianmy', 1],
       ['herramienta-en-accion-corta', 'En acción · corta', 'Tira de fotogramas: los trozos que sobran se tachan.', 'Arianmy'],
       ['herramienta-en-accion-camara', 'En acción · cámara', 'Recuadro en tu cara y «mirando a cámara».', ''],
       ['herramienta-en-accion-barra', 'En acción · barra', 'La herramienta trabajando: la barra se llena.', 'Arianmy'],
       ['herramienta-en-accion-teclea', 'En acción · teclea', 'Lo que le pides se escribe en la caja de chat de Claude y se envía.', 'Yuyi, Sharon'],
       ['herramienta-icono-y-nombre', 'Icono y nombre', 'Cuando la nombras: su inicial en tus colores (nunca su logo), nombre y qué hace.', 'Yuyi'],
       ['herramienta-captura', 'Captura', 'Una imagen tuya en una ventana (necesita la captura).', 'Elaine, Adabelis']] },
 { n: 'Lo nuestro', when: 'Hablas de algo de tu marca: tus colores, tus letras, tus pegatinas, tu web.', map: 'nuestro (items: colores · letras · pegatinas · web)',
   o: [['lo-nuestro-colores', 'Colores → letras → pegatinas', 'Se enseña lo de verdad: tu paleta con sus códigos, tus tres letras y tus adornos. Cada tarjeta entra al decirlo.', 'Meg, Yuyi', 1],
       ['lo-nuestro-web', 'Tu web o landing', 'Tu página de verdad en una ventana (aquí, tu página de Recursos). Necesita la captura en la carpeta del vídeo.', 'Elaine'],
       ['enumerar-pastillas', 'Solo las palabras', 'Las palabras en pastillas, si no hace falta enseñar la cosa.', 'Apolonia']],
   extra: 'También son tuyas: tu guía (Documento), tus vídeos (Vídeos flotantes) y tu perfil (Cierre).' },
 { n: 'Enumerar', when: 'Dices 2 a 5 cosas seguidas.', map: 'lista (estilo)',
   o: [['enumerar-nota-puntos', 'Nota con puntos', 'Cada punto aparece y se escribe al decirlo.', 'Sharon, Meg', 1],
       ['enumerar-carpetas-yuyi', 'Carpetas', 'Si los puntos son carpetas o archivos.', 'Yuyi'],
       ['enumerar-tarjeta-sharon', 'Tarjeta', 'Los puntos se van marcando.', 'Sharon']] },
 { n: 'Palabras sueltas', when: 'Dices 2 o 3 palabras sueltas seguidas (no frases), de cosas que no son de tu marca; para esas, «Lo nuestro».', map: 'lista · palabras (forma)',
   o: [['sueltas-pastillas', 'Pastillas', 'Cada palabra sale al decirla y se van sumando arriba, en pastilla crema.', 'Apolonia', 1],
       ['sueltas-apiladas', 'Apiladas en dos colores', 'Letra grande que cae al decirla y se apila sobre tu cabeza, oscuro y claro alternos. La pareja de colores rota de un vídeo a otro.', 'Yulimar']] },
 { n: 'Negar', when: '«No sé editar», «ni X ni Y».', map: 'etiquetas (tacha)',
   o: [['negar-papel-con-tachado', 'Papel con tachado', 'Lo que niegas se tacha al decirlo.', 'Adabelis', 1]] },
 { n: 'Cifra o resultado', when: 'Das un número o un resultado.', map: 'cifra',
   o: [['cifra-o-resultado', 'Cifra grande', 'El número grande con su etiqueta.', '', 1]] },
 { n: 'Pedirle algo a la IA', when: 'Dices lo que le pides.', map: 'escrito · burbuja · herramienta teclea',
   o: [['pedir-a-la-ia-caja', 'Caja que se escribe', 'Lo que pides se escribe mientras lo dices, y se envía.', 'Yuyi, Sharon', 1],
       ['pedir-a-la-ia-chat', 'Chat', 'Burbuja de mensaje.', '']] },
 { n: 'Editar tocando el texto', when: 'Quitas una palabra de un guion.', map: 'texto',
   o: [['editar-tocando-el-texto', 'Guion con cursor', 'El cursor pulsa la palabra y desaparece.', 'Meg', 1]] },
 { n: 'Prueba y resultados', when: 'Mensajes que llegan, tus vídeos, versiones.', map: 'notificaciones · versiones · flotantes',
   o: [['prueba-notificaciones', 'Notificaciones', 'Entran una a una y empujan a las de antes.', 'Yulimar', 1],
       ['prueba-versiones', 'Versiones', 'Reels que se reproducen uno al lado del otro.', 'Meg, Adabelis'],
       ['prueba-videos-flotantes', 'Vídeos flotantes', 'Tus vídeos entran flotando.', 'Sharon, Meg']] },
 { n: 'Documento o guía', when: 'Mencionas una guía o plantilla.', map: 'documento',
   o: [['documento-guia', 'Documento', 'La guía con su título.', '', 1]] },
 { n: 'Antes y después', when: 'Bruto contra editado.', map: 'corte · antes · marco',
   o: [['antes-despues-corte', 'Corte', 'El bruto con la toma mala, y una línea que corta.', 'Arianmy', 1],
       ['antes-despues-corte-detras', 'Corte detrás de la cabeza', 'El mismo corte, más grande, con tu cabeza delante.', ''],
       ['antes-despues-lado-a-lado', 'Lado a lado', 'Bruto y editado juntos.', ''],
       ['marco-de-marca', 'Marco', 'Te encoges en un lienzo con el crudo al lado.', '']] },
 { n: 'Cierre', when: '«Sígueme», «comenta X».', map: 'perfil · cta',
   o: [['cierre-perfil-seguir', 'Perfil «Seguir»', 'El cursor pulsa Seguir y pasa a Siguiendo. Si arriba está el subtítulo del cierre, espera a que se vaya.', '', 1],
       ['cierre-tarjeta-comenta', 'Tarjeta', 'La palabra clave en grande.', '']] },
];
const box = document.getElementById('fx');
box.innerHTML = FX.map(g => `<article class="piece2"><h3>${g.n}</h3><p class="when">${g.when}</p>
 <div class="phones">${g.o.map(([id, t, d, r, b]) => `<figure class="demo${b ? ' base' : ''}"><div class="scr"><video src="clips/${id}.mp4" muted loop playsinline preload="metadata" aria-label="${t}"></video></div>
 <figcaption><h4>${t}${b ? '<small>por defecto</small>' : ''}</h4><p>${d}</p>${r ? `<p class="ref">Como ${r}</p>` : ''}</figcaption></figure>`).join('')}</div>
 ${g.extra ? `<p class="fixed">${g.extra}</p>` : ''}<p class="ref soft" style="margin-top:12px">En el mapa: <code>${g.map}</code></p></article>`).join('');
// solo se reproducen los que se ven
const io = new IntersectionObserver(es => es.forEach(e => e.isIntersecting ? e.target.play().catch(() => {}) : e.target.pause()), { threshold: .3 });
box.querySelectorAll('video').forEach(v => io.observe(v));
}
