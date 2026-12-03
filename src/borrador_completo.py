"""Paso 3 (fase siguiente): borrador automático de la base completa de los 2.136 kanji Jōyō.

No es contenido revisado. Sirve para comprobar la cobertura, aplicar a todo el Jōyō los mismos
algoritmos que el prototipo (lecturas objetivo y orden) y preparar la curación por lotes.
Salida: dist/base-completa-borrador.json y .csv
"""
from __future__ import annotations

import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import BUILD, DIST, forms, hira, pretty_kun, variants_of  # noqa: E402


def choose_readings(s: dict) -> tuple[str, str | None, dict]:
    """Lectura objetivo propuesta según el uso en palabras frecuentes de JMdict."""
    on = [hira(r) for r in s["on"]]
    kun = [r for r in s["kun"] if not r.startswith("-")] or s["kun"]
    bases = {r: "on" for r in on}
    for r in kun:
        stem = hira(r).replace("-", "").split(".")[0]
        bases.setdefault(stem, "kun")
    score: Counter = Counter()
    for r, n in s["uso_lecturas"].items():
        for b in bases:
            if r == b or r in variants_of({b}):
                score[b] += n
                break
    full: dict[str, str] = {}
    for r in kun:  # primera forma de cada raíz (KANJIDIC2 lista primero la principal)
        full.setdefault(hira(r).replace("-", "").split(".")[0], r.replace("-", ""))
    if not score:
        first = on[0] if on else hira(kun[0]).replace("-", "") if kun else ""
        return first, None, {}
    ranked = score.most_common()
    best, nb = ranked[0]
    second = None
    # La segunda lectura debe ser de la otra familia (on/kun): dos lecturas de la misma familia
    # darían dos anversos idénticos («¿on'yomi?») con respuestas distintas. Una lectura frecuente
    # de la misma familia (人: にん) va a las notas durante la curación.
    cands = [(r, n) for r, n in ranked[1:] if n >= 0.30 * nb and bases[r] != bases[best]]
    if cands:
        second = cands[0][0]

    def fmt(r):
        return pretty_kun(full[r]) if bases[r] == "kun" and r in full else r

    return fmt(best), (fmt(second) if second else None), dict(ranked)


def main() -> None:
    src = json.loads((BUILD / "kanji_fuentes.json").read_text(encoding="utf-8"))["kanji"]
    joyo = set(src)
    rows = []
    comp_needed: Counter = Counter()
    deps = {}
    for k, s in src.items():
        comps = [c["c"] for c in s["componentes_kvg"] if c["c"] != k]
        deps[k] = [c for c in comps if c in joyo]
        for c in comps:
            if c not in joyo:
                comp_needed[c] += 1
        r1, r2, usage = choose_readings(s)
        rows.append({
            "Kanji": k, "ID": f"K-{ord(k):05x}", "grado": s["grado"], "trazos": s["trazos"],
            "on": "、".join(s["on"]), "kun": "、".join(pretty_kun(x) for x in s["kun"]),
            "significado_propuesto": (s["es_kanjidic"] or [""])[0],
            "significados_kanjidic_es": "; ".join(s["es_kanjidic"]),
            "lectura_objetivo_propuesta": r1, "lectura_objetivo_2_propuesta": r2 or "",
            "uso_lecturas": json.dumps(usage, ensure_ascii=False),
            "componentes_kanjivg": " ".join(comps), "fonetico_kanjivg": s["fonetico_kvg"] or "",
            "jlpt_waller": s["jlpt_waller"] or "", "freq_prensa": s["frecuencia_corpus"].get("news", ""),
            "estado": "borrador automático (sin revisar)",
        })

    # Orden híbrido (mismo criterio que el prototipo): dependencias primero, luego frecuencia y sencillez.
    def cost(k):
        f = src[k]["frecuencia_corpus"]
        rk = [f[x] for x in ("news", "wikipedia", "aozora") if x in f]
        fr = sum(rk) / len(rk) if rk else 3000
        return 0.65 * math.log(fr + 1) / math.log(3000) + 0.35 * src[k]["trazos"] / 20

    placed, done = [], set()
    remaining = set(src)
    by_cost = sorted(remaining, key=cost)
    while remaining:
        nxt = next((k for k in by_cost if k in remaining and all(d in done for d in deps[k])), None)
        if nxt is None:  # ciclo en la descomposición: se rompe por el de menor coste
            nxt = next(k for k in by_cost if k in remaining)
        placed.append(nxt)
        done.add(nxt)
        remaining.remove(nxt)
    pos = {k: i + 1 for i, k in enumerate(placed)}
    for r in rows:
        r["orden_propuesto"] = pos[r["Kanji"]]
        r["nivel_propuesto"] = (pos[r["Kanji"]] - 1) // 36 + 1
    rows.sort(key=lambda r: r["orden_propuesto"])

    sin_es = [r["Kanji"] for r in rows if not r["significado_propuesto"]]
    report = {
        "total": len(rows), "unicos": len({r["Kanji"] for r in rows}),
        "sin_significado_es_en_kanjidic": len(sin_es), "lista_sin_es": "".join(sin_es),
        "con_segunda_lectura_propuesta": sum(1 for r in rows if r["lectura_objetivo_2_propuesta"]),
        "componentes_no_joyo_necesarios": len(comp_needed),
        "componentes_mas_usados": "".join(c for c, _ in comp_needed.most_common(40)),
        "niveles": max(r["nivel_propuesto"] for r in rows),
        "primeros_60": "".join(r["Kanji"] for r in rows[:60]),
    }
    assert report["total"] == 2136 and report["unicos"] == 2136
    DIST.mkdir(exist_ok=True)
    (DIST / "base-completa-borrador.json").write_text(
        json.dumps({"aviso": "Borrador automático sin revisar. No usar como contenido verificado.",
                    "resumen": report, "kanji": rows}, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(DIST / "base-completa-borrador.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    (BUILD / "qa_completo.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
