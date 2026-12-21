# Informe de control de calidad y limitaciones · 1.2.2

Las secciones «Mazo completo» y «Council final» describen la versión 1.0 (2.136 kanji). El resto del documento recoge las comprobaciones y decisiones del prototipo (30 kanji), que siguen vigentes.

## Aviso por palabra completa (1.2.2)

- **Lecturas:** `src/build.py` incorpora en `Datos de validación` (`w`) las lecturas de palabras frecuentes de JMdict y los ejemplos del propio mazo que contienen cada kanji (46.732 entradas en 2.126 kanji, sin repetir lecturas ya válidas), junto con la clase gramatical verificada en JMdict (`c`: `v1`, `v5`, `v5s`, `v5u`, `vk`, `ai`) para cada lectura objetivo con okurigana. En `src/templates/kanji.js`, `evalReading` avisa sin revelar la respuesta cuando el usuario escribe una palabra completa (`にほんご` en 語, `でんわ` en 電) o una conjugación válida del objetivo kun'yomi (o de la otra lectura objetivo, como `やすみます` o `たべた` en las tarjetas on'yomi de 休 y 食), evitando falsos avisos en verbos godan en `-る`, irregulares y sustantivos (`切 きた`, `帰 かえた`, `行 いいて`, `来 くった`, `互 たがかった`).
- **Significados:** `evalMeaning` avisa cuando el usuario escribe una expresión de varias palabras que contiene una respuesta aceptada (excluyendo palabras funcionales como `no`, `sin`, `un`, `una`, `muy`, `más`) sin negación ni modificadores opuestos fuera del fragmento coincidente (`no`, `sin`, `ni`, `nunca`, `jamás`, `poco`, `menos`, `nada`, `anti`), diferenciando tarjetas de kanji y de componente. Así avisa en `té verde` (茶) o `pie izquierdo` (足), y mantiene `wrong` para kanji parecidos, coincidencias parciales dentro de una sola palabra (`piedra` en 足) y frases negadas u opuestas (`día sin descanso`, `poco profundo`, `no es poco profundo`).
- **Navegador de Anki y actualización:** `Datos de validación` se guarda en el atributo `data-v` (con comillas simples escapadas) para no aparecer en las columnas Pregunta y Respuesta del navegador de tarjetas. Se mantienen los identificadores estables. Al importar 1.2.1 y luego 1.2.2 en la misma colección temporal de Anki, se conservaron las 2.495 notas, las 5.131 tarjetas, los repasos de control (17) y las notas y sinónimos personales de las tarjetas editadas; las tarjetas sin editar actualizaron sus datos de validación y plantillas (las notas editadas previamente por el usuario conservan su `Datos de validación` anterior hasta que se refresquen manualmente, aunque sí reciben la plantilla nueva).

## Respuestas breves (1.2.1)

Cambiaron las palabras principales de 114 kanji y 2 componentes. Ninguna se alargó en caracteres. De las 104 que tenían tres palabras o más, 87 pasaron a una o dos. Las 17 restantes incluyen expresiones como «paso de montaña» (峠) y «a la deriva» (漂).

Se compararon las notas por ID con 1.2. El validador aceptó las 8.575 respuestas anteriores y 40 nuevas, también al quitar los signos diacríticos. Al importar 1.2 y luego 1.2.1 en la misma colección temporal de Anki, se conservaron los identificadores de las 2.495 notas y las 5.131 tarjetas, además del contador de repasos de la tarjeta de control de 方.

## Español y progresión (1.2)

