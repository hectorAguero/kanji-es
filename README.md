# Kanji ES · Mazo de kanji en español para Anki

Mazo para aprender a **reconocer, entender y leer kanji** sin pasar por el inglés. Escribes la respuesta y la tarjeta la corrige al estilo de WaniKani. No necesita complementos.

> **Estado: 1.2.2 (borrador completo).** Los 2.136 kanji Jōyō, 359 componentes y 5.131 tarjetas. El contenido de 30 kanji (el prototipo) está revisado a fondo. El resto lo redactaron agentes de IA en 36 lotes, a partir de KANJIDIC2, KanjiVG y JMdict. Un validador automático lo comprueba entero, y un consejo de modelos (GPT Sol y Gemini Neon) y Claude Opus lo han revisado; en la ronda final se revisaron completos los 36 lotes. Puede quedar algún error; si encuentras uno, usa **Notas personales** y avísanos.

[Comparar la versión estable y la beta visual](docs/BETA.md) · Se instala como mazo independiente de la estable y conserva los repasos entre betas.

## Aviso por palabra completa en 1.2.2

Si recuerdas una palabra entera donde aparece el kanji pero la tarjeta pide solo una parte, ahora verás un aviso para volver a intentarlo sin perder el repaso ni revelar la respuesta. Funciona con palabras compuestas frecuentes en lectura (como «にほんご» para 語 o «でんわ» para 電), formas conjugadas de verbos y adjetivos kun'yomi (como «やすみます» o «たべた») y expresiones más largas en significado (como «idioma japonés» para 語).

## Respuestas más breves en 1.2.1

Puedes escribir «de pie» para 立, «regresar» para 帰 y «vela» para 帆. Si ya aprendiste «ponerse de pie», «regresar a casa» o «vela de barco», las tres siguen siendo válidas. Conservamos algunas frases cuando acortarlas cambia el sentido, como «gusano de seda» para 蚕.

## Novedades de la versión 1.2

- Puedes escribir **nube** para 云 e **hilo** para 幺. Si aprendiste «nubecilla» o «hilillo», esas respuestas siguen funcionando. Los componentes son pistas visuales. 雲 y 糸 tienen sus propias tarjetas de kanji.
- 用 y 使 admiten «uso» y «usar». También puedes contestar «pago» o «pagar» para 払. En 以 la palabra principal es «desde» y sigue valiendo «a partir de».
- 方 tiene una segunda tarjeta para かた, como en 読み方 (forma de leer). La primera sigue pidiendo ほう.
- El orden inicial separa mejor los caracteres que se parecen. Al actualizar, Anki conserva el progreso y puede mantener las posiciones anteriores. Algunas notas cambian de nivel y de etiqueta.

## Capturas

| Anverso: escribes el significado | Reverso: correcto, componentes y mnemotecnia | Lectura: el rōmaji se convierte en kana |
| :---: | :---: | :---: |
| <img src="docs/capturas/1-anverso-significado.png" width="260" alt="Anverso de la tarjeta de significado de 語 con «idioma» escrito"> | <img src="docs/capturas/2-reverso-significado.png" width="260" alt="Reverso de 語: correcto, sinónimos, componentes 言 y 吾, pista fonética y mnemotecnia"> | <img src="docs/capturas/3-anverso-lectura.png" width="260" alt="Anverso de la tarjeta de lectura on'yomi de 語 con «go» convertido en ご"> |
| **Reverso de lectura: audio y palabras de ejemplo** | **Kanji parecido: te dice cuál era** | **Modo oscuro** |
| <img src="docs/capturas/4-reverso-lectura.png" width="260" alt="Reverso de lectura de 語 con botón de audio y ejemplos 日本語, 英語 y 単語"> | <img src="docs/capturas/5-kanji-parecido.png" width="260" alt="林 respondido con «bosque»: incorrecto, «bosque» es 森"> | <img src="docs/capturas/6-modo-oscuro.png" width="260" alt="Reverso de lectura de 話 en modo oscuro"> |

Capturas del simulador del revisor en tamaño de móvil (`node tests/capturas.mjs`). El botón azul de audio representa el reproductor de Anki, que el simulador no tiene; en cada aplicación se ve con su propio estilo.

## Instalación (3 pasos)

