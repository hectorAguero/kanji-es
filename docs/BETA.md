# Comparar Kanji ES 1.2.1 y la beta visual 1.3.0-beta.2

Descarga [la estable](https://github.com/hectorAguero/kanji-es/releases/download/v1.2.1/kanji-es.apkg) o [la beta](https://github.com/hectorAguero/kanji-es/releases/download/v1.3.0-beta.2/kanji-es-beta.apkg). Si ya tienes la estable, basta con importar la beta. Aparecerá como **Kanji ES Beta**. Puedes tener ambas en el mismo perfil.

**Si tienes la beta 1**, importa la beta 2 sin borrar la anterior. Actualiza el mismo mazo y conserva los repasos. Si personalizaste las tarjetas, haz una copia de seguridad antes de actualizar. [Ver las capturas de la beta 1](https://github.com/hectorAguero/kanji-es/blob/v1.3.0-beta.1/docs/BETA.md).

**Si vienes de la estable**, la beta empieza de cero. Las notas personales, los sinónimos añadidos y los repasos de cada mazo son independientes. Para comparar sin programar repasos duplicados, busca 語 en el explorador de Anki y usa la vista previa de cada mazo. Para probar la corrección escrita, estudia una tarjeta en cada uno. No hace falta repasar ambos a diario.

| 1.2.1 | Beta 2 |
| --- | --- |
| ![Significado de 語 en la estable](capturas/2-reverso-significado.png) | ![Significado de 語 en la beta](capturas/beta/2-reverso-significado.png) |
| ![Lectura en la estable](capturas/4-reverso-lectura.png) | ![Lectura en la beta](capturas/beta/4-reverso-lectura.png) |

En pantallas anchas el resultado aparece junto al carácter.

![Reverso de 語 en escritorio](capturas/beta/escritorio.png)

- Las dos caras usan el mismo dibujo. El anverso oculta los colores. Al responder, 1.849 kanji muestran la relación entre trazos y componentes. Los otros 287 mantienen un solo color porque son básicos o la descomposición no coincide por completo con los grupos del dibujo.
- En el reverso de significado, 553 kanji muestran la pista fonética junto a los componentes (por ejemplo, 吾 → ゴ en 語). Abre **Más → Radical y función** para consultar el radical y el componente semántico. En el de lectura están en **Más → Componentes**.
- Pulsa el botón de trazos para ver aparecer los trazos en orden. Otra pulsación detiene la reproducción. Si tienes activada la reducción de movimiento, cada pulsación muestra un trazo. En nueve caracteres el dibujo de KanjiVG y el recuento del diccionario difieren. El botón indica «Ver trazos» en esos casos. El diagrama estático sigue en «Más».
- El contenido, la evaluación, los audios y el orden inicial son los mismos. El color y la secuencia adaptan los trazos de [KanjiVG](https://kanjivg.tagaini.net/), de Ulrich Apel y colaboradores, bajo [CC BY-SA 3.0](https://creativecommons.org/licenses/by-sa/3.0/). Consulta las [fuentes y licencias](FUENTES_Y_LICENCIAS.md).
- Capturas del simulador en Chrome. La beta se probó con la biblioteca de Anki y en el simulador, sin verificación en dispositivos móviles físicos.

## Regeneración para desarrollo

Tras preparar las fuentes como indica el README, ejecuta desde la raíz del proyecto con el entorno de Python activo.

```sh
python src/build.py --beta
python tests/test_beta.py  # opcionalmente, añade la ruta del .apkg de la beta 1 para probar la actualización
python tests/test_mazo.py ../build/kanji-es-beta.apkg
node tests/capturas.mjs --beta
python src/build.py --beta --prototipo
python tests/test_mazo.py ../build/kanji-es-prototipo-beta.apkg
node tests/e2e.mjs --beta
```

El paquete completo queda en `build/kanji-es-beta.apkg`. Los archivos de distribución estable en `dist/` permanecen intactos.
