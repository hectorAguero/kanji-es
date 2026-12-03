"""Paso 4: paquetes de datos para curar el mazo completo por lotes.

Genera, a partir de las fuentes abiertas ya extraídas (build/kanji_fuentes.json) y del borrador
automático (dist/base-completa-borrador.json):
  build/paquetes/componentes.json   componentes que no son kanji Jōyō (con kanji de ejemplo)
  build/paquetes/lote-NN.json       60 kanji por lote, en el orden de aprendizaje propuesto

Cada paquete contiene solo datos verificables (KANJIDIC2, KanjiVG, JMdict): lo que la persona o el
modelo que cura el lote debe escribir (significados en español, mnemotecnias, selección de ejemplos)
va después a data/curado/kanji/lote-NN.yaml y lo comprueba src/validar.py.
"""
from __future__ import annotations

import json
import sys
import tempfile
import unicodedata
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import BUILD, CURADO, DIST, component_svg, hira, pretty_kun  # noqa: E402

LOTE = 60


def main() -> None:
    src = json.loads((BUILD / "kanji_fuentes.json").read_text(encoding="utf-8"))["kanji"]
    draft = {r["Kanji"]: r for r in json.loads((DIST / "base-completa-borrador.json").read_text(encoding="utf-8"))["kanji"]}
    proto = yaml.safe_load((CURADO / "prototipo.yaml").read_text(encoding="utf-8"))
    curated = set(proto["kanji"])
    joyo = set(src)
    order = sorted(draft, key=lambda k: draft[k]["orden_propuesto"])
    pos = {k: i for i, k in enumerate(order)}

    # Componentes que no son kanji Jōyō
    users: dict[str, list[str]] = {}
    originals: dict[str, set[str]] = {}
    for k in order:
        for c in src[k]["componentes_kvg"]:
            if c["c"] != k and c["c"] not in joyo and len(c["c"]) == 1:  # CDP-xxxx: formas sin carácter Unicode
                users.setdefault(c["c"], []).append(k)
                if c.get("original"):
                    originals.setdefault(c["c"], set()).add(c["original"])
    defined = set(proto["componentes"])
    comps = []
    tmp = Path(tempfile.mkdtemp())
    for ch, us in sorted(users.items(), key=lambda x: (pos[x[1][0]], x[0])):
        svg_de = next((u for u in us if component_svg(ch, u, tmp / "x.svg")), None)
        comps.append({
            "c": ch, "unicode": f"U+{ord(ch):04X}", "nombre_unicode": unicodedata.name(ch, ""),
            "forma_original": sorted(originals.get(ch, [])), "usos": len(us),
            "ya_definido_en_prototipo": ch in defined,
            "svg_de": svg_de,
            "kanji_que_lo_usan": [{"k": u, "en": src[u]["en_kanjidic"][:3], "es": src[u]["es_kanjidic"][:2]} for u in us[:10]],
        })
    out = BUILD / "paquetes"
    out.mkdir(parents=True, exist_ok=True)
    (out / "componentes.json").write_text(json.dumps(comps, ensure_ascii=False, indent=1), encoding="utf-8")

    # Nombres ya fijados: componentes curados y significado principal de los kanji ya curados.
    # Se regeneran antes de cada tanda para que las mnemotecnias usen los nombres del mazo.
    tabla_path = CURADO / "significados.yaml"
    tabla = yaml.safe_load(tabla_path.read_text(encoding="utf-8")) if tabla_path.exists() else {}
    names = {ch: c["nombre"] for ch, c in proto["componentes"].items()}
    names.update(tabla)
    names.update({k: c["significado"] for k, c in proto["kanji"].items()})
    for f in sorted((CURADO / "componentes").glob("*.yaml")):
        names.update({ch: c["nombre"] for ch, c in (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).items()})
    used_primary = {}
    for f in sorted((CURADO / "kanji").glob("*.yaml")):
        for k, c in (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).items():
            names[k] = tabla.get(k) or c["significado"]  # la tabla global manda sobre los lotes
            used_primary[c["significado"]] = k
    used_primary.update({c["significado"]: k for k, c in proto["kanji"].items()})
    (out / "significados-usados.json").write_text(json.dumps(used_primary, ensure_ascii=False, indent=0), encoding="utf-8")

    # Significado principal fijado en la tabla global (src/significados.py) y series fonéticas:
    # kanji Jōyō con el mismo componente fonético según KanjiVG y sus on'yomi.
    series: dict[str, list[str]] = {}
    for k in order:
        if src[k]["fonetico_kvg"]:
            series.setdefault(src[k]["fonetico_kvg"], []).append(k)

    def serie(k: str) -> dict | None:
        f = src[k]["fonetico_kvg"]
        if not f:
            return None
        mine = {hira(x) for x in src[k]["on"]}
        otros = [{"k": o, "on": [hira(x) for x in src[o]["on"]][:3]} for o in series[f] if o != k]
        if f in joyo:
            otros.insert(0, {"k": f, "on": [hira(x) for x in src[f]["on"]][:3]})
        comparten = [o["k"] for o in otros if mine & set(o["on"])]
        return {"componente": f, "kanji_joyo": otros[:12], "comparten_on_con_este": comparten}

    # Lotes de kanji (sin los del prototipo, ya curados)
    todo = [k for k in order if k not in curated]
    n = 0
    for i in range(0, len(todo), LOTE):
        n += 1
        batch = []
        for k in todo[i:i + LOTE]:
            s, d = src[k], draft[k]
            usage = s["uso_lecturas"]
            top = list(usage)[:5]
            cands = {r: [{x: e[x] for x in ("palabra", "lectura", "en", "es", "puntos")} for e in s["ejemplos_por_lectura"].get(r, [])[:6]]
                     for r in top}
            batch.append({
                "kanji": k, "significado_fijado": tabla.get(k), "orden": pos[k] + 1, "grado": s["grado"], "trazos": s["trazos"],
                "jlpt": s["jlpt_waller"], "frecuencia_prensa": s["frecuencia_corpus"].get("news"),
                "on": s["on"], "kun": [pretty_kun(x) for x in s["kun"]],
                "significados_en": s["en_kanjidic"], "significados_es_kanjidic": s["es_kanjidic"],
                "uso_lecturas": dict(list(usage.items())[:8]),
                "lectura_propuesta": d["lectura_objetivo_propuesta"],
                "lectura2_propuesta": d["lectura_objetivo_2_propuesta"] or None,
                "componentes_kanjivg": [
                    {"c": c["c"], "tipo": "kanji" if c["c"] in joyo else "componente",
                     "forma_original": c.get("original"), "posicion": c.get("pos"),
                     "nombre_en_el_mazo": names.get(c["c"]),
                     "en": src[c["c"]]["en_kanjidic"][:2] if c["c"] in joyo else None}
                    for c in s["componentes_kvg"] if c["c"] != k and len(c["c"]) == 1],
                "fonetico_kanjivg": s["fonetico_kvg"],
                "serie_fonetica": serie(k),
                "ejemplos_candidatos": cands,
            })
        (out / f"lote-{n:02d}.json").write_text(json.dumps(batch, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"{len(comps)} componentes ({sum(1 for c in comps if not c['svg_de'])} sin SVG extraíble), "
          f"{len(todo)} kanji en {n} lotes de {LOTE}")


if __name__ == "__main__":
    main()
