"""Paso 1: extrae y une los datos de las fuentes abiertas para los 2.136 kanji Jōyō.

Salida: build/kanji_fuentes.json (un registro por kanji, sin contenido curado).
Fuentes (ver docs/FUENTES_Y_LICENCIAS.md):
  - KANJIDIC2 (EDRDG, CC BY-SA 4.0): lecturas, significados es/en, grado, trazos, frecuencia, JLPT antiguo.
  - KanjiVG (CC BY-SA 3.0): descomposición en componentes, marcas fonéticas/radicales.
  - JMdict + JmdictFurigana (EDRDG CC BY-SA 4.0 / Doublevil CC BY-SA 4.0): uso de cada lectura en palabras comunes.
  - scriptin/kanji-frequency (CC BY 4.0): frecuencia en noticias, Wikipedia y Aozora.
  - Listas JLPT de Jonathan Waller (tanos.co.uk, CC BY) vía davidluzgouveia/kanji-data (solo el campo jlpt_new).
"""
from __future__ import annotations

import csv
import gzip
import json
import re
import sys
import unicodedata
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "sources"
BUILD = ROOT / "build"

KATA_TO_HIRA = {chr(c): chr(c - 0x60) for c in range(0x30A1, 0x30F7)}


def hira(s: str) -> str:
    return "".join(KATA_TO_HIRA.get(ch, ch) for ch in s)


def parse_kanjidic() -> tuple[dict, str]:
    root = ET.parse(gzip.open(SRC / "kanjidic2.xml.gz")).getroot()
    version = root.findtext("header/database_version")
    out = {}
    for c in root.findall("character"):
        grade = c.findtext("misc/grade")
        if grade is None or int(grade) > 8:
            continue  # grados 1-6 = kyōiku, 8 = resto de Jōyō
        lit = c.findtext("literal")
        rm = c.findall("reading_meaning/rmgroup/reading")
        mean = c.findall("reading_meaning/rmgroup/meaning")
        out[lit] = {
            "kanji": lit,
            "codepoint": f"{ord(lit):05x}",
            "grado": int(grade),
            "trazos": int(c.findall("misc/stroke_count")[0].text),
            "freq_kanjidic": int(c.findtext("misc/freq")) if c.findtext("misc/freq") else None,
            "jlpt_antiguo": int(c.findtext("misc/jlpt")) if c.findtext("misc/jlpt") else None,
            "radical_clasico": int([r for r in c.findall("radical/rad_value") if r.get("rad_type") == "classical"][0].text),
            "on": [r.text for r in rm if r.get("r_type") == "ja_on"],
            "kun": [r.text for r in rm if r.get("r_type") == "ja_kun"],
            "es_kanjidic": [m.text for m in mean if m.get("m_lang") == "es"],
            "en_kanjidic": [m.text for m in mean if m.get("m_lang") is None],
        }
    return out, version


def parse_kanjivg(lit: str) -> dict:
    """Componentes de primer nivel (y su marca fonética/radical) según KanjiVG."""
    path = SRC / "kvg" / "kanji" / f"{ord(lit):05x}.svg"
    if not path.exists():
        return {"componentes_kvg": [], "fonetico_kvg": None, "radical_kvg": None, "svg": None}
    text = path.read_text(encoding="utf-8")
    # El DTD interno declara atributos con prefijo kvg:, que ElementTree no acepta sin espacio de nombres.
    text = re.sub(r"<!DOCTYPE.*?\]>", "", text, flags=re.S).replace("kvg:", "kvg_")
    root = ET.fromstring(text)
    ns = "{http://www.w3.org/2000/svg}"
    top = None
    for g in root.iter(ns + "g"):
        if g.get("id", "").endswith(f"{ord(lit):05x}") and g.get("kvg_element"):
            top = g
            break
    comps, phon, rad = [], None, None

    def walk(g, depth):
        nonlocal phon, rad
        for ch in g.findall(ns + "g"):
            el = ch.get("kvg_element")
            if el is None:
                walk(ch, depth)  # grupos sin elemento: descender
                continue
            if ch.get("kvg_part") not in (None, "1"):
                continue
            if depth == 0:
                comps.append({"c": el, "original": ch.get("kvg_original"), "pos": ch.get("kvg_position")})
            if ch.get("kvg_phon") and phon is None:
                phon = ch.get("kvg_phon")
            if ch.get("kvg_radical") == "general" and rad is None:
                rad = ch.get("kvg_original") or el
            if depth == 0:
                walk(ch, depth + 1)

    if top is not None:
        if top.get("kvg_radical") == "general":
            rad = lit
        walk(top, 0)
    return {"componentes_kvg": comps, "fonetico_kvg": phon, "radical_kvg": rad, "svg": path.name}


