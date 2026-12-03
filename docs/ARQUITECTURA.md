# Arquitectura

## Flujo de datos

```
sources/ (descargas)                      data/curado/*.yaml (contenido original)
   │  src/extract.py                                │
   ▼                                                ▼
build/kanji_fuentes.json + vocab_index.json ──► src/build.py ──► validación ──► orden ──► dist/*.apkg
                                                                                         dist/*.json, *.csv
                                                                                         dist/plantillas/
```

`build.py` **falla** (y no genera el mazo) si una lectura objetivo no existe en KANJIDIC2, si un ejemplo no está en JMdict o no usa la lectura indicada, si falta un componente o un radical, si hay respuestas duplicadas o compartidas entre kanji, si hay IDs o caracteres duplicados, si un kanji aparece antes que sus componentes o si el JS o el CSS contienen `{{`, que Anki interpretaría como marcador de plantilla.

## Tipos de nota

**Kanji ES · Kanji**: una nota por kanji. Campos (los del encargo, con dos ajustes que se explican después):

Kanji · ID · Significado principal · Significados secundarios · Respuestas aceptadas · Lectura objetivo · Lectura objetivo 2 · On'yomi · Kun'yomi · Mnemotecnia de significado · Mnemotecnia de lectura · Mnemotecnia de lectura 2 · Radicales · Componentes · Componente fonético · Componente semántico · Número de trazos · Diagrama de trazos · Frecuencia · JLPT orientativo · Grado escolar · Nivel de aprendizaje · Ejemplos de vocabulario · Ejemplos de vocabulario 2 · Kanji similares · Origen · Notas · Notas personales · Sinónimos personales · Fuentes · Licencia · Estado de revisión · Datos de validación

- «Lecturas objetivo adicionales» se convierte en **Lectura objetivo 2**: una sola lectura por tarjeta, como pide el método. Si el campo está vacío, Anki no genera la tercera tarjeta.
- **Datos de validación** es un JSON generado por el script, que no se edita a mano. Contiene el tipo de cada lectura objetivo (on/kun), las variantes fonéticas observadas (rendaku y geminación), las respuestas aceptadas de los kanji parecidos y las formas sin tilde ambiguas.

**Kanji ES · Componente**: una nota por componente que no se estudia como kanji en el mazo. Campos: Componente · ID · Nombre · Respuestas aceptadas · Imagen · Descripción · Mnemotecnia · Aparece en · Nivel de aprendizaje · Notas personales · Sinónimos personales · Fuentes · Licencia · Datos de validación.

Cuando un componente es también un kanji Jōyō (口, 木, 日…), su tarjeta de kanji hace de componente y se ordena antes. Así no se duplican tarjetas.

## Identificadores estables

- ID de nota: `K-` o `C-` seguido del código Unicode (`K-04f11` = 休). El GUID de Anki se deriva de ese ID, así que importar una versión nueva **actualiza** la nota en lugar de duplicarla y se conserva el progreso.
- Los IDs de los tipos de nota (`1764219001`, `1764219002`) y del mazo (`1764219100`) son constantes. No deben cambiarse nunca.
- Orden de las plantillas: 1 Significado, 2 Lectura, 3 Segunda lectura. No reordenarlas: el progreso de cada tarjeta va ligado a su posición.

## Respuestas escritas sin complementos

1. **La caja de respuesta es la nativa** (`{{type:…}}`). Así Anki se encarga, en todas las plataformas, de conservar el texto entre anverso y reverso y de mostrar la respuesta al pulsar Enter.
2. En el reverso, el JS recupera lo tecleado a partir de la comparación que genera Anki: los `span.typeGood` y `span.typeBad` antes de `#typearrow`. Si no hay comparación, usa el valor guardado desde el anverso en `window` o `sessionStorage`. Después **reevalúa** con las reglas del mazo y oculta la comparación nativa.
3. **Si el JS falla**, la comparación nativa queda visible. Esa es la alternativa basada en las respuestas escritas nativas de Anki.
4. **Avisos sin penalización:** en el anverso, un manejador de `keydown` intercepta Enter cuando la respuesta está vacía, es otra lectura válida o es del tipo equivocado. Muestra el aviso y cancela el evento, de modo que el `_typeAnsPress()` de Anki no llega a mostrar la respuesta.
5. **Rōmaji a kana** en vivo, respetando la composición del IME (`compositionstart` y `compositionend`). Una «n» o «nn» final no se convierte hasta pulsar Enter. Los macrones (ō) y ー generan las dos lecturas posibles (おう/おお).
6. **Un solo manejador de teclado** en `document`, que solo actúa si el evento ocurre dentro de la tarjeta Kanji ES en pantalla. Las tarjetas de otros mazos no se ven afectadas aunque el revisor reutilice la página.
7. **Sin caja nativa** (AnkiWeb, o AnkiDroid con la caja fuera de la tarjeta): en AnkiWeb la tarjeta crea su propia caja y guarda lo escrito en `sessionStorage`; en AnkiDroid se evalúa en el reverso a partir de la comparación nativa.
8. **Lecturas objetivo de familias distintas:** si un kanji tiene dos tarjetas de lectura, una pide la on'yomi y otra la kun'yomi. `build.py` rechaza dos de la misma familia porque los anversos serían idénticos.

### Calificación automática

- **Desktop.** Se ha comprobado en el código del revisor de Anki 26.09 (`aqt/reviewer.py`, `reviewer.js`) que:
  - Enter en el reverso llama a `onEnterKey`, que responde con la tecla por defecto (Bien).
  - `pycmd("easeN")` desde la tarjeta llama a `_answerCard(N)`.
  - Con el foco en un `<input>`, las teclas llegan a la página y no a los atajos de Qt: por eso el `focusout` de `reviewer.js` devuelve el foco a la ventana.

  Con esto: en un **acierto** no se hace nada y Enter registra Bien. En un **fallo** se enfoca un campo invisible que traduce Enter o Espacio en `pycmd("ease1")` y las teclas 1-4 en `easeN`. Cualquier otra tecla quita el foco y devuelve los atajos nativos. Un clic en la tarjeta (por ejemplo, al abrir una sección) vuelve a enfocar el campo; si el foco se pierde, la tarjeta avisa de que Enter vuelve a ser «Bien» y que «Otra vez» es la tecla 1.
- **AnkiDroid:** `buttonAnswerEase1()…4()`, funciones globales documentadas en la wiki de la API de JavaScript de AnkiDroid. Se muestran botones grandes «Bien» u «Otra vez», o los dos cuando hay que decidir.
- **AnkiMobile y AnkiWeb:** no exponen una API para responder desde la tarjeta. La tarjeta indica qué botón pulsar.
- La calificación manual nunca se bloquea y FSRS no se toca.

## Actualizar el mazo

Anki actualiza las notas por GUID. Si una nota se actualiza, **se sobrescriben todos sus campos**, también Sinónimos personales y Notas personales. Para preservarlos hay dos opciones:
- En el diálogo de importación (Anki 23.10 o posterior), elegir *Actualizar notas: nunca* para conservar las notas tal como están, aunque así tampoco llegan las correcciones.
- O exportar antes las notas personales y reimportarlas como CSV que solo rellene esos dos campos.

Una alternativa más robusta, como guardar las notas personales fuera de la nota, requeriría un complemento. Queda fuera de alcance por el requisito de instalación sencilla.
