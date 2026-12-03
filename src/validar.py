"""Valida un archivo curado del mazo completo antes de construir el mazo.

Uso:
  python src/validar.py data/curado/kanji/lote-07.yaml       # un lote de kanji
  python src/validar.py data/curado/componentes/parte-1.yaml # componentes
  python src/validar.py data/curado/radicales.yaml           # los 214 radicales

Aplica las mismas comprobaciones que src/build.py (lecturas en KANJIDIC2, ejemplos en JMdict con la
lectura correcta, componentes definidos, choques de significados) más reglas de contenido de
docs/GUIA_DE_CURACION.md. Sale con código 1 si hay errores; los avisos no bloquean.
"""
from __future__ import annotations

import json
import re
import unicodedata
import sys
import tempfile
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402

KANJI_KEYS = {"significado", "secundarios", "aceptadas_extra", "lectura", "lectura2", "motivo_lectura",
              "componentes", "componentes_nombres", "fonetico", "semantico", "origen",
              "mnemo_significado", "mnemo_lectura", "mnemo_lectura2", "ejemplos", "ejemplos2",
              "notas", "similares", "variantes_extra"}
COMP_KEYS = {"nombre", "aceptadas", "descripcion", "mnemotecnia", "svg_de"}
ETYMO = re.compile(r"etimol|originalmente (significaba|era)|en (el )?chino antiguo|antiguamente significaba|procede del dibujo", re.I)
# Palabras de uso regional o con otro sentido en parte del mundo hispano: no en texto visible.
REGIONAL = re.compile(r"\b(coger|coge|cogí|coges|cogido|coche|coches|tarta|tartas|tumbarse|tumbado|me tumbo|ordenador|móvil|"
                      r"chile|chiles|guay|zumo|patata|patatas|gafas|aparcar|pluma estilográfica|ictus|braza|cubo de basura|tiesto|tiestos|guindilla|guindillas|prismáticos|jaleo)\b", re.I)
KANA = re.compile(r"^[ぁ-ゟ゠-ヿ・ー]+$")
HOOK_END = re.compile(r"→\s*[ぁ-ゟ゠-ヿー]+\.?$")
CLICHE = re.compile(r"\b(cartel|letrero|etiqueta|rótulo|botón)\b[^.]{0,40}\b(dice|pone)\b", re.I)


def text_problems(where: str, field: str, v, errs: list, maxlen: int) -> None:
    if v is None:
        return
    if not isinstance(v, str):
        errs.append(f"{where}: «{field}» debe ser texto")
        return
    if "{{" in v or "}}" in v or "<" in v:
        errs.append(f"{where}: «{field}» contiene llaves dobles o HTML")
    if len(v) > maxlen:
        errs.append(f"{where}: «{field}» es demasiado largo ({len(v)} > {maxlen} caracteres)")


FUENTES = json.loads((build.BUILD / "kanji_fuentes.json").read_text(encoding="utf-8"))["kanji"]


