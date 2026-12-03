Tarea: escribir el contenido curado de un lote de 60 kanji para un mazo de Anki de kanji en español (estilo WaniKani, respuestas escritas).
Proyecto: /Users/hectoraguerobrisso/.t3/scratch/2026-12-03-usa-council-proyecto-mazo-definitivo-49bbcb5b/kanji-es
Tu lote: NN, el número que te indica el mensaje (sustituye NN por él en todas las rutas). Trabaja solo en tu archivo.

Lee primero:
1. docs/GUIA_DE_CURACION.md completo: son las reglas (formato, significado único, lecturas, componentes, mnemotecnias, ejemplos).
2. data/curado/prototipo.yaml, bloque `kanji:`: 30 kanji ya revisados; imita su estilo y calidad (mnemotecnias concretas que nombran los componentes, motivos de lectura, notas útiles).
3. Tu paquete: build/paquetes/lote-NN.json. Por cada kanji: lecturas de KANJIDIC2, significados en/es, uso de cada lectura en palabras frecuentes, lectura(s) propuesta(s), componentes de KanjiVG con «nombre_en_el_mazo» (el nombre que tiene en el mazo; para kanji Jōyō es su significado principal de la tabla global) y palabras candidatas de JMdict por lectura (con glosas en/es).
4. El significado principal ya está decidido: `significado_fijado` en tu paquete (tabla global data/curado/significados.yaml). Cópialo exacto; si te parece claramente mal, mantenlo igualmente y dilo en tu respuesta final. Una respuesta aceptada o secundaria puede coincidir con el principal de otro kanji (solo es aviso).

Fallos que el council encontró en las tandas anteriores y que NO debes repetir (están en la guía, léela entera; el validador detecta muchos):
- Ejemplos con lecturas minoritarias de JMdict (前半 ぜんぱん, 各国 かくこく, 小雨 こあめ, 南西 みなみにし): usa la lectura estándar. Comprueba que la palabra contiene de verdad la lectura objetivo (素直 no es なお.す).
- lectura2: un tercio del lote es el TECHO, no una cuota. Kun solo si es palabra básica y expresa el significado principal, aunque el paquete la proponga (直 «directo» ≠ なお.す). Nunca 〜つ ni kun en numerales. Mínimo 2 ejemplos2.
- mnemo_lectura: como mucho 1 de cada 6 kanji. Sonido exacto en una palabra española común (なみ «tsunami», さん «sandía»); nada de «quince»→き, «cuatro»→く, «isla»→い, «yo»→よ, ni ganchos de una vocal. NO pongas pistas del componente fonético (la tarjeta ya lo muestra con `fonetico`). Formato: «… → かな.» sin comillas envolventes.
- mnemo_significado: fiel al dibujo, nombres exactos del mazo (o los de componentes_nombres si los usas), termina en el significado PRINCIPAL; nada violento; evita la muletilla «cartel/letrero/etiqueta que dice…».
- aceptadas_extra: solo flexiones, sinónimos estrictos y variantes regionales; un sentido distinto va en secundarios.
- notas: solo hechos comprobables (是非 es ぜひ, 馬車 es ばしゃ).
- fonetico: solo si `serie_fonetica.comparten_on_con_este` del paquete no está vacío.
- Ejemplos de una lectura kun: la misma palabra, no su pareja transitiva/intransitiva (渡る ≠ 渡す); la forma que coincide con el principal (なら.べる «alinear»).
- fonetico solo si una tarjeta enseña esa on'yomi; con fonetico, normalmente sobra mnemo_lectura. El gancho debe cubrir TODO el kana tras la flecha dentro de una sola palabra; la h española es muda («hamaca» no da はま).
- Usa los nombres actuales del paquete (nombre_en_el_mazo); no los sobrescribas con componentes_nombres salvo que el componente signifique otra cosa en ese kanji.
- Glosas precisas (特急 «tren expreso», 研究室 «laboratorio», 以上 «… o más; como mínimo»). Español neutro (el validador rechaza coger, coche, tarta, ordenador…).

Escribe data/curado/kanji/lote-NN.yaml con los 60 kanji del paquete, en el mismo orden. En las mnemotecnias usa los nombres de los componentes tal como figuran en el mazo (nombre_en_el_mazo) y pon el carácter entre paréntesis la primera vez: «Una persona (亻) apoyada en un árbol (木)…». Escribe mnemo_lectura solo cuando haya un gancho natural en español. Para kanji poco frecuentes elige igualmente ejemplos de los candidatos, prefiriendo las palabras más comunes. Valores YAML con «: » o que empiecen por un carácter especial van entre comillas.

Valida con: .venv/bin/python src/validar.py data/curado/kanji/lote-NN.yaml  — corrige hasta 0 errores; revisa TODOS los avisos (componentes no nombrados, mnemotecnia que no termina en el principal, demasiados ganchos, muletillas, pocos ejemplos) y corrígelos salvo que sean coincidencias inofensivas de respuestas compartidas.
No edites ningún otro archivo, no hagas commits. Otros agentes escriben otros lotes en paralelo.
Respuesta final (breve, máx. 15 líneas): nº de kanji, resultado del validador (errores/avisos), cuántos tienen mnemo_lectura y lectura2, y las decisiones dudosas (significados difíciles de distinguir, lecturas cambiadas respecto a la propuesta).