- Se simplificaron 19 nombres de componentes y se actualizaron 103 mnemotecnias de significado. Cambiaron las respuestas disponibles de 41 componentes y 144 kanji. Al comparar por ID con 1.1, no se perdió ninguna respuesta ni se alargó ningún nombre. En 以 la respuesta principal pasó de «a partir de» a «desde». Se probaron las 8.370 respuestas anteriores y 205 nuevas, también sin tildes ni ñ. Se aceptan parejas revisadas como «usar» y «uso» mediante listas explícitas.
- Los nombres son ayudas visuales. Por ejemplo, «lanza» ayuda a recordar 戈, cuyo nombre como radical sigue siendo «alabarda». Entre los componentes renombrados, estos pares comparten nombre con un kanji del mazo (componente primero) — 云/雲, 幺/糸, 戈/矛, 𠂉/帽, 习/翼, 隹/鳥, 几/卓, 昏/夕, 乡/蛇 y 壴/鼓. Las tarjetas distinguen componentes y kanji.
- Se revisaron las asociaciones de lectura y se cambiaron o retiraron 18. La nueva tarjeta de 方 enseña かた en 読み方, 使い方 y 書き方. Se reutilizan los audios de esas palabras. El mazo tiene 5.131 tarjetas, de las que 2.636 son de lectura.
- Al ordenar las notas, se comprueban los parecidos en ambos sentidos. De 3.362 pares distintos indicados por al menos una nota, los que están a seis posiciones o menos bajaron de 115 a 20. Los adyacentes bajaron de 82 a 10. Se cuentan las posiciones de las notas, incluidos los componentes. La programación de Anki determina cuándo aparecen las tarjetas.
- En una colección temporal, la actualización desde 1.1 mantuvo los 2.495 identificadores de nota y las 5.130 tarjetas existentes, incluida la cifra de repasos de la tarjeta comprobada. Solo se añadió 方 (かた). La actualización de campos puede sobrescribir notas y sinónimos personales.

## Lecturas y audio (1.1)

- La prueba de las 2.635 lecturas comprueba cada objetivo y las alternativas del diccionario. Se corrigieron 20 objetivos que daban un aviso y 29 formas distintas que se aceptaban. Por ejemplo, 青 acepta あお y permite reintentar con あおい.
- El aviso de okurigana ya no muestra la solución. Se mantienen las respuestas sin tildes y sin ñ, así como todos los significados y sinónimos de la versión 1.0.
- Cambió el audio automático de 58 tarjetas. Se compara la lectura del segmento correspondiente al kanji y su terminación con el objetivo. La comprobación se basa en las transcripciones, sin una nueva revisión auditiva de cada clip.
- Se revisaron las asociaciones de 大 y 森. Se mantienen el orden de estudio y los identificadores.

## Mazo completo (1.0)

| Comprobación | Resultado |
| --- | --- |
| `validar.py` en los 36 lotes: lecturas contra KANJIDIC2, ejemplos en JMdict con la lectura objetivo, significado igual al de la tabla global, regionalismos, formato de ganchos, pistas fonéticas con familia real, pares transitivo/intransitivo | ✔ 0 errores en los 36 lotes |
| `significados.py comprobar`: un significado principal único por kanji | ✔ 2.136 kanji, 0 duplicados |
| `build.py`: sin respuestas compartidas entre kanji, orden de dependencias | ✔ 2.136 kanji, 359 componentes, 5.130 tarjetas, 2.854 imágenes, 6.207 clips de audio |
| `tests/test_mazo.py kanji-es.apkg`: importación con la biblioteca oficial de Anki, plantillas, multimedia sin huecos ni sobrantes, anverso sin pistas | ✔ 2.635 tarjetas de lectura con audio automático en el reverso |
| `node --test tests/` | ✔ 19 pruebas |

Audio: 3.155 clips de Kanji alive y 118 de WaniKani (grabaciones humanas, acento de Tokio) y 2.934 sintetizados con VOICEVOX (voz «冥鳴ひまり»). Cada clip sintetizado se comprueba contra la lectura del ejemplo: si VOICEVOX leería la palabra escrita de otra forma, se sintetiza desde el kana.


## Comprobaciones automáticas

Se ejecutan en cada construcción. Si alguna falla, el mazo no se genera.