def parse_jmdict_priority() -> dict[tuple[str, str], dict]:
    """(escritura, lectura) -> prioridad y glosas en español si existen."""
    pri = {}
    with gzip.open(SRC / "JMdict.gz") as f:
        for _, e in ET.iterparse(f):
            if e.tag != "entry":
                continue
            kebs = {k.findtext("keb"): [p.text for p in k.findall("ke_pri")] for k in e.findall("k_ele")}
            rebs = [(r.findtext("reb"), [p.text for p in r.findall("re_pri")], [x.text for x in r.findall("re_restr")]) for r in e.findall("r_ele")]
            spa, eng = [], []
            for s in e.findall("sense"):
                for g in s.findall("gloss"):
                    lang = g.get("{http://www.w3.org/XML/1998/namespace}lang", "eng")
                    (spa if lang == "spa" else eng if lang == "eng" else []).append(g.text)
            for keb, kp in kebs.items():
                applicable = [x for x in rebs if not x[2] or keb in x[2]]
                for i, (reb, rp, restr) in enumerate(applicable):
                    # Lectura minoritaria: no es la primera de la entrada y no tiene marca de frecuencia
                    # propia (前半 ぜんぱん, 各国 かくこく, 南西 みなみにし). No cuenta como uso ni como ejemplo.
                    principal = i == 0 or bool(rp)
                    tags = (set(kp) & set(rp) if kp and rp else set(kp or [])) if principal else set()
                    score = 0
                    for t in tags:
                        if t in ("news1", "ichi1", "spec1", "gai1"):
                            score += 2
                        elif t in ("news2", "ichi2", "spec2", "gai2"):
                            score += 1
                        elif t.startswith("nf"):
                            score += max(0, 3 - (int(t[2:]) - 1) // 16)  # nf01-nf48 -> 3..1
                    pri[(keb, reb)] = {"score": score, "spa": spa[:4], "eng": eng[:3], "id": e.findtext("ent_seq"),
                                       "principal": principal}
            e.clear()
    return pri


def reading_usage(joyo: dict, pri: dict) -> tuple[dict[str, dict], dict]:
    """Para cada kanji: en cuántas palabras comunes aparece cada lectura (según JmdictFurigana).

    También devuelve un índice palabra|lectura -> [puntuación, segmentos, glosas es] para
    verificar los ejemplos curados."""
    data = json.loads((SRC / "JmdictFurigana.json").read_text(encoding="utf-8-sig"))
    # La forma Jōyō oficial 𠮟 (U+20B9F) no tiene furigana propia: se copia la de 叱, su variante habitual.
    for item in [x for x in data if "叱" in x["text"]]:
        t = item["text"].replace("叱", "𠮟")
        if (item["text"], item["reading"]) in pri:
            pri[(t, item["reading"])] = pri[(item["text"], item["reading"])]
        data.append({"text": t, "reading": item["reading"],
                     "furigana": [{**s, "ruby": s["ruby"].replace("叱", "𠮟")} for s in item["furigana"]]})
    index = {}
    for item in data:
        if any(ch in joyo for ch in item["text"]):
            p = pri.get((item["text"], item["reading"]))
            if p:
                index[item["text"] + "|" + item["reading"]] = [p["score"], [[s["ruby"], s.get("rt") or ""] for s in item["furigana"]], p["spa"], p["id"], p["principal"]]
    usage: dict[str, Counter] = defaultdict(Counter)
    examples: dict[str, dict[str, list]] = defaultdict(lambda: defaultdict(list))
    for item in data:
        p = pri.get((item["text"], item["reading"]))
        if not p or p["score"] == 0:
            continue
        for seg in item["furigana"]:
            ruby, rt = seg["ruby"], seg.get("rt")
            if len(ruby) != 1 or ruby not in joyo or not rt:
                continue
            r = hira(rt)
            usage[ruby][r] += p["score"]
            examples[ruby][r].append((p["score"], item["text"], item["reading"], p["spa"], p["eng"], p["id"]))
    out = {}
    for k in joyo:
        ex = {r: [dict(palabra=t, lectura=rd, es=s, en=e, jmdict=i, puntos=sc) for sc, t, rd, s, e, i in sorted(v, key=lambda x: (-x[0], len(x[1])))[:8]]
              for r, v in examples[k].items()}
        out[k] = {"uso_lecturas": dict(usage[k].most_common()), "ejemplos_por_lectura": ex}
    return out, index


def corpus_freq() -> dict[str, dict[str, int]]:
    out: dict[str, dict[str, int]] = defaultdict(dict)
    for name in ("news", "wikipedia", "aozora"):
        with open(SRC / f"freq_{name}_characters.csv", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                if row["rank"] != "0":
                    out[row["char"]][name] = int(row["rank"])
    return out


def main() -> None:
    BUILD.mkdir(exist_ok=True)
    joyo, kd_version = parse_kanjidic()
    assert len(joyo) == 2136, f"Se esperaban 2136 kanji Jōyō, hay {len(joyo)}"
    print("KANJIDIC2", kd_version, len(joyo), "kanji Jōyō", file=sys.stderr)
    waller = json.loads((SRC / "kanjidata-kanji.json").read_text(encoding="utf-8"))
    freqs = corpus_freq()
    print("JMdict…", file=sys.stderr)
    pri = parse_jmdict_priority()
    print("JmdictFurigana…", file=sys.stderr)
    usage, index = reading_usage(joyo, pri)
    (BUILD / "vocab_index.json").write_text(json.dumps(index, ensure_ascii=False), encoding="utf-8")
    for k, rec in joyo.items():
        rec.update(parse_kanjivg(k))
        rec["jlpt_waller"] = (waller.get(k) or {}).get("jlpt_new")
        rec["frecuencia_corpus"] = freqs.get(k, {})
        rec.update(usage[k])
        assert unicodedata.normalize("NFC", k) == k
    out = {"meta": {"kanjidic2_version": kd_version, "total": len(joyo)}, "kanji": joyo}
    (BUILD / "kanji_fuentes.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print("OK", BUILD / "kanji_fuentes.json", file=sys.stderr)


if __name__ == "__main__":
    main()
