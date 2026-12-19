# Guía de curación del mazo completo

Cómo se escribe el contenido de los 2.106 kanji que faltan (el prototipo ya cubre 30) y de los componentes que no son kanji Jōyō. Vale igual para una persona que para un modelo de IA. Todo lo que no es dato de una fuente abierta es contenido original de Kanji ES (CC BY-SA 4.0).

## Respuestas breves

Prefiere una palabra cotidiana o dos si ayudan a distinguir el kanji. Reserva las frases más largas para conceptos que pierdan precisión al abreviarse, como «gusano de seda». Al cambiar la respuesta principal, conserva las variantes válidas anteriores y revisa la mnemotecnia. Añade verbos y sustantivos equivalentes caso por caso.

## Flujo

1. `python src/paquetes.py` genera `build/paquetes/lote-NN.json` (60 kanji cada uno, en orden de aprendizaje) y `build/paquetes/componentes.json`. Cada paquete solo trae datos verificables: lecturas de KANJIDIC2, significados en inglés y español de KANJIDIC2, uso de cada lectura en palabras frecuentes de JMdict, componentes de KanjiVG y palabras candidatas de JMdict para cada lectura.
2. Se escribe `data/curado/kanji/lote-NN.yaml` (o `data/curado/componentes/parte-N.yaml`).
3. `python src/validar.py <archivo>` hasta **0 errores**. Los avisos se revisan, pero no bloquean.
4. `python src/build.py` construye el mazo con todo lo curado.

## Público y tono

- Hispanohablante principiante, de España o de América. Español neutro: sin «vosotros», sin regionalismos, vocabulario común a ambos lados.
- **Prohibido en texto visible** (mnemotecnias, notas, glosas, secundarios): *coger* (usa *tomar, agarrar*), *coche* (*auto, vehículo*), *tarta* (*pastel*), *tumbarse* (*acostarse*), *ordenador* (*computadora*), *móvil* (*teléfono*), *chile*, *zumo* (*jugo*), *patata* (*papa*), *gafas* (*lentes*), *aparcar* (*estacionar*), *ictus* (*derrame cerebral*), *braza* (*estilo pecho*), *suspender un examen* (*reprobar*, *no aprobar*). Las variantes regionales sí van en `aceptadas_extra` para que valgan al escribir (車: auto, coche, carro). El validador lo comprueba.
- La tarjeta ignora tildes y ñ al comparar, pero el contenido se escribe con ortografía correcta.

## Formato de un kanji

```yaml
休:
  significado: descansar
  secundarios: [descanso]           # se muestran como «También: …» y se aceptan
  aceptadas_extra: [reposar]        # se aceptan sin mostrarse (opcional)
  lectura: やす.む                   # lectura objetivo; punto antes del okurigana
  lectura2: きゅう                   # solo si hace falta una segunda tarjeta (otra familia)
  motivo_lectura: やす(む) es la palabra básica; きゅう es la más productiva en compuestos (休日).
  componentes: [亻, 木]
  mnemo_significado: Una persona (亻) apoyada en un árbol (木) se para a descansar.
  mnemo_lectura: Después de tanto trabajo, ¡ya se sube a la cama a descansar! → やすむ.
  ejemplos: [[休む, やすむ, descansar], [休み, やすみ, vacaciones; descanso]]
  ejemplos2: [[休日, きゅうじつ, día festivo], [休憩, きゅうけい, pausa]]
  notas: En compuestos se lee きゅう.
  similares: [体]
```

Claves permitidas: `significado, secundarios, aceptadas_extra, lectura, lectura2, motivo_lectura, componentes, componentes_nombres, fonetico, semantico, origen, mnemo_significado, mnemo_lectura, mnemo_lectura2, ejemplos, ejemplos2, notas, similares, variantes_extra`.

### Significado

- **`significado`**: 1 a 3 palabras, en minúscula. Es la respuesta principal y se muestra en grande. Elige el sentido más útil para aprender el kanji, partiendo de los significados de KANJIDIC2 y de las palabras de ejemplo, no de una traducción literal del inglés. Verbos en infinitivo; adjetivos en masculino singular; sustantivos sin artículo.
- **Ya está fijado** en `data/curado/significados.yaml` (tabla global de los 2.136 kanji, campo `significado_fijado` del paquete): cópialo exacto; el validador lo exige. Si crees que está mal, dilo en tu respuesta en vez de cambiarlo. Criterios con los que se fijó:
- **El más útil para un principiante, sin «reservar» palabras para kanji futuros.** 天 es «cielo», no «firmamento»; 中 es «dentro» o «centro», no un término raro. El principal debe ser único en todo el mazo: si al validar choca con otro kanji ya curado, busca el matiz (思 pensar, 考 considerar). Las respuestas **aceptadas sí pueden coincidir** con el principal de otro kanji (no hay tarjetas inversas): 天 acepta «cielo» aunque otro kanji lo use; solo da un aviso.
- El sentido que enseñan las palabras básicas manda: 者 «persona (que…)» por 医者, 記者; 太 «grueso» (太い), no «gordo».
- **`secundarios`** (0–3): otros sentidos habituales. Respeta la transitividad: «hundirse» no acepta «hundir». No añadas variantes que solo cambian tildes (la tarjeta ya las ignora). **`aceptadas_extra`**: también se admiten pares de verbo y sustantivo que expresan el mismo concepto (用 y 使 admiten «usar» y «uso»). Revísalos uno por uno. No deduzcas respuestas quitando terminaciones. Se admiten flexiones, sinónimos estrictos del principal y variantes regionales (femenino, plural, un número «3»; 車: auto, coche, carro; 立: pararse, levantarse). Un sentido distinto va en `secundarios`, no aquí. No pongas significados demasiado genéricos.