| Comprobación | Herramienta | Resultado |
| --- | --- | --- |
| Hay exactamente 2.136 kanji Jōyō, sin duplicados | `extract.py`, `borrador_completo.py` | ✔ 2.136 únicos |
| Cada lectura objetivo figura en KANJIDIC2 | `build.py` | ✔ 45 lecturas objetivo (30 + 15 segundas) |
| Las dos lecturas objetivo de un kanji son de familias distintas (on/kun), para que los dos anversos no sean idénticos | `build.py`, `borrador_completo.py` | ✔ (corregidos 人 y 月, que pedían dos on'yomi) |
| Cada palabra de ejemplo existe en JMdict, tiene marca de frecuencia y usa la lectura indicada del kanji (JmdictFurigana) | `build.py` | ✔ 2 ejemplos corregidos durante el desarrollo (日本 no segmenta 本; 話 sustantivo se lee はなし) |
| Componentes, radicales y kanji parecidos definidos | `build.py` | ✔ |
| Ninguna respuesta aceptada compartida entre dos kanji | `build.py` | ✔ (tres coincidencias entre kanji y componente: tarjetas distintas, sin conflicto) |
| IDs y caracteres únicos | `build.py` | ✔ |
| Ningún kanji antes que sus componentes | `build.py` | ✔ |
| De dos kanji parecidos, primero el de grado escolar más bajo | `build.py` (orden) | ✔ 土 antes que 士; 本 antes que 末 y 未 |
| JS y CSS sin `{{` (Anki los tomaría como marcadores) | `build.py` | ✔ (se encontró y corrigió un comentario que rompía todas las plantillas) |
| Lógica de validación: rōmaji, kana, normalización, tildes, erratas, avisos, kanji parecidos, lectura de la comparación nativa | `node --test tests/` | ✔ 18 pruebas |
| Importación con la biblioteca oficial de Anki 26.09.5 en una colección nueva | `tests/test_mazo.py` | ✔ 36 notas, 81 tarjetas, 42 archivos multimedia presentes |
| Todas las tarjetas se renderizan sin errores de plantilla | `tests/test_mazo.py` | ✔ 81/81 |
| El anverso no muestra la respuesta | `tests/test_mazo.py` | ✔ (los datos de validación van en un bloque oculto) |
| Flujo completo en Chrome (simulador del revisor): Enter vacío, aviso y reintento, «Enter otra vez» para enviar un aviso, errata → «decide tú», acierto → Bien, fallo → Otra vez (también tras abrir secciones), corrección manual, rōmaji en vivo, significado escrito en la tarjeta de lectura, una tarjeta de otro mazo sin interferencias, Enter mantenido, Ctrl+1 (bandera) sin calificar, guiones de afijo, AnkiDroid (también en modo clásico), AnkiMobile, AnkiWeb sin caja nativa, modo oscuro, móvil sin desplazamiento horizontal, sin errores JS en las 82 tarjetas | `tests/e2e.mjs` | ✔ 55 comprobaciones |

## Revisión lingüística manual (prototipo)

Se revisaron a mano los 30 kanji y los 6 componentes, contrastando con KANJIDIC2 (es/en), JMdict y la estadística de uso:
- El significado principal es breve y cotidiano. Los sinónimos son equivalentes reales, no acepciones raras: se descartaron «Turquía» (土), «eclipse» (食) y «esperanza» (見) de KANJIDIC2.
- Las parejas parecidas quedan diferenciadas por respuestas aceptadas y notas: 林 arboleda / 森 bosque, 末 final / 未 todavía no, 土 tierra / 士 samurái, 大 grande / 犬 perro, 言 decir / 語 idioma / 話 hablar.
- Cada elección de lectura objetivo está justificada en `motivo_lectura`.
- Las mnemotecnias no se presentan como etimología. El campo «Origen» solo recoge explicaciones aceptadas, y en 青 se aclara que su 月 no es «luna».

## Datos no verificados o con reservas

- **JLPT**: no existe lista oficial desde 2010. Los niveles son los de Jonathan Waller, una estimación comunitaria, y se muestran como «orientativo».
- **Frecuencia de KANJIDIC2**: prensa de los años 90. Se complementa con prensa, Wikipedia y Aozora (scriptin). Las tres son de corpus escritos, no de habla.
- **Componente fonético**: se indica solo cuando la relación de sonido es clara (青 en 晴 y 清, 吾 en 語). KanjiVG marca 舌 como fonético en 話, pero no se recoge porque no aporta la lectura わ.
- **Borrador completo** (`dist/base-completa-borrador.*`): sin revisar. El significado propuesto es el primero de KANJIDIC2, que a menudo no es el mejor (月 → «mes», 言 → «palabras»). **73 kanji** no tienen significado en español en KANJIDIC2. Las lecturas y el orden propuestos salen del algoritmo. Comparado con la revisión manual del prototipo, la lectura principal coincide en 29 de 30 kanji y el par completo en 25 de 30 (medido tras la regla de familias distintas). Las diferencias son decisiones pedagógicas: en 犬 se invirtió el orden a propósito, en 人, 休 y 明 se añadió a mano la kun'yomi, y en 森 y 晴 se descartó la segunda lectura que proponía el algoritmo.

## Limitaciones conocidas

1. **Pruebas en dispositivos reales.** La lógica se probó en Chrome con un simulador que reproduce la inserción de `{{type:}}` y el formato de comparación de Anki, y la importación con la biblioteca oficial de Anki. Faltan pruebas manuales en Anki Desktop (interfaz), AnkiDroid y AnkiMobile:
   - En Desktop, el comportamiento de Enter tras un fallo se basa en la lectura del código del revisor (26.09); no se ha observado en la interfaz real.
   - La tarjeta no puede leer las preferencias del revisor. Tras un fallo, Enter y Espacio marcan «Otra vez» y las teclas 1-4 califican aunque el usuario haya desactivado «Enter/Espacio califica» o reasignado las teclas de respuesta. Los botones en pantalla funcionan siempre.
   - En AnkiDroid, el botón de calificación depende de `buttonAnswerEase1..4`, documentado en la wiki de AnkiDroid.
   - En el peor caso la tarjeta sigue funcionando y se califica a mano.
2. **AnkiMobile y AnkiWeb** no permiten calificar desde la tarjeta: la tarjeta indica qué botón pulsar. AnkiWeb no muestra la caja `{{type:}}`: la tarjeta crea la suya y evalúa en el reverso lo que se escribió.
   - **AnkiDroid en modo clásico** puede poner la caja de respuesta fuera de la tarjeta. Entonces no hay rōmaji en vivo ni aviso con reintento en el anverso, pero el reverso evalúa igual. Recomendación: activar en AnkiDroid la opción de escribir la respuesta dentro de la tarjeta.
   - **Erratas:** una respuesta a una letra de distancia en palabras largas no se da por buena: avisa y, si se envía igualmente, el reverso pide decidir (sin calificación automática).
3. **Notas y sinónimos personales** se sobrescriben si se actualiza la nota al importar una versión nueva (ver `ARQUITECTURA.md`).
4. **Tipografía**: se usan las fuentes japonesas del sistema (Hiragino, Yu Gothic, Meiryo, Noto Sans CJK), con `lang="ja"` para forzar las variantes japonesas. Las imágenes de componentes son SVG, así que no dependen de la fuente. Un sistema sin fuentes japonesas, algo poco habitual, vería mal los kanji.
5. **Orden de tarjetas nuevas**: depende de que el mazo use el orden de recogida «Mazo», que es el valor por defecto de Anki.
6. **Kanji parecidos**: no hay una fuente abierta fiable. En el mazo completo los propusieron los agentes que redactaron cada lote, a partir de la forma y de los componentes; pueden faltar pares.
7. **舌:** en el prototipo es un componente (`C-0820c`); en el mazo completo es un kanji (`K-0820c`), porque es Jōyō. Quien haya estudiado el prototipo verá una nota nueva; la de componente puede borrarse.
8. **Contenido redactado por IA:** 2.106 de los 2.136 kanji los redactaron modelos y los revisaron otros modelos, no una persona. El validador descarta los errores mecánicos; los de criterio (un significado discutible, una mnemotecnia floja) pueden quedar.
9. **Audio sintetizado:** el acento tonal de VOICEVOX es bueno pero no perfecto en palabras poco comunes. Las grabaciones humanas tienen prioridad cuando existen.

## Revisión del council (GPT Sol y Gemini 4 Neon)

| Ronda | GPT Sol | Gemini 4 Neon |
| --- | --- | --- |
| 1 | 6.5/10 | 7.5/10 |
| 2 | 7.8/10 · aprobar con correcciones | 8.2/10 · aprobar con correcciones |
| 3 | 8.5/10 · aprobar con correcciones (un falso acierto: カー por か, corregido en `0f33adb`) | 9.0/10 · aprobar, solo detalles menores |

Ronda 1, aceptado y corregido: anversos idénticos en 人 y 月 (dos on'yomi), manejador de teclado global que afectaba a otros mazos, pérdida del foco tras abrir secciones, significado destrozado por la conversión a kana en la tarjeta de lectura, casos de rōmaji (nn, n', dzu, macrones, guiones), formas kun aceptadas en tarjetas on'yomi, tolerancia de erratas demasiado laxa, AnkiWeb sin caja de respuesta, botones en AnkiDroid cuando hay que decidir, estado de secciones compartido entre tarjetas, 三 antes de 二, límites de nivel, etiqueta jlpt::N0, contraste en modo oscuro, componentes sin glifo (龶), notas de 月 y 明, mnemotecnias de 言 y 士.

Ronda 2, aceptado y corregido: AnkiDroid en modo clásico duplicaba la caja (la caja propia ahora es solo para AnkiWeb, y la plataforma se detecta por las clases del revisor, no por el navegador), guiones de afijo convertidos en vivo (`-bi` → ーび), Enter mantenido confirmaba un aviso, significados con tilde o ñ escritos en la tarjeta de lectura, Ctrl/Cmd+tecla calificaba en vez de poner bandera, abrir una sección hacía saltar los botones, el aviso de foco perdido afirmaba algo que depende de una preferencia de Anki, un aviso se podía confirmar tras editar, 青 mostraba «月 luna» como componente (ahora «forma de 月, aquí no es luna»), «rio» sin tilde (pretérito de reír), el componente 龶 en texto en su reverso.

Ronda 3, aceptado y corregido: el ー final se aceptaba como guion de afijo y daba por buena una vocal larga (カー por か). Ahora solo los guiones en los extremos se tratan como afijo y se conservan como «-» al convertir en vivo.

Ronda 2, aplazado al mazo completo: en el borrador automático, una raíz kun idéntica a una on'yomi (死: シ / し(ぬ)) se cuenta como on. Corregirlo exige distinguir el uso con okurigana; se hará al curar los lotes.

Rechazado, con motivo:
- **Mnemotecnia de lectura para las 45 lecturas:** la especificación pide priorizar mnemotecnias útiles sobre artificiales. Las lecturas muy frecuentes (いち, に, ひ…) se aprenden con el vocabulario.
- **Aceptar «bosque» en 林:** la especificación pide distinguir kanji parecidos. 林 arboleda / 森 bosque se mantiene; «bosque» en 林 cuenta como fallo y explica que es 森.

## Comparación ciega con otro prototipo (GPT Sol, Gemini 4 Neon, Claude Fable 5.2)

Se compararon dos `.apkg` del mismo encargo sin decir a los revisores cuál era cuál: este mazo (mazo-2) y otro prototipo de 30 kanji (mazo-1). Los revisores puntuaron la versión de `366966d` (antes de la ronda 3).

| Revisor | mazo-1 | este mazo | Ganador |
| --- | --- | --- | --- |
| GPT Sol | 8,4 | 8,2 | mazo-1 |
| Gemini 4 Neon | 6,6 | 8,4 | este mazo |
| Claude Fable 5.2 | 6,5 | 8,0 | este mazo |

Adoptado después de la comparación (`9df9e62`, `c07d0be` y siguiente):
- Kun'yomi con okurigana: se pide la palabra completa; la raíz sola (やす, は) u otra forma de la misma palabra (はれ) avisa.
- La ñ es una letra: «montana» avisa («Ojo con la ñ»). Una tilde en otro sitio («arból») avisa. Las palabras que sin tilde son otras (té/te, río/rio) avisan en vez de penalizar.
- Sin etiqueta on/kun en el anverso cuando el kanji tiene una sola tarjeta de lectura (la etiqueta va en la plantilla, no depende del JS).
- Formas de compuestos o derivados (ぷた en 真っ二つ, がた en 物語る, やすみ) avisan con su propio mensaje.
- De dos kanji parecidos, primero el de grado escolar más bajo (土 antes que 士; 本 antes que 末 y 未).
- 林 muestra 木 + 木; las mnemotecnias de 吾 y 舌 explican 五 y 千 sin depender de ellos; «traje de baño» en vez de «bañador»; notas sin entidades HTML.

No adoptado, con motivo:
- **Segundas tarjetas para 体 (からだ) y 土 (つち):** no llegan al umbral de uso en compuestos; la palabra suelta se explica en las notas y se aprende como vocabulario.
- **Formulario propio con botón «Comprobar» en todas las plataformas (idea de mazo-1):** duplicaría la caja de respuesta en AnkiDroid y AnkiMobile. Se mantiene la caja nativa; en el móvil, la tecla Intro del teclado debería dar el mismo aviso con reintento (sin verificar en un dispositivo real).
- **Preset de opciones propio y formato `.anki21`:** genanki no los genera. El orden ya funciona con las opciones por defecto (orden de recogida «Mazo»). Se revisará al construir el mazo completo.

## Council de color (GPT Sol 7,5 · Gemini 4 Neon 7,5 · Claude Fable 5.2 7)

Pregunta: ¿color distinto por tipo de tarjeta (significado / on'yomi / kun'yomi) y reverso teñido según acierto o fallo?

| Propuesta | GPT | Neon | Fable | Decisión |
|---|---|---|---|---|
| Significado vs lectura | Sí, solo la barra | Parcial, solo la barra | Parcial, solo la barra | **Adoptado**: en oscuro la barra de significado pasa a clara (`#d9d9de`); lectura sigue casi negra con borde. Misma regla en ambos temas: barra clara = significado, oscura = lectura. |
| Color on vs kun | No (texto) | Sí (color + forma + 音/訓) | No (forma) | **Sin color nuevo** (2 de 3). Etiqueta a 14 px: on = sólida con 音, kun = contorno con 訓. |
| Teñir el reverso | Parcial (solo el bloque) | Parcial (solo el bloque) | No | **Solo el bloque del resultado** (2 de 3), con los tokens `--kz-*-bg`; nunca la página entera. «Sin respuesta» queda neutro. |
| Ámbar de aviso (4,07:1) | Corregir | Corregir | Corregir | **Adoptado**: `#8a5700` (5,64:1); pastilla con texto blanco en claro. |
| Componente en oscuro (3,68:1) y rótulo con opacidad | — | — | Corregir | **Adoptado**: `#1565c0` en ambos temas; sin `opacity` en el rótulo. |

Rechazado por los tres: teñir el fondo de toda la tarjeta (fatiga en sesiones largas; el fondo de `.card` no cubre toda la pantalla en todos los clientes) y tocar el héroe magenta/azul.
Contraste comprobado con script para todos los pares nuevos: todos ≥ 4,5:1. Sin verificar todavía en AnkiDroid, AnkiMobile ni en el tema oscuro de AnkiWeb.

## Council on'yomi/kun'yomi (GPT Sol 8 · Gemini 4 Neon 8,5 · Claude Fable 5.2 7,5)

- Color distinto para on/kun en la barra: **no** (3 de 3).
- Quitar la etiqueta y dejar solo «Lectura» en ambas tarjetas (B), «Otra lectura» con pista (C), una sola tarjeta (D) o pistas tipo «en compuestos» (E): rechazadas (3 de 3). Las tres recomendaron mantener una señal que distinga las dos tarjetas.
- **Decisión del usuario, compatible con eso:** la on'yomi lleva siempre «音 on'yomi» (también con una sola tarjeta); la kun'yomi dice solo «Lectura». Las dos tarjetas de un kanji siguen siendo distintas.
- Adoptado de Fable y GPT: el reverso explica on/kun en una línea; la descripción del mazo y el README también. Los avisos ya no nombran la familia cuando el anverso no la muestra.
- Adoptado de Fable: «Todas las lecturas» empieza cerrada en el reverso de lectura (mostraba la respuesta de la tarjeta hermana); el README recomienda enterrar hermanas.
- No adoptado (solo Neon): quitar 音/訓 de la etiqueta.

## AnkiMobile (captura del usuario en iOS)

El reverso se abría desplazado: Anki y AnkiMobile desplazan hasta el elemento `id="answer"`, y el kanji y el resultado ✓/✗ quedaban bajo la barra superior. Se quitó el ancla y el kanji del reverso es más compacto en móvil; E2E comprueba que el resultado se ve sin desplazar a 390 px. Pendiente de confirmar en el iPhone.

## Council de secciones del reverso en móvil (GPT Sol 7 · Gemini 4 Neon 6 · Claude Fable 5.2 6)

A partir de la grabación del usuario en AnkiMobile (build/video-ios/).

| Punto | GPT | Neon | Fable | Decisión |
|---|---|---|---|---|
| Significado: Componentes y Mnemotecnia fijas | Sí | Sí | Sí | **Adoptado** |
| Lectura: Mnemotecnia de lectura y Palabras con esta lectura fijas | Sí | Sí | Sí | **Adoptado** |
| Lista plana en vez de tarjetas con borde | Sí | Sí | Sí | **Adoptado** (encabezados de 12 px, separadores finos) |
| Cabecera del reverso más compacta en móvil | Sí | Sí | Sí | **Adoptado** (kanji 56–72 px, sin rótulo, barra fina) |
| Estado guardado de secciones | Conservar donde siga plegable | Claves nuevas | Clave v2 | **Adoptado**: `kanjiES.sections.v2` |
| Un único «Más» frente a filas plegables separadas | Único | Único | Separadas | **Único «Más»** (2 de 3), con pista de su contenido |
| Ejemplos en el reverso de Significado | En «Más» | Plegados | Fijos | **En «Más»** (2 de 3) |
| No repetir la respuesta al acertar | Una sola vez | Ocultar la caja | Tira fina | **Tira «✓ Correcto»**; lo escrito solo se repite si es un sinónimo o variante; la caja de respuesta se queda (muestra los secundarios) |
| Kanji parecidos fijos | No | Sí | No | En «Más» (el fallo por parecido ya lo explica el resultado) |

Pendiente: «An image is missing: kvg-04e09.svg» en el iPhone. El SVG está en el .apkg (42 archivos multimedia); probablemente la sincronización de medios no había terminado. Verificar con «Comprobar multimedia» en AnkiMobile.

## Tildes (decisión del usuario)

Las tildes y la ñ nunca se exigen en los significados: «rio» = «río», «arból» = «árbol», «montana» = «montaña». Se eliminan los avisos de tilde ambigua (lista AMBIG), tilde mal colocada y ñ. Prima la comodidad al teclear sobre distinguir pares como té/te o año/ano.

## Council final del mazo completo (lotes 17–36)

Cada lote lo revisó un modelo distinto del que lo escribió: GPT Sol y Gemini Neon revisaron los lotes de Opus, y Opus revisó los de Neon (18, 20, 21 y 24). Formato del encargo: `docs/BRIEF_REVISION_FINAL.md`.

| Lotes | Revisor | Puntuación | Correcciones aplicadas |
| --- | --- | --- | --- |
| 18, 20, 21, 24 | Claude Opus | 7,5/10 en los cuatro | 107 |
| 17, 19, 22, 23 | GPT Sol | 8/10 | 32 (+ 4 en la ronda de significados) |
| 25–27 | GPT Sol | 7,5/10 | 33 (+ 3 en la ronda de significados) |
| 28–31 | Gemini Neon | 8/10 | 28 |
| 32–36 | Gemini Neon | 8/10 | 22 (3 rechazadas) |

Rechazadas, con motivo: 羨 (KANJIDIC2 no da うらや.ましい y 羨ましい no es ejemplo válido de うらや.む), 凝 (intercambiar las lecturas dejaría una kun que no expresa el significado principal), «agosto» como gancho de あご (la sílaba es *gos*; se usó «agotado»).

Patrones encontrados y corregidos en todos los lotes revisados: reglas de sonorización «en compuestos suena…» que los propios ejemplos contradecían, ganchos de lectura con sílabas que no existen en la palabra española («ganas» para がん), 金 llamado «dinero» en objetos de metal, sustantivos glosados como verbos, regionalismos (el validador rechaza ahora también guindilla, prismáticos y jaleo).

### Significados dudosos

Sol y Neon votaron por separado 54 significados de la tabla global. Si los dos pedían cambiar, se cambió (eligiendo la redacción). Si no coincidían, decidió el coordinador:

| Kanji | Antes | Ahora | Decisión |
| --- | --- | --- | --- |
| 涯 寧 隻 挨 坪 箇 喚 激 審 准 賃 虞 覧 栽 | horizonte, más bien, embarcación, acercarse a saludar, área de tatami, unidad de cómputo, hacer venir, intensificarse, deliberación formal, rango adjunto, importe, preocupación, contemplación, plantar a mano | confín, cortés, contador de barcos, saludar, tsubo, contador general, llamar a voces, impetuoso, escrutinio, adjunto, alquiler, posible riesgo, vistazo, cultivo | Los dos |
| 盛 | auge | amontonar | La lectura que se enseña es も.る (盛る, 大盛り); «auge» queda como secundario con la lectura2 せい |
| 漫 輩 薦 館 随 罪 態 | desbordado, gente del grupo, postular, recinto, ir con, culpabilidad, modo de ser | sin rumbo, camarada, recomendar candidatos, edificio público, seguir la corriente, crimen, actitud | Más natural y más cerca de las palabras frecuentes (漫画, 先輩, 推薦, 図書館, 追随, 犯罪, 態度) |
| 琴 絡 棋 | arpa japonesa, entrelazar, ajedrez japonés | cítara japonesa, entrelazarse, juego de tablero | Propuestas de Sol en su lote |
| 節 殿 苛 頓 慢 匿 遇 憂 棟 醸 栃 載 | — | sin cambio | Uno de los dos pedía mantener y el cambio propuesto no era claramente mejor |

煩 mantiene «molestar», pero ahora enseña わずら.わす (煩わす), que sí expresa ese sentido.

## Council final del mazo completo (lotes 01–16)

Misma regla: cada lote lo revisó un modelo distinto del que lo escribió (Sol revisó los de Neon, Neon los de Sol; los dos de Opus, 11 y 14, se repartieron). Opus aplicó las correcciones.

| Lotes | Revisor | Puntuación | Lo principal |
| --- | --- | --- | --- |
| 01, 02, 04, 06 | Gemini Neon | 8/10 | Kun N5 sin tarjeta (ひがし, きた, かみ, うま, いけ, おっと, こころ, ちから…); 中 no aceptaba «dentro» ni «centro»; mnemotecnias que no explicaban todos los trazos (事, 首, 主, 半, 丹, 無) |
| 03, 05, 07, 08 | GPT Sol | 8,5/10 | Ejemplos con el verbo de la pareja (付く en 付ける, 返る en 返す, 抜ける en 抜く); transitividad en respuestas aceptadas; まもる, から y otras kun N4 |
| 09, 11, 12, 15 | Gemini Neon | 8,2/10 | 座る, 忙しい, 苦しい y 努力 sin tarjeta; regionalismos (bus, balde, hielera, celular, frijol); tres ganchos con sílabas que no existen |
| 10, 13, 14, 16 | GPT Sol | 8/10 | 侍 y 柳 pasan a さむらい y やなぎ (también 丘, 胸, 珍); trazos sin explicar en 挙 y en 誉, 塁 y 監 (lotes 25–27) |

Cambio de regla: el techo de `lectura2` en los lotes 01–08 (los ~480 kanji más frecuentes) pasa de un tercio a la mitad del lote. El techo de un tercio obligaba a dejar en notas vocabulario N5 básico (東 ひがし, 北 きた).

Significados: cada propuesta venía de un solo revisor (46 en total). Se cambiaron 17, solo cuando el actual era engañoso o no cubría el sentido de las palabras frecuentes y la alternativa era breve: 活 actividad, 恋 amor romántico, 面 superficie, 匹 contador de animales, 剣 espada recta, 伏 postrarse, 片 un solo lado (con lectura かた), 府 gobierno, 仲 relación personal, 階 piso de edificio, 掛 colgar algo, 席 puesto, 房 cuarto, 束 manojo, 旨 idea principal, 覚 memorizar, 厚 grosor. No se cambiaron los que dan nombre a componentes muy usados (寸 pulgada, 斤 hacha, 貝 concha, 臣 súbdito) ni las propuestas largas de teclear («contar objetos planos»). Las mnemotecnias de otros kanji que usaban esos nombres se adaptaron (版, 指, 速, 腐, 麺…); el componente 𠔉 pasa a llamarse «fajo» para no chocar con 束.