1. Descarga [`dist/kanji-es.apkg`](https://github.com/hectorAguero/kanji-es/raw/main/dist/kanji-es.apkg) (50 MB, con audio).
2. Ábrelo con Anki (doble clic, o **Archivo → Importar**).
3. Estudia el mazo **Kanji ES › Jōyō**.

No hace falta instalar complementos, Python ni fuentes, ni configurar nada. Las imágenes de trazos van dentro del archivo.

## Cómo se estudia

Hay tres tipos de tarjeta por kanji y una por componente:

| Tarjeta | Anverso | Escribes |
| --- | --- | --- |
| **Componente** (azul) | componente | su nombre en español |
| **1 · Significado** (rosa, barra clara) | kanji | el significado en español |
| **2 · Lectura** (rosa, barra oscura) | kanji, y «音 on'yomi» si se pide la on'yomi | la lectura objetivo |
| **3 · Segunda lectura** | solo si el kanji tiene dos lecturas imprescindibles | la segunda lectura |

1. Escribe la respuesta y pulsa **Enter**.
2. Para las lecturas puedes escribir en kana o en rōmaji. `kyuu` se convierte en `きゅう` mientras escribes.
3. El reverso muestra en verde o en rojo si has acertado, la respuesta correcta, la mnemotecnia y secciones desplegables con componentes, lecturas, ejemplos, trazos y datos.
4. **Audio:** al mostrar el reverso de una tarjeta de lectura suena un ejemplo. Se da prioridad a la lectura objetivo completa y, en caso de empate, a la voz humana. Si solo hay formas derivadas o con cambios de sonido, se reproduce una de ellas. Cada palabra de ejemplo tiene un botón ▶. Si prefieres silencio, activa en las opciones del mazo «No reproducir audio automáticamente». Las grabaciones son de hablantes nativos (Kanji alive y WaniKani, acento estándar); las palabras sin grabación usan voz sintética (VOICEVOX). La sección «Datos» de cada nota indica el origen.

Reglas de corrección:
- **Significados:** acepta todos los sinónimos de la lista. Ignora mayúsculas, artículos («el río»), signos y espacios de más. **Las tildes nunca se exigen**: «rio» vale por «río», «arbol» por «árbol» y «montana» por «montaña» (tampoco hace falta la ñ). Si parece una errata (una letra de diferencia en palabras de 7 o más letras), avisa y deja corregir; si la envías igualmente, decides tú. No acepta coincidencias parciales: «todavía» no vale por «todavía no».
- **Lecturas:** hiragana, katakana y rōmaji son equivalentes. Si escribes otra lectura válida del kanji, como la kun'yomi cuando se pide la on'yomi, o una variante como にっ por にち, la tarjeta **avisa y deja reintentar** sin contarlo como fallo.
- Si en la tarjeta de significado escribes una lectura, o al revés, también avisa y deja reintentar.
- Si estás seguro de una respuesta que ha recibido un aviso, pulsa **Enter otra vez** para enviarla igualmente.
- Cuando se pide la on'yomi, el anverso lleva siempre la etiqueta **音 on'yomi**. Cuando se pide la kun'yomi, dice solo **Lectura**. Así las dos tarjetas de lectura de un mismo kanji nunca son iguales. Ejemplo con 日: «Lectura 音 on'yomi» pide にち (日曜日, にちようび); «Lectura» pide ひ (日, «sol, día»). El reverso explica cada una: la on'yomi es la lectura de origen chino, habitual en compuestos; la kun'yomi es la japonesa, habitual sola o con okurigana (son tendencias, no reglas). Si escribes otra lectura válida, la tarjeta te avisa y deja reintentar.
- En el reverso de lectura, «Todas las lecturas» empieza cerrada para no mostrar la respuesta de la otra tarjeta de lectura del mismo kanji. Para que no salgan seguidas, conviene activar en las opciones del mazo «Enterrar hermanas nuevas» y «Enterrar hermanas de repaso».
- En las kun'yomi con okurigana se pide la palabra completa (やすむ, はれる). Si escribes solo la raíz (やす, は), la tarjeta avisa y deja completar. Las formas con cambio de sonido que solo aparecen en compuestos (ぷた en 真っ二つ) avisan con un mensaje propio.
- Si escribes el significado de un kanji parecido (por ejemplo 未 cuando se pide 末), la tarjeta lo marca como fallo y te dice cuál era.

### Calificación automática

| Plataforma | Acierto | Fallo |
| --- | --- | --- |
| **Anki Desktop** | Enter registra **Bien** | Enter registra **Otra vez** |
| **AnkiDroid** | botón grande **Bien** | botón grande **Otra vez** |
| **AnkiMobile (iOS)** y **AnkiWeb** | la tarjeta indica qué botón pulsar | la tarjeta indica qué botón pulsar |

Cuando la respuesta queda en «decide tú» (por ejemplo, una posible errata), Desktop y AnkiMobile indican qué tecla o botón usar y AnkiDroid muestra «Otra vez» y «Bien».

**AnkiDroid:** si la caja de respuesta aparece fuera de la tarjeta (modo clásico), el reverso evalúa igual, pero sin rōmaji en vivo ni avisos en el anverso. Para la experiencia completa, activa la opción de escribir la respuesta dentro de la tarjeta.

**AnkiWeb:** no muestra la caja nativa; la tarjeta crea la suya. Escribe, pulsa Enter y luego «Mostrar respuesta».

Los botones nativos de Anki (1-4) siguen funcionando siempre. Si la evaluación no te convence, pulsa «Contar como acierto» o «Contar como fallo», o usa directamente el botón que prefieras.

### Sinónimos y notas personales

Edita la nota (tecla **E** en Desktop) y escribe tus propios sinónimos en **Sinónimos personales**, separados por comas. Se aceptan desde ese momento y no tocan los datos originales. Tus apuntes van en **Notas personales**.

### Opcional

- **Animaciones:** se desactivan solas si el sistema pide reducir el movimiento. También puedes poner `--kz-motion: 0` al principio del estilo del tipo de nota.
- **Orden:** las tarjetas nuevas siguen el orden pedagógico del mazo (componentes antes que los kanji que los usan). Con las opciones por defecto de Anki ya funciona. Si cambiaste el «orden de recogida» de tarjetas nuevas, vuelve a «Mazo».
- **FSRS:** compatible. El mazo no toca el programador.

## Actualizaciones sin perder progreso

Cada nota tiene un identificador estable (`K-xxxxx` para kanji, `C-xxxxx` para componentes). Al importar una versión nueva del `.apkg`, Anki actualiza las notas existentes y conserva tu historial de repasos. Limitación: si Anki actualiza una nota, sobrescribe también **Sinónimos personales** y **Notas personales**. Antes de actualizar, exporta tus notas, o elige en el diálogo de importación no actualizar las notas existentes. Ver `docs/ARQUITECTURA.md`.

## Contenido del proyecto

| Ruta | Qué es |
| --- | --- |
| `dist/kanji-es.apkg` | Mazo completo listo para importar |
| `dist/kanji-es.json`, `*-kanji.csv`, `*-componentes.csv` | Base de datos del mazo completo |
| `dist/kanji-es-prototipo.*` | Prototipo de 30 kanji (para pruebas rápidas) |
| `dist/base-completa-borrador.json` / `.csv` | Borrador automático inicial, sin curar (solo referencia) |
| `dist/plantillas/` | Plantillas HTML, CSS y JS exportadas (idénticas a las del mazo) |
| `data/curado/significados.yaml` | Tabla global: un significado principal único por kanji |
| `data/curado/kanji/lote-NN.yaml`, `data/curado/componentes/` | Contenido curado por lotes: mnemotecnias, lecturas, ejemplos |
| `src/` | Código para regenerar el mazo |
| `tests/` | Pruebas: lógica de validación, importación en Anki y pruebas en navegador |
| `docs/` | Investigación, arquitectura, fuentes y licencias, control de calidad |

## Regenerar el mazo (solo para desarrollo)

Requiere Python 3.11+, Node 20+ y, para las pruebas en navegador, Google Chrome.

```bash
uv venv .venv && uv pip install --python .venv/bin/python genanki anki pyyaml numpy   # y ffmpeg para el audio
bash src/descargar_fuentes.sh             # descarga KANJIDIC2, KanjiVG, JMdict…
.venv/bin/python src/extract.py           # une las fuentes → build/kanji_fuentes.json
.venv/bin/python src/paquetes.py          # paquetes de datos por lote → build/paquetes/ (para curar)
.venv/bin/python src/validar.py data/curado/kanji/lote-01.yaml  # valida un lote
.venv/bin/python src/audio_f0.py sources/audio/wanikani sources/audio/wk_f0.json  # separa las voces de WaniKani
.venv/bin/python src/audio.py --voicevox 14  # audio de los ejemplos → build/audio/ (requiere el motor VOICEVOX en marcha)
.venv/bin/python src/build.py             # valida todo, ordena y genera dist/kanji-es.apkg
.venv/bin/python src/build.py --prototipo # solo el prototipo de 30 kanji
.venv/bin/python tests/test_mazo.py       # importa en Anki y genera el simulador
node tests/capturas.mjs                   # capturas del README (tras test_mazo.py kanji-es.apkg)
npm install && npm test                   # lógica de validación + pruebas en Chrome
```

`build/sim/index.html` es un simulador del revisor de Anki para probar las tarjetas en el navegador.

## Licencia

Contenido: **CC BY-SA 4.0**, obligatoria por KANJIDIC2, JMdict y KanjiVG. Código (plantillas, JS, scripts): **MIT**. Detalles en `docs/FUENTES_Y_LICENCIAS.md`.