def check_kanji_file(path: Path) -> tuple[list, list]:
    errs, warns = [], []
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    pkt_path = build.BUILD / "paquetes" / f"{path.stem}.json"
    pkt = {x["kanji"]: x for x in json.loads(pkt_path.read_text(encoding="utf-8"))} if pkt_path.exists() else {}
    if pkt:
        missing = [k for k in pkt if k not in data]
        extra = [k for k in data if k not in pkt]
        if missing:
            errs.append(f"Faltan {len(missing)} kanji del paquete: {''.join(missing)}")
        if extra:
            errs.append(f"Kanji que no son de este lote: {''.join(extra)}")
    tabla_path = build.CURADO / "significados.yaml"
    tabla = yaml.safe_load(tabla_path.read_text(encoding="utf-8")) if tabla_path.exists() else {}
    for k, c in data.items():
        if not isinstance(c, dict):
            errs.append(f"{k}: la entrada no es un diccionario")
            continue
        if tabla.get(k) and c.get("significado") != tabla[k]:
            errs.append(f"{k}: el significado principal fijado en data/curado/significados.yaml es «{tabla[k]}», no «{c.get('significado')}»")
        if c.get("fonetico") and pkt.get(k):
            sf = pkt[k].get("serie_fonetica") or {}
            if len(sf.get("comparten_on_con_este") or []) < 1:
                errs.append(f"{k}: «fonetico» {c['fonetico']} no comparte on'yomi con ningún otro kanji Jōyō de su serie; quítalo")
        unknown = set(c) - KANJI_KEYS
        if unknown:
            errs.append(f"{k}: claves desconocidas {sorted(unknown)}")
        for f in ("significado", "lectura", "mnemo_significado"):
            if not c.get(f):
                errs.append(f"{k}: falta «{f}»")
        if not isinstance(c.get("componentes"), list):
            errs.append(f"{k}: «componentes» debe ser una lista (vacía si no se descompone)")
        text_problems(k, "significado", c.get("significado"), errs, 40)
        for f, n in (("mnemo_significado", 260), ("mnemo_lectura", 220), ("mnemo_lectura2", 220),
                     ("motivo_lectura", 300), ("notas", 400), ("origen", 160)):
            text_problems(k, f, c.get(f), errs, n)
        visible = [c.get(f) or "" for f in ("mnemo_significado", "mnemo_lectura", "mnemo_lectura2", "notas", "significado")]
        visible += [e[2] for f in ("ejemplos", "ejemplos2") for e in (c.get(f) or []) if isinstance(e, list) and len(e) == 3]
        visible += list(c.get("secundarios") or [])
        reg = sorted({m.group(0).lower() for t in visible if isinstance(t, str) for m in REGIONAL.finditer(t)})
        if reg:
            errs.append(f"{k}: palabras regionales en texto visible {reg}; usa español neutro (pueden ir en aceptadas_extra)")
        if c.get("lectura2") and k in "一二三四五六七八九十幾" and str(c["lectura2"]).endswith("つ"):
            errs.append(f"{k}: «lectura2» es el contador 〜つ; va en notas, no como tarjeta")
        if c.get("fonetico") and not c.get("motivo_lectura"):
            warns.append(f"{k}: «fonetico» sin justificar; inclúyelo solo si el componente da la misma on en ≥ 2 kanji Jōyō")
        for f in ("mnemo_significado", "mnemo_lectura", "mnemo_lectura2"):
            if c.get(f) and ETYMO.search(c[f]):
                errs.append(f"{k}: «{f}» presenta la mnemotecnia como etimología; lo histórico va en «origen»")
        for f in ("secundarios", "aceptadas_extra", "similares"):
            if c.get(f) is not None and not isinstance(c[f], list):
                errs.append(f"{k}: «{f}» debe ser una lista")
        for f in ("lectura", "lectura2"):
            v = c.get(f)
            if v and not KANA.match(str(v).replace(".", "")):
                errs.append(f"{k}: «{f}» debe ir en kana (con punto antes del okurigana): {v}")
        for f in ("mnemo_lectura", "mnemo_lectura2"):
            v = c.get(f)
            if isinstance(v, str) and v:
                if not HOOK_END.search(v.strip()):
                    errs.append(f"{k}: «{f}» debe terminar en «→ かな.»")
                if re.search(r"componente|fon[ée]tico", v, re.I):
                    errs.append(f"{k}: «{f}» repite la pista del componente fonético (ya la muestra la tarjeta); usa «fonetico» o quítala")
        if c.get("ejemplos2") is not None and len(c.get("ejemplos2") or []) < 2:
            warns.append(f"{k}: solo {len(c.get('ejemplos2') or [])} ejemplo(s) para la segunda lectura; usa dos o quita la segunda tarjeta")
        taught = {build.hira(str(c[f]).split(".")[0]) for f in ("lectura", "lectura2") if c.get(f)}
        fon = str(c.get("fonetico") or "")
        fon_r = {build.hira(x) for x in re.findall(r"[ァ-ヿ]+", fon)}
        if fon and fon_r and not fon_r & taught:
            errs.append(f"{k}: «fonetico» {fon} da una lectura que ninguna tarjeta enseña ({'/'.join(sorted(taught))}); quítalo y explícalo en notas si hace falta")
        if fon and fon_r:
            comp, r, own, sib = build.fon_family(FUENTES, data, k)
            sord = lambda x: unicodedata.normalize("NFD", x).replace("\u3099", "").replace("\u309a", "")
            near = any(sord(o) == sord(r) for o in FUENTES.get(comp, {}).get("on", []))
            if comp in FUENTES and not own and not near and not sib:
                errs.append(f"{k}: «fonetico» {fon}: {comp} por sí solo se lee {'/'.join(FUENTES[comp]['on'])} y ningún otro kanji Jōyō de su familia se lee {r}; la pista confunde. Quítala")
        if fon and (c.get("mnemo_lectura") or c.get("mnemo_lectura2")):
            warns.append(f"{k}: tiene «fonetico» y además mnemo_lectura; sobra una de las dos pistas")
        for f, lf in (("ejemplos", "lectura"), ("ejemplos2", "lectura2")):
            target = str(c.get(lf) or "")
            if "." not in target:
                continue
            oku = target.split(".", 1)[1]
            for e in c.get(f) or []:
                if isinstance(e, list) and e and isinstance(e[0], str) and e[0].startswith(k) and len(e[0]) > 1:
                    rest = e[0][1:]
                    U2I = dict(zip("うくぐすつぬぶむる", "いきぎしちにびみり"))
                    # Sustantivo del mismo verbo: 扱う → 扱い (godan), 悔いる → 悔い (ichidan).
                    nouns = {oku[:-1] + U2I.get(oku[-1], ""), oku[:-1] if oku.endswith("る") else None} if oku else set()
                    if all("ぁ" <= ch <= "ゟ" for ch in rest) and rest != oku and rest not in nouns and rest[-1] in "うくぐすつぬぶむるい":
                        errs.append(f"{k}: el ejemplo {e[0]} es otro verbo/adjetivo, no {k}{oku} ({target}); va en notas")
        for f in ("secundarios", "aceptadas_extra"):
            for x in c.get(f) or []:
                if not isinstance(x, str) or re.search(r"[\[\]{}<>\u3040-\u30ff\u4e00-\u9fff]", x) or not x.strip():
                    errs.append(f"{k}: «{f}» tiene un valor mal formado: {x!r}")
        main = {build.fold(x) for x in [c.get("significado") or ""] + list(c.get("secundarios") or []) if isinstance(x, str)}
        dup = [x for x in c.get("aceptadas_extra") or [] if isinstance(x, str) and build.fold(x) in main]
        if dup:
            warns.append(f"{k}: aceptadas_extra {dup} solo repiten otra respuesta sin tildes (la tarjeta ya ignora tildes); quítalas")
        ms = c.get("mnemo_significado") or ""
        if isinstance(ms, str) and c.get("significado") and build.fold(c["significado"]) not in build.fold(ms):
            warns.append(f"{k}: la mnemotecnia de significado no termina en el significado principal «{c['significado']}»")
        exs = c.get("ejemplos") or []
        if len(exs) < 2:
            warns.append(f"{k}: solo {len(exs)} ejemplo(s) para la lectura objetivo")
        if c.get("lectura2") and not c.get("ejemplos2"):
            errs.append(f"{k}: tiene «lectura2» pero no «ejemplos2»")
        for f in ("ejemplos", "ejemplos2"):
            for e in c.get(f) or []:
                if not (isinstance(e, list) and len(e) == 3 and all(isinstance(x, str) and x for x in e)):
                    errs.append(f"{k}: ejemplo mal formado {e} (debe ser [palabra, lectura, significado])")
        names = c.get("componentes_nombres") or {}
        if set(names) - set(c.get("componentes") or []):
            errs.append(f"{k}: «componentes_nombres» nombra algo que no está en «componentes»")
        if pkt.get(k):
            kvg = {x["c"] for x in pkt[k]["componentes_kanjivg"]}
            other = [x for x in c.get("componentes") or [] if x not in kvg]
            if other:
                warns.append(f"{k}: componentes distintos de KanjiVG {other} (KanjiVG: {sorted(kvg)})")

    hooks = sum(1 for c in data.values() if isinstance(c, dict) and (c.get("mnemo_lectura") or c.get("mnemo_lectura2")))
    if hooks > max(8, len(data) // 6):
        warns.append(f"{hooks} kanji con mnemotecnia de lectura: demasiadas; deja solo las de sonido exacto y natural (≈ 1 de cada 6 como máximo)")
    l2 = sum(1 for c in data.values() if isinstance(c, dict) and c.get("lectura2"))
    # Los lotes 01–08 (los ~480 kanji más frecuentes) admiten hasta la mitad: ahí casi todas las kun son vocabulario N5–N4.
    m = re.search(r"lote-(\d+)", path.name)
    cap = len(data) // 2 if m and int(m.group(1)) <= 8 else len(data) // 3
    if l2 > cap:
        errs.append(f"{l2} kanji con lectura2: el máximo es {cap} en este lote")
    cl = [k for k, c in data.items() if isinstance(c, dict) and CLICHE.search(c.get("mnemo_significado") or "")]
    if len(cl) > 3:
        warns.append(f"Muletilla «cartel/letrero/etiqueta que dice…» en {len(cl)} mnemotecnias ({''.join(cl)}); varía las imágenes")

    # Comprobaciones del build sobre todo lo curado hasta ahora (incluido este archivo).
    build.PARTIAL = True
    build.SOLO_LOTE = path
    build.errors.clear()
    build.warnings.clear()
    src, vocab, cur, rad = build.load()  # incluye este archivo (está en data/curado/kanji/)
    if path.parent != build.CURADO / "kanji":
        errs.append(f"El lote debe estar en {build.CURADO / 'kanji'}")
    items = build.build_items(src, vocab, cur, rad)
    # Nombres de componentes: el del mazo (tabla global o componente curado) o el de componentes_nombres.
    for k, c in data.items():
        if not isinstance(c, dict):
            continue
        ms = build.fold(c.get("mnemo_significado") or "")
        for comp in c.get("componentes") or []:
            name = (c.get("componentes_nombres") or {}).get(comp) or tabla.get(comp) or \
                (cur["componentes"].get(comp) or {}).get("nombre")
            if name and build.fold(name) not in ms and comp not in (c.get("mnemo_significado") or ""):
                warns.append(f"{k}: la mnemotecnia no nombra el componente {comp} («{name}»)")
            elif name and build.fold(name) not in ms:
                warns.append(f"{k}: el componente {comp} se llama «{name}» en el mazo; la mnemotecnia usa otro nombre")
    build.collisions(items)
    mine = set(data)
    pat = re.compile("|".join(re.escape(k) for k in mine)) if mine else None
    for e in build.errors:
        if pat and pat.search(e) and "radical nº" not in e:
            errs.append(e)
    for w in build.warnings:
        if pat and pat.search(w):
            warns.append(w)
    return errs, warns


def check_comp_file(path: Path) -> tuple[list, list]:
    errs, warns = [], []
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    tmp = Path(tempfile.mkdtemp())
    for ch, c in data.items():
        if not isinstance(c, dict):
            errs.append(f"{ch}: la entrada no es un diccionario")
            continue
        unknown = set(c) - COMP_KEYS
        if unknown:
            errs.append(f"{ch}: claves desconocidas {sorted(unknown)}")
        for f in ("nombre", "aceptadas", "mnemotecnia", "svg_de"):
            if not c.get(f):
                errs.append(f"{ch}: falta «{f}»")
        if c.get("aceptadas") and (not isinstance(c["aceptadas"], list) or c.get("nombre") not in c["aceptadas"]):
            errs.append(f"{ch}: «aceptadas» debe ser una lista que incluya el nombre")
        text_problems(ch, "nombre", c.get("nombre"), errs, 30)
        text_problems(ch, "descripcion", c.get("descripcion"), errs, 220)
        text_problems(ch, "mnemotecnia", c.get("mnemotecnia"), errs, 200)
        if c.get("mnemotecnia") and ETYMO.search(c["mnemotecnia"]):
            errs.append(f"{ch}: la mnemotecnia se presenta como etimología")
        if c.get("svg_de") and not build.component_svg(ch, c["svg_de"], tmp / "x.svg"):
            errs.append(f"{ch}: no se puede extraer del SVG de {c['svg_de']}")
    return errs, warns


def check_radicals(path: Path) -> tuple[list, list]:
    errs = []
    data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
    missing = [n for n in range(1, 215) if n not in data]
    if missing:
        errs.append(f"Faltan radicales: {missing}")
    for n, r in data.items():
        if not (isinstance(r, dict) and r.get("forma") and r.get("nombre")):
            errs.append(f"Radical {n}: faltan «forma» o «nombre»")
    return errs, []


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    path = Path(sys.argv[1]).resolve()
    if path.name == "radicales.yaml":
        errs, warns = check_radicals(path)
    elif path.parent.name == "componentes":
        errs, warns = check_comp_file(path)
    else:
        errs, warns = check_kanji_file(path)
    for w in warns:
        print("AVISO", w)
    for e in errs:
        print("ERROR", e)
    print(f"{len(errs)} errores, {len(warns)} avisos")
    return 1 if errs else 0


if __name__ == "__main__":
    sys.exit(main())