### Lecturas

Excepción para 方. La segunda tarjeta enseña la terminación productiva 〜方 (かた), correspondiente al significado secundario «manera». Los ejemplos 読み方, 使い方 y 書き方 permiten reconocer el mismo patrón en distintos verbos.

- **`lectura`**: por defecto, `lectura_propuesta` del paquete. Puedes cambiarla si otra es claramente más útil, explicándolo en `motivo_lectura`. Debe figurar en KANJIDIC2 (`on`/`kun` del paquete). On'yomi en hiragana; kun'yomi con punto antes del okurigana (`あか.るい`).
- **`lectura2`**: solo si el paquete la propone **o** si la palabra suelta es vocabulario básico (nivel N5–N4) que da sentido al kanji. Debe ser **de la otra familia** (on frente a kun): con dos lecturas de la misma familia, las dos tarjetas serían iguales. La otra lectura frecuente de la misma familia va a `notas`. Un tercio del lote (la mitad en los lotes 01–08, los kanji más frecuentes) es el **techo, no una cuota**: si solo 8 kanji lo merecen, pon 8. Aunque el paquete la proponga, una `lectura2` kun debe ser una palabra básica cuyo sentido coincide con el significado principal (直 «directo» no lleva なお.す «arreglar»; 冷 «frío» lleva つめ.たい, no ひ.える). Necesita al menos 2 `ejemplos2`; si no los hay, va a `notas`, salvo que la palabra suelta sea vocabulario N5 imprescindible (姉 あね, 弟 おとうと): entonces basta ese ejemplo.
- **Nunca** el contador 〜つ como tarjeta (八つ, 九つ): va en `notas`. Los numerales no llevan tarjeta kun. Si hay `lectura2` kun, debe ser la palabra que expresa el significado principal (出 «salir» → で.る, no だ.す). Cuando el recuento del paquete prefiera una forma derivada, elige la palabra nuclear que coincide con el significado: 上 うえ, 入 はい.る, 出 で.る (no あげる, いれる, だす).
- **`motivo_lectura`**: una o dos frases. Obligatorio si cambias la propuesta o si hay `lectura2`.

### Componentes

- **`componentes`**: por defecto, los de `componentes_kanjivg` del paquete y en ese orden (campo `c`). Cada uno debe ser un kanji Jōyō o un componente definido en `data/curado/componentes/`. Lista vacía si el kanji no se descompone.
- **`componentes_nombres`**: cuando un componente significa otra cosa en este kanji (月 como «carne» en 胸, 王 como «joya» en 理). Ejemplo: `{月: carne}`.
- **`fonetico`**: solo si el componente aporta la misma on'yomi en al menos dos kanji Jōyō (青→清・晴・精). Mira `serie_fonetica` en el paquete: si `comparten_on_con_este` está vacío, no lo pongas. Y solo si alguna tarjeta enseña esa on'yomi (`lectura` o `lectura2`): si el kanji solo se estudia por su kun (沼 ぬま, 渡 わた.る), la pista despista. El validador rechaza ambos casos. La etiqueta de KanjiVG sola no basta (癶 no predice はつ en 発). La tarjeta lo muestra como familia (`主 → チュウ (familia: 柱、駐)`), así que vale aunque el componente por sí solo se lea distinto, siempre que la familia sea real; el validador rechaza la pista cuando el componente nunca se lee así (ni con o sin sonorización) y ningún kanji Jōyō de su serie la usa de verdad (逃 con 兆 トウ). Si KanjiVG descompone mal el kanji (練 como 糸 + 東), no pongas `fonetico`.

### Mnemotecnias

