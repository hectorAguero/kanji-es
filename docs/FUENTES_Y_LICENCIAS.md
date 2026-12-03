# Fuentes y licencias

## Licencia del mazo

- **Contenido** (datos, significados, mnemotecnias, ejemplos): **CC BY-SA 4.0**. Es obligatoria porque el mazo deriva de KANJIDIC2 y JMdict (CC BY-SA 4.0) y de KanjiVG (CC BY-SA 3.0, compatible hacia 4.0). Cualquier redistribución o modificación debe mantener la atribución y la misma licencia.
- **Código** (`src/`, `tests/`, plantillas HTML, CSS y JS): **MIT**.
- **Audio**: cada clip conserva la licencia de su origen (tabla de abajo). Los clips de Kanji alive (CC BY 4.0) y de WaniKani/Tofugu (CC BY-SA 4.0) son compatibles con la licencia del mazo. Los clips sintetizados con VOICEVOX **no** están bajo CC BY-SA: se rigen por las condiciones de la voz usada (冥鳴ひまり: uso comercial y no comercial permitido con la mención «VOICEVOX:冥鳴ひまり»; https://meimeihimari.wixsite.com/himari/terms-of-use). Quien redistribuya el mazo debe mantener esa mención. Cada nota indica en «Datos» de dónde viene su audio.

## Fuentes usadas

| Fuente | Versión | Licencia | Uso en el mazo | Atribución |
| --- | --- | --- | --- | --- |
| KANJIDIC2 | 2026-337 | CC BY-SA 4.0 | lecturas on/kun, número de trazos, grado escolar, frecuencia (prensa), radical clásico; significados en español como referencia | Electronic Dictionary Research and Development Group (EDRDG), https://www.edrdg.org/edrdg/licence.html |
| JMdict | descarga del 2026-12-03 | CC BY-SA 4.0 | verificación de las palabras de ejemplo y estadística de uso de las lecturas | EDRDG |
| JmdictFurigana | 2.3.1+2026-11-25 | CC BY-SA 4.0 | lectura de cada kanji dentro de cada palabra | Doublevil, https://github.com/Doublevil/JmdictFurigana |
| KanjiVG | r20260714 | CC BY-SA 3.0 | diagramas de orden de trazos (SVG sin modificar) e imágenes de componentes (extraídas de los SVG) | Ulrich Apel y colaboradores, https://kanjivg.tagaini.net |
| kanji-frequency | master (2026-12-03) | CC BY 4.0 | frecuencia en prensa, Wikipedia y Aozora Bunko | Dmitry Shpika (scriptin), https://github.com/scriptin/kanji-frequency |
| Listas JLPT de Jonathan Waller | vía kanji-data | CC BY | nivel JLPT orientativo | Jonathan Waller, http://www.tanos.co.uk/jlpt/ ; datos convertidos por David Gouveia (kanji-data, MIT) |

### Audio

| Fuente | Licencia | Uso en el mazo | Atribución |
| --- | --- | --- | --- |
| Kanji alive (`kanji-data-media`, audio de ejemplos) | CC BY 4.0 | grabaciones de palabras de ejemplo (voces nativas). Cambios: recortado de silencios, normalización de volumen y recodificación a MP3 mono de 40 kbps | Kanji alive, https://kanjialive.com · https://github.com/kanjialive/kanji-data-media |
| Japanese vocabulary pronunciation audio (WaniKani, audio antiguo) | CC BY-SA 4.0 | solo la voz masculina de Tokio (la femenina tiene acento de Kansai según su README; se separa por el tono medio, < 170 Hz). Mismos cambios que arriba | Tofugu y WaniKani, https://github.com/tofugu/japanese-vocabulary-pronunciation-audio |
| VOICEVOX 0.26.2, voz 冥鳴ひまり (ノーマル) | condiciones de la voz (ver arriba) | síntesis de las palabras de ejemplo sin grabación | VOICEVOX:冥鳴ひまり, https://voicevox.hiroshiba.jp |

En las notas, el campo **Fuentes** resume estas atribuciones y el campo **Licencia** indica CC BY-SA 4.0. Los SVG de KanjiVG conservan su cabecera de copyright, y los SVG de componentes llevan un comentario de atribución.

## Recursos consultados pero no usados

WaniKani, Migaku Kanji GOD, KanjiDamage, Remembering the Kanji y Kanji para recordar. Se analizaron como referencia de método y de interfaz, pero **no se copia ningún contenido**: ni significados, ni palabras clave, ni nombres de radicales, ni mnemotecnias, ni orden. Los motivos están en `docs/INVESTIGACION.md`.

## Contenido original

Son originales de este proyecto: el significado principal y los sinónimos, los nombres de los componentes, las mnemotecnias, la selección razonada de lecturas, las traducciones de los ejemplos y las notas. Las mnemotecnias se presentan como recursos de memoria, **no** como etimología. Cuando se da información histórica, va en el campo «Origen» y se limita a explicaciones aceptadas: pictogramas clásicos, y 本 y 末 como indicativos sobre 木.
