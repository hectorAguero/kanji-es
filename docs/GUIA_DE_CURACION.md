# Guía de curación del mazo completo

Cómo se escribe el contenido de los 2.106 kanji que faltan (el prototipo ya cubre 30) y de los componentes que no son kanji Jōyō. Vale igual para una persona que para un modelo de IA. Todo lo que no es dato de una fuente abierta es contenido original de Kanji ES (CC BY-SA 4.0).

## Flujo

1. `python src/paquetes.py` genera `build/paquetes/lote-NN.json` (60 kanji cada uno, en orden de aprendizaje) y `build/paquetes/componentes.json`. Cada paquete solo trae datos verificables: lecturas de KANJIDIC2, significados en inglés y español de KANJIDIC2, uso de cada lectura en palabras frecuentes de JMdict, componentes de KanjiVG y palabras candidatas de JMdict para cada lectura.
2. Se escribe `data/curado/kanji/lote-NN.yaml` (o `data/curado/componentes/parte-N.yaml`).
3. `python src/validar.py <archivo>` hasta **0 errores**. Los avisos se revisan, pero no bloquean.
4. `python src/build.py` construye el mazo con todo lo curado.

## Público y tono

- Hispanohablante principiante, de España o de América. Español neutro: sin «vosotros», sin regionalismos, vocabulario común a ambos lados.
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
  mnemo_lectura: Me tumbo a descansar y digo «¡ya está, ya es mucho!» → やすむ.
  ejemplos: [[休む, やすむ, descansar], [休み, やすみ, vacaciones; descanso]]
  ejemplos2: [[休日, きゅうじつ, día festivo], [休憩, きゅうけい, pausa]]
  notas: En compuestos se lee きゅう.
  similares: [体]
```

Claves permitidas: `significado, secundarios, aceptadas_extra, lectura, lectura2, motivo_lectura, componentes, componentes_nombres, fonetico, semantico, origen, mnemo_significado, mnemo_lectura, mnemo_lectura2, ejemplos, ejemplos2, notas, similares, variantes_extra`.

### Significado

- **`significado`**: 1 a 3 palabras, en minúscula. Es la respuesta principal y se muestra en grande. Elige el sentido más útil para aprender el kanji, partiendo de los significados de KANJIDIC2 y de las palabras de ejemplo, no de una traducción literal del inglés. Verbos en infinitivo; adjetivos en masculino singular; sustantivos sin artículo.
- **Debe ser único en todo el mazo.** Si dos kanji significan casi lo mismo (思 pensar, 考 considerar), busca el matiz que los distingue. El validador falla si el principal coincide con el de otro kanji, o si una respuesta aceptada es el principal de otro kanji.
- **`secundarios`** (0–3): otros sentidos habituales. **`aceptadas_extra`**: sinónimos o formas que también deben valer (femenino, plural, un número «3»). No pongas significados demasiado genéricos.

### Lecturas

- **`lectura`**: por defecto, `lectura_propuesta` del paquete. Puedes cambiarla si otra es claramente más útil, explicándolo en `motivo_lectura`. Debe figurar en KANJIDIC2 (`on`/`kun` del paquete). On'yomi en hiragana; kun'yomi con punto antes del okurigana (`あか.るい`).
- **`lectura2`**: solo si el paquete la propone o si de verdad hay dos lecturas imprescindibles. Debe ser **de la otra familia** (on frente a kun): con dos lecturas de la misma familia, las dos tarjetas serían iguales. La otra lectura frecuente de la misma familia va a `notas`.
- **`motivo_lectura`**: una o dos frases. Obligatorio si cambias la propuesta o si hay `lectura2`.

### Componentes

- **`componentes`**: por defecto, los de `componentes_kanjivg` del paquete y en ese orden (campo `c`). Cada uno debe ser un kanji Jōyō o un componente definido en `data/curado/componentes/`. Lista vacía si el kanji no se descompone.
- **`componentes_nombres`**: cuando un componente significa otra cosa en este kanji (月 como «carne» en 胸, 王 como «joya» en 理). Ejemplo: `{月: carne}`.
- **`fonetico`**: solo si `fonetico_kanjivg` lo indica y ayuda (el componente aporta la lectura on).

### Mnemotecnias

- **`mnemo_significado`** (obligatoria, ≤ 200 caracteres recomendados): una imagen o mini historia original que **une los componentes, con sus nombres, y termina en el significado**. Ejemplo: «Una persona (亻) apoyada en un árbol (木) se para a descansar». Sin componentes: describe la forma.
- **`mnemo_lectura`** (opcional, ≤ 200): solo si hay un gancho natural en español (palabra o expresión que suene parecida) que conecte con el significado. Formato: historia breve que acaba en `→ かな`. No la fuerces: mejor ninguna que una rebuscada.
- Concretas y visuales. Nada violento, sexual, ofensivo ni basado en estereotipos.
- **No son etimología.** Nunca escribas «originalmente significaba», «en chino antiguo», etc. en una mnemotecnia. Lo histórico va en `origen`, y solo si es una explicación aceptada (pictogramas evidentes: 山, 木). Si dudas, omite `origen`.

### Ejemplos

- **`ejemplos`**: 2 o 3 palabras de `ejemplos_candidatos` **bajo la clave de la lectura objetivo** (o una variante con cambio de sonido de ella). Copia `palabra` y `lectura` exactamente; el validador comprueba en JMdict que la palabra existe y usa esa lectura.
- El significado en español: breve (≤ 40 caracteres), natural y fiel a las glosas `en`/`es`. Varios sentidos se separan con «;».
- Prefiere palabras frecuentes y útiles para un principiante. **`ejemplos2`**: lo mismo para `lectura2`.

### Otros campos

- **`notas`** (≤ 400): otras lecturas importantes con una palabra de ejemplo, usos frecuentes o la diferencia con un kanji parecido. Opcional.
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