- **`mnemo_significado`** (obligatoria, ≤ 200 caracteres recomendados): una imagen o mini historia original que **une los componentes, con su nombre exacto en el mazo, y termina en el significado principal** (no en un secundario). Ejemplo: «Una persona (亻) apoyada en un árbol (木) se para a descansar». Debe coincidir con el dibujo: no inventes trazos ni componentes que no están (行 no tiene dos 彳). Sin componentes: describe la forma.
- **`mnemo_lectura`** (opcional, ≤ 200; **omitirla es lo normal**, como mucho 1 de cada 6 kanji): solo si una palabra española común contiene exactamente esos sonidos, con las mismas vocales y la misma longitud (て en «te tiendo la mano», なみ en «tsunami», さん en «sandía» sí; «foto» por ふと, «toro» por とお, «gol» por ごう, «quince» por き, «cuatro» por く, «isla» por い, no). Nada que dependa de la pronunciación regional («yo» por よ) ni ganchos de una sola vocal. Sin nombres propios ni palabras que el alumno pueda no conocer («sha»). La palabra española debe contener **todo** el kana tras la flecha, dentro de una sola palabra («todo» no da とどける; «su nariz» reparte すな entre dos; «tonelada» empieza por to-ne, no とん). La h española es muda: «hamaca» suena *amaca*, no はま. La pista del componente fonético **no** va aquí: la tarjeta ya la muestra con `fonetico`; si el kanji tiene `fonetico`, normalmente sobra el gancho. Formato fijo, sin comillas envolventes: historia breve que acaba en `→ かな.`
- Concretas y visuales. Nada violento (tampoco ejecuciones ni castigos), sexual, ofensivo ni basado en estereotipos.
- Varía las imágenes: evita la muletilla «un cartel/letrero/etiqueta que dice…».
- Si usas `componentes_nombres` (王 como «joya» en 理), la mnemotecnia usa ese nombre, no el general.
- **No son etimología.** Nunca escribas «originalmente significaba», «en chino antiguo», etc. en una mnemotecnia. Lo histórico va en `origen`, y solo si es una explicación aceptada (pictogramas evidentes: 山, 木). Si dudas, omite `origen`.

### Ejemplos

- **Lectura estándar**: la palabra se escribe con la lectura moderna habitual (前半 ぜんはん, 各国 かっこく, 小雨 こさめ, 南西 なんせい). El validador rechaza las lecturas minoritarias de JMdict. Y el ejemplo debe contener la lectura objetivo de verdad (素直 tiene なお, no なお.す; en 乞食 el こ es on).
- **Misma palabra**: con una lectura kun con okurigana, los ejemplos usan esa palabra (o su sustantivo: 扱う → 扱い), no su pareja transitiva o intransitiva (渡る ≠ 渡す, 落ちる ≠ 落とす, 伸びる ≠ 伸ばす). La pareja va en `notas`. El validador lo comprueba. Elige además la forma que coincide con el significado principal («alinear» es なら.べる, no なら.ぶ; «prolongar» es の.ばす).
- **`ejemplos`**: 2 o 3 palabras, preferentemente de `ejemplos_candidatos` **bajo la clave de la lectura objetivo** (o una variante con cambio de sonido de ella). Puedes usar otra palabra frecuente si la conoces bien: el validador comprueba en JMdict que existe, que es de uso frecuente y que usa esa lectura. Copia `palabra` y `lectura` exactamente.
- El significado en español: breve (≤ 40 caracteres), natural y **preciso en la acepción**: 以上 «… o más; como mínimo» (incluye el límite), 実際 «realidad; práctica» (sustantivo), 前回 «la vez anterior». Varios sentidos se separan con «;».
- Prefiere palabras frecuentes y útiles para un principiante. **`ejemplos2`**: lo mismo para `lectura2`.

### Otros campos

- **`notas`** (≤ 400): otras lecturas importantes con una palabra de ejemplo, usos frecuentes o la diferencia con un kanji parecido. Opcional. Solo hechos que puedas comprobar. Una regla de sonorización o geminación necesita ejemplos verificados y no puede tener contraejemplos comunes (特殊 es とくしゅ, así que no digas que 特 siempre se vuelve とっ); no inventes reglas (是非 es ぜひ, sin cambio) ni lecturas (馬車 es ばしゃ). Las lecturas de palabras enteras se presentan como tales (故郷 ふるさと, 仮名 かな).
- **`similares`** (0–3): kanji Jōyō que se confunden a la vista (no por significado). Opcional.

## Formato de un componente

```yaml
扌:
  nombre: mano
  aceptadas: [mano]
  descripcion: Forma lateral de 手 (mano), a la izquierda del kanji. Aparece en muchos verbos de acción.
  mnemotecnia: Una mano con los dedos extendidos que agarra lo que tiene a la derecha.
  svg_de: 打
```

- **`nombre`**: 1 o 2 palabras, en minúscula, fácil de recordar. Si es la forma de un kanji (扌 de 手, 氵 de 水), usa su significado. Si es una forma sin significado propio (𠂉, ⺍), inventa un nombre descriptivo de su forma («sombrerito», «tres chispas»). Evita repetir el nombre de otro componente.
- **`aceptadas`**: lista que incluye el `nombre` y 0–3 alternativas.
- **`descripcion`** (≤ 220): qué es, con hechos comprobables (forma de qué kanji, posición habitual).
- **`mnemotecnia`** (≤ 200): imagen visual de la forma.
- **`svg_de`**: copia el del paquete (el kanji de cuyo trazado se extrae la imagen).

## Control de calidad

- `validar.py` en cada archivo y `build.py` al final (choques de significados entre lotes, orden de dependencias).
- Revisión del council por muestreo de cada tanda de lotes; los fallos sistemáticos se corrigen en todos los lotes.
- Estado de revisión que ve el usuario en cada tarjeta: «Generado con IA a partir de fuentes abiertas y validado automáticamente; revisión humana por muestreo». El prototipo conserva «Revisado (prototipo)».
