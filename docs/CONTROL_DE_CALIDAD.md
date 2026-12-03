# Informe de control de calidad y limitaciones · prototipo 0.1

## Comprobaciones automáticas

Se ejecutan en cada construcción. Si alguna falla, el mazo no se genera.

| Comprobación | Herramienta | Resultado |
| --- | --- | --- |
| Hay exactamente 2.136 kanji Jōyō, sin duplicados | `extract.py`, `borrador_completo.py` | ✔ 2.136 únicos |
| Cada lectura objetivo figura en KANJIDIC2 | `build.py` | ✔ 45 lecturas objetivo (30 + 15 segundas) |
| Cada palabra de ejemplo existe en JMdict, tiene marca de frecuencia y usa la lectura indicada del kanji (JmdictFurigana) | `build.py` | ✔ 2 ejemplos corregidos durante el desarrollo (日本 no segmenta 本; 話 sustantivo se lee はなし) |
| Componentes, radicales y kanji parecidos definidos | `build.py` | ✔ |
| Ninguna respuesta aceptada compartida entre dos kanji | `build.py` | ✔ (tres coincidencias entre kanji y componente: tarjetas distintas, sin conflicto) |
| IDs y caracteres únicos | `build.py` | ✔ |
| Ningún kanji antes que sus componentes | `build.py` | ✔ |
| JS y CSS sin `{{` (Anki los tomaría como marcadores) | `build.py` | ✔ (se encontró y corrigió un comentario que rompía todas las plantillas) |
| Lógica de validación: rōmaji, kana, normalización, tildes, erratas, avisos, kanji parecidos, lectura de la comparación nativa | `node --test tests/` | ✔ 11 pruebas |
| Importación con la biblioteca oficial de Anki 26.09.5 en una colección nueva | `tests/test_mazo.py` | ✔ 36 notas, 81 tarjetas, 36 archivos multimedia presentes |
| Todas las tarjetas se renderizan sin errores de plantilla | `tests/test_mazo.py` | ✔ 81/81 |
| El anverso no muestra la respuesta | `tests/test_mazo.py` | ✔ (los datos de validación van en un bloque oculto) |
| Flujo completo en Chrome (simulador del revisor): Enter vacío, aviso y reintento, acierto → Bien, fallo → Otra vez, corrección manual, rōmaji en vivo, AnkiDroid y AnkiMobile, modo oscuro, móvil sin desplazamiento horizontal, sin errores JS en las 81 tarjetas | `tests/e2e.mjs` | ✔ 30 comprobaciones |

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
- **Borrador completo** (`dist/base-completa-borrador.*`): sin revisar. El significado propuesto es el primero de KANJIDIC2, que a menudo no es el mejor (月 → «mes», 言 → «palabras»). **73 kanji** no tienen significado en español en KANJIDIC2. Las lecturas y el orden propuestos salen del algoritmo. Comparado con la revisión manual del prototipo, la lectura principal coincide en 29 de 30 kanji y el par completo en 25 de 30. Las diferencias son decisiones pedagógicas: en 犬 se invirtió el orden a propósito, en 休 y 明 se añadió a mano la kun'yomi, y en 森 y 晴 se descartó la segunda lectura que proponía el algoritmo.

## Limitaciones conocidas

1. **Pruebas en dispositivos reales.** La lógica se probó en Chrome con un simulador que reproduce la inserción de `{{type:}}` y el formato de comparación de Anki, y la importación con la biblioteca oficial de Anki. Faltan pruebas manuales en Anki Desktop (interfaz), AnkiDroid y AnkiMobile:
   - En Desktop, el comportamiento de Enter tras un fallo se basa en la lectura del código del revisor (26.09); no se ha observado en la interfaz real.
   - En AnkiDroid, el botón de calificación depende de `buttonAnswerEase1..4`, documentado en la wiki de AnkiDroid.
   - En el peor caso la tarjeta sigue funcionando y se califica a mano.
2. **AnkiMobile y AnkiWeb** no permiten calificar desde la tarjeta: la tarjeta indica qué botón pulsar.
3. **Notas y sinónimos personales** se sobrescriben si se actualiza la nota al importar una versión nueva (ver `ARQUITECTURA.md`).
4. **Tipografía**: se usan las fuentes japonesas del sistema (Hiragino, Yu Gothic, Meiryo, Noto Sans CJK), con `lang="ja"` para forzar las variantes japonesas. Las imágenes de componentes son SVG, así que no dependen de la fuente. Un sistema sin fuentes japonesas, algo poco habitual, vería mal los kanji.
5. **Orden de tarjetas nuevas**: depende de que el mazo use el orden de recogida «Mazo», que es el valor por defecto de Anki.
6. **Kanji parecidos** en el mazo completo: falta una fuente abierta fiable. En el prototipo están curados a mano.
