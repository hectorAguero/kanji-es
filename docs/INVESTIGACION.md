# Investigación de fuentes y elección de la base de datos

Fecha: 3 de diciembre de 2026. Versiones inspeccionadas: KANJIDIC2 `2026-337`, KanjiVG `r20260714`, JmdictFurigana `2.3.1+2026-11-25`, JMdict (descarga del mismo día) y scriptin/kanji-frequency (rama `master`).

## Criterios

Cada recurso se valoró por cinco criterios: licencia compatible con un mazo redistribuible, precisión lingüística, cobertura del Jōyō, estructura aprovechable por máquina y facilidad para adaptarlo al español. La popularidad no cuenta como criterio.

## Comparación

| Recurso | Qué aporta | Idioma | Licencia | Decisión |
| --- | --- | --- | --- | --- |
| **WaniKani** | Método (componentes → kanji → lecturas, respuestas escritas, una lectura objetivo) | inglés | Propietaria (Tofugu). Los términos de su API no permiten redistribuir el contenido | **Solo como inspiración del método.** No se copia ningún dato, nombre de radical ni mnemotecnia |
| **Migaku Kanji GOD** | Mazo de Anki muy completo y orientado a WaniKani | inglés | Contenido derivado de recursos con derechos; no tiene licencia de redistribución abierta | **Solo como inspiración de la interfaz.** No se reutiliza |
| **KanjiDamage** | Mnemotecnias con humor y orden por componentes | inglés | No se encontró una licencia publicada que permita derivar | Descartado: las mnemotecnias dependen de juegos de palabras en inglés y la licencia no está clara |
| **KanjiDamage + RTK** (mazo combinado) | Mezcla de KanjiDamage y las palabras clave de RTK | inglés | Hereda los problemas de ambos | Descartado |
| **Remembering the Kanji** (Heisig) | Palabras clave únicas y orden por primitivos | inglés | © Heisig / University of Hawaiʻi Press | Descartado: con derechos. Además no enseña lecturas |
| **Kanji para recordar** (Heisig, Bernabé y Calafell, Herder) | Palabras clave en español | español | © Herder | Descartado: con derechos. Se evita imitar sus palabras clave |
| **KANJIDIC2** (EDRDG) | Lecturas on/kun, grado, trazos, frecuencia, radical clásico, JLPT antiguo y **significados en español para 2.063 de los 2.136 Jōyō** | multilingüe | **CC BY-SA 4.0** | **Base principal de datos lingüísticos** |
| **KanjiVG** | Orden de trazos (SVG) y descomposición jerárquica con marcas de **componente fonético** (`kvg:phon`) y radical | — | **CC BY-SA 3.0** | **Diagramas, descomposición e imágenes de componentes** |
| **JMdict** (EDRDG) | Vocabulario con marcas de frecuencia (news1, ichi1, spec1, nfXX) y glosas en español para parte de las entradas | multilingüe | **CC BY-SA 4.0** | **Verificación de ejemplos y estadística de uso de lecturas** |
| **JmdictFurigana** | Qué lectura toma cada kanji dentro de cada palabra de JMdict | — | **CC BY-SA 4.0** | **Selección de lecturas objetivo**: mide qué lectura es productiva |
| **KRADFILE / RADKFILE** | Componentes de búsqueda por radicales | — | CC BY-SA 4.0 | Inspeccionado. KanjiVG es más preciso porque distingue posición y función |
| **scriptin/kanji-frequency** | Frecuencia en prensa, Wikipedia y Aozora Bunko | — | **CC BY 4.0** | **Frecuencia** (complementa la de KANJIDIC2, que es de prensa de los años 90) |
| **Listas JLPT de Jonathan Waller** | Clasificación N5-N1 orientativa (no existe lista oficial desde 2010) | — | CC BY | **JLPT orientativo**, tomado del campo `jlpt_new` de davidluzgouveia/kanji-data (MIT). Los campos de WaniKani de ese repositorio **no se usan** |
| **Kanji alive** | Animaciones de trazos y ejemplos | inglés | CC BY 4.0 | No usado: cubre 1.235 kanji y KanjiVG ya cubre los 2.136 |

## Conclusión

No existe ninguna base en español con licencia abierta y calidad suficiente para usarla tal cual. La arquitectura elegida es:

1. **Datos verificables** (lecturas, trazos, grado, frecuencia, descomposición, vocabulario) tomados de **fuentes abiertas y auditables**: KANJIDIC2, KanjiVG, JMdict y JmdictFurigana.
2. **Contenido pedagógico** (significado principal, sinónimos, mnemotecnias, nombres de componentes, selección de lecturas) **original y curado**, en `data/curado/`. Los significados en español de KANJIDIC2 sirven solo como punto de partida y como comprobación cruzada.
3. Un **script que valida todo el contenido curado contra las fuentes** antes de generar el mazo. Comprueba que cada lectura objetivo existe, que cada palabra de ejemplo está en JMdict con marca de uso frecuente y que usa esa lectura del kanji, entre otras cosas.

Por qué no basta con los significados en español de KANJIDIC2: son listas largas sin un término principal, mezclan acepciones raras y tienen errores de orden y estilo. Por ejemplo, el primer significado de 月 es «mes» y el de 言 es «palabras», y entre los de 土 figura «Turquía». Además faltan en 73 kanji Jōyō, la mayoría de las adiciones de 2010 (勾, 𠮟, 柿, 嫉, 鬱…).

## Selección de lecturas objetivo

Para cada kanji se mide la **productividad** de cada lectura: en cuántas palabras frecuentes de JMdict aparece, según JmdictFurigana, ponderando las marcas de frecuencia. Las variantes fonéticas se suman a su lectura base (rendaku: かわ→がわ; geminación: にち→にっ).

- **Lectura objetivo:** la más productiva.
- **Segunda tarjeta de lectura:** solo si otra lectura alcanza al menos el 30 % del uso de la principal. Si hay dos candidatas parecidas, se prefiere la de la otra familia (on frente a kun) porque da más cobertura.
- En el prototipo cada decisión está revisada a mano y justificada en `motivo_lectura`. Hay excepciones razonadas: 犬 pide primero いぬ por utilidad práctica, y 休 y 明 añaden su kun'yomi porque やすむ y あかるい son palabras básicas aunque estén algo por debajo del umbral.
- Las demás lecturas se muestran como información y, si se escriben, provocan un aviso para reintentar.

## Orden de aprendizaje

Es un algoritmo voraz con restricciones:
1. Un kanji solo está disponible cuando ya se han aprendido los kanji que lo componen.
2. Los componentes que no son kanji del mazo (亻, 氵, 龶…) se introducen justo antes del primer kanji que los usa.
3. Entre los disponibles se elige el de menor coste: 65 % frecuencia media en prensa, Wikipedia y literatura, y 35 % número de trazos.
4. Si un kanji parecido se introdujo en las últimas 6 posiciones, se penaliza (土/士, 未/末, 大/犬 quedan separados).
5. Los niveles agrupan 15 kanji en el prototipo y 36 en el borrador completo (60 niveles).
