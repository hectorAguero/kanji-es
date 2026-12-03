"""Tabla global de significados principales (data/curado/significados.yaml).

Se fija el significado principal de los 2.136 kanji antes de curar los lotes en paralelo, para que
ningún lote «reserve» palabras ni choque con otro. Los 30 del prototipo ya están fijados.

  python src/significados.py entrada    # build/paquetes/significados-entrada.tsv (datos para decidir)
  python src/significados.py comprobar  # valida la tabla: completa, sin repetidos, formato
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import BUILD, CURADO, DIST, fold  # noqa: E402
from validar import REGIONAL  # noqa: E402

TABLA = CURADO / "significados.yaml"


def entrada() -> None:
    src = json.loads((BUILD / "kanji_fuentes.json").read_text(encoding="utf-8"))["kanji"]
    draft = {r["Kanji"]: r for r in json.loads((DIST / "base-completa-borrador.json").read_text(encoding="utf-8"))["kanji"]}
    proto = yaml.safe_load((CURADO / "prototipo.yaml").read_text(encoding="utf-8"))["kanji"]
    lote01 = yaml.safe_load((CURADO / "kanji" / "lote-01.yaml").read_text(encoding="utf-8"))
    order = sorted(draft, key=lambda k: draft[k]["orden_propuesto"])
    rows = ["orden\tkanji\tfijado\tpiloto\tjlpt\tfrec_prensa\ten_kanjidic\tes_kanjidic\tpalabras_frecuentes"]
    for i, k in enumerate(order, 1):
        s = src[k]
        words = []
        for r, exs in s["ejemplos_por_lectura"].items():
            words += [(e.get("puntos", 0), f"{e['palabra']}({e['lectura']}): {'/'.join(e['en'][:2]) if isinstance(e['en'], list) else e['en']}") for e in exs[:3]]
        words = [w for _, w in sorted(words, key=lambda x: -x[0])[:4]]
        rows.append("\t".join(map(str, [
            i, k, proto[k]["significado"] if k in proto else "",
            lote01[k]["significado"] if k in lote01 else "",
            s["jlpt_waller"] or "", s["frecuencia_corpus"].get("news") or "",
            "; ".join(s["en_kanjidic"][:5]), "; ".join(s["es_kanjidic"][:4]), " | ".join(words)])))
    out = BUILD / "paquetes" / "significados-entrada.tsv"
    out.write_text("\n".join(rows) + "\n", encoding="utf-8")
    print(f"{out} ({len(order)} kanji)")


def comprobar() -> int:
    src = json.loads((BUILD / "kanji_fuentes.json").read_text(encoding="utf-8"))["kanji"]
    proto = yaml.safe_load((CURADO / "prototipo.yaml").read_text(encoding="utf-8"))["kanji"]
    tabla = yaml.safe_load(TABLA.read_text(encoding="utf-8")) or {}
    errs = []
    falta = [k for k in src if k not in tabla]
    if falta:
        errs.append(f"Faltan {len(falta)} kanji: {''.join(falta[:80])}{'…' if len(falta) > 80 else ''}")
    extra = [k for k in tabla if k not in src]
    if extra:
        errs.append(f"No son Jōyō: {''.join(extra)}")
    seen: dict[str, list[str]] = {}
    for k, v in tabla.items():
        if not isinstance(v, str) or not v.strip():
            errs.append(f"{k}: significado vacío o no es texto")
            continue
        if k in proto and v != proto[k]["significado"]:
            errs.append(f"{k}: el prototipo fija «{proto[k]['significado']}», no «{v}»")
        if v != v.lower() or len(v.split()) > 3 or len(v) > 30 or re.search(r"[;,/()]", v):
            errs.append(f"{k}: «{v}» debe ser 1–3 palabras en minúscula, sin signos")
        if REGIONAL.search(v):
            errs.append(f"{k}: «{v}» es regional")
        seen.setdefault(fold(v), []).append(k)
    for v, ks in seen.items():
        if len(ks) > 1:
            errs.append(f"Repetido «{v}»: {''.join(ks)}")
    for e in errs:
        print("ERROR", e)
    print(f"{len(tabla)} kanji, {len(errs)} errores")
    return 1 if errs else 0


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else ""
    if cmd == "entrada":
        entrada()
    elif cmd == "comprobar":
        sys.exit(comprobar())
    else:
        print(__doc__)
