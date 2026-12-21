"""Paso 2: une datos de fuentes + contenido curado, valida, ordena y genera el mazo.

Uso:  python src/build.py               mazo completo (todos los lotes curados) → dist/kanji-es.*
      python src/build.py --prototipo   solo los 30 kanji revisados → dist/kanji-es-prototipo.* (pruebas)
      python src/build.py --parcial     mientras faltan lotes → dist/kanji-es-parcial.*
      python src/build.py --beta        versión visual independiente → build/kanji-es-beta.apkg
Salida en dist/: .apkg, base de datos JSON/CSV, plantillas exportadas e informe de control de calidad.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
import html
import json
import math
import re
import shutil
import sys
import unicodedata
import xml.etree.ElementTree as ET
from pathlib import Path

import genanki
import yaml

ROOT = Path(__file__).resolve().parents[1]
BUILD = ROOT / "build"
DIST = ROOT / "dist"
TPL = ROOT / "src" / "templates"
KVG = ROOT / "sources" / "kvg" / "kanji"
JMDICT = ROOT / "sources" / "JMdict.gz"
VERSION = "1.2.2"

# Identificadores estables: no cambiarlos nunca o se perdería la correspondencia con el progreso.
MODEL_KANJI_ID = 1764219001
MODEL_COMP_ID = 1764219002
DECK_ID = 1764219100
DECK_NAME = "Kanji ES::Jōyō"
GUID_NS = "kanji-es"

KATA_TO_HIRA = {chr(c): chr(c - 0x60) for c in range(0x30A1, 0x30F7)}
HIRA_TO_KATA = {v: k for k, v in KATA_TO_HIRA.items()}
VOICE = dict(zip("かきくけこさしすせそたちつてとはひふへほ", "がぎぐげござじずぜぞだぢづでどばびぶべぼ"))
VOICE_P = dict(zip("はひふへほ", "ぱぴぷぺぽ"))

# PARTIAL: validación de un lote suelto; los kanji Jōyō aún sin curar cuentan como definidos.
PARTIAL = "--parcial" in sys.argv
# --prototipo: solo los 30 kanji revisados (es el mazo que usan las pruebas automáticas).
ONLY_PROTO = "--prototipo" in sys.argv
SOLO_LOTE = None  # validar.py: cargar solo este lote (otros pueden estar a medio escribir)
OUT_STEM = "kanji-es-prototipo" if ONLY_PROTO else ("kanji-es-parcial" if PARTIAL else "kanji-es")
CURADO = ROOT / "data" / "curado"
BETA = "--beta" in sys.argv
if BETA:
    import beta
    if PARTIAL:
        raise SystemExit("La beta no admite --parcial")
    MODEL_KANJI_ID, MODEL_COMP_ID, DECK_ID = 1764219201, 1764219202, 1764219300
    GUID_NS = "kanji-es-beta"
    DECK_NAME = "Kanji ES Beta::Jōyō"
    OUT_STEM += "-beta"

ESTADO_PROTOTIPO = "Revisado (prototipo)"
ESTADO_LOTE = "Generado con IA a partir de fuentes abiertas y validado automáticamente; revisión humana por muestreo"
errors: list[str] = []
warnings: list[str] = []
checks: list[str] = []


def hira(s: str) -> str:
    return "".join(KATA_TO_HIRA.get(c, c) for c in s)


def kata(s: str) -> str:
    return "".join(HIRA_TO_KATA.get(c, c) for c in s)


def pretty_kun(r: str) -> str:
    """やす.む -> やす(む); conserva los guiones de afijo."""
    if "." in r:
        a, b = r.split(".", 1)
        return f"{a}({b})"
    return r


def forms(r: str) -> set[str]:
    r = hira(r).replace("-", "")
    if "." in r:
        a, b = r.split(".", 1)
        out = {a, a + b}
        # Forma continuativa absorbida en la furigana: 建(たて)物 de た.てる, 話(はなし) de はな.す.
        u2i = dict(zip("うくぐすつぬぶむる", "いきぎしちにびみり"))
        if b[-1:] in u2i:
            out |= {a + b[:-1], a + b[:-1] + u2i[b[-1]]}
        return out
    return {r}


def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def fold(s: str) -> str:
    """Clave de comparación de significados: sin tildes ni ñ (como compara la tarjeta)."""
    return strip_accents(norm_meaning(s))


def norm_meaning(s: str) -> str:
    s = unicodedata.normalize("NFKC", s).lower()
    s = re.sub(r"[.,;:!?¡¿\"'«»()\[\]{}…]", " ", s)
    s = re.sub(r"\s+", " ", s).strip()
    return re.sub(r"^(el|la|los|las|un|una|unos|unas|lo)\s+", "", s)


def variants_of(base: set[str]) -> set[str]:
    out = set()
    for b in base:
        if not b:
            continue
        cands = {b}
        if b[-1] in "つちくき" and len(b) > 1:
            cands.add(b[:-1] + "っ")
        for c in list(cands):
            if c[0] in VOICE:
                out.add(VOICE[c[0]] + c[1:])
            if c[0] in VOICE_P:
                out.add(VOICE_P[c[0]] + c[1:])
        out |= cands
    return out - base


# ---------------------------------------------------------------- SVG

def kvg_svg(lit: str) -> Path | None:
    p = KVG / f"{ord(lit):05x}.svg"
    return p if p.exists() else None


def path_bbox(d: str) -> tuple[float, float, float, float]:
    """Caja aproximada (incluye puntos de control) de un path de KanjiVG."""
    toks = re.findall(r"[MmCcSsLlHhVvZz]|-?\d*\.?\d+(?:e-?\d+)?", d)
    x = y = 0.0
    xs, ys = [], []
    cmd = None
    i = 0
    nums: list[float] = []

    def flush():
        nonlocal x, y
        if cmd is None:
            return
        rel = cmd.islower()
        c = cmd.upper()
        step = {"M": 2, "L": 2, "C": 6, "S": 4, "H": 1, "V": 1}.get(c, 0)
        if step == 0:
            return
        for k in range(0, len(nums) - step + 1, step):
            grp = nums[k:k + step]
            if c == "H":
                x = x + grp[0] if rel else grp[0]
                xs.append(x); ys.append(y)
                continue
            if c == "V":
                y = y + grp[0] if rel else grp[0]
                xs.append(x); ys.append(y)
                continue
            pts = [(grp[j], grp[j + 1]) for j in range(0, step, 2)]
            for px, py in pts:
                ax, ay = (x + px, y + py) if rel else (px, py)
                xs.append(ax); ys.append(ay)
            ex, ey = pts[-1]
            x, y = (x + ex, y + ey) if rel else (ex, ey)

    while i < len(toks):
        t = toks[i]
        if re.match(r"[A-Za-z]", t):
            flush()
            cmd, nums = t, []
        else:
            nums.append(float(t))
        i += 1
    flush()
    return min(xs), min(ys), max(xs), max(ys)


def component_svg(comp: str, parent: str, out: Path, color: str = "#ffffff") -> bool:
    """Extrae el grupo `comp` del SVG de KanjiVG de `parent` y lo recorta."""
    src = kvg_svg(parent)
    if not src:
        return False
    text = re.sub(r"<!DOCTYPE.*?\]>", "", src.read_text(encoding="utf-8"), flags=re.S).replace("kvg:", "kvg_")
    root = ET.fromstring(text)
    ns = "{http://www.w3.org/2000/svg}"
    grp = None
    for g in root.iter(ns + "g"):
        if g.get("kvg_element") == comp:
            grp = g
            break
    if grp is None:
        return False
    ds = [p.get("d") for p in grp.iter(ns + "path")]
    boxes = [path_bbox(d) for d in ds]
    x0, y0 = min(b[0] for b in boxes), min(b[1] for b in boxes)
    x1, y1 = max(b[2] for b in boxes), max(b[3] for b in boxes)
    size = max(x1 - x0, y1 - y0) + 12
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    vb = f"{cx - size / 2:.1f} {cy - size / 2:.1f} {size:.1f} {size:.1f}"
    paths = "".join(f'<path d="{d}"/>' for d in ds)
    out.write_text(
        "<?xml version=\"1.0\" encoding=\"UTF-8\"?>\n"
        "<!-- Derivado de KanjiVG (Ulrich Apel, CC BY-SA 3.0, https://kanjivg.tagaini.net) -->\n"
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{vb}" width="109" height="109">'
        f'<g style="fill:none;stroke:{color};stroke-width:4;stroke-linecap:round;stroke-linejoin:round;">{paths}</g></svg>\n',
        encoding="utf-8")
    return True


# ---------------------------------------------------------------- Carga

def load():
    src = json.loads((BUILD / "kanji_fuentes.json").read_text(encoding="utf-8"))
    vocab = json.loads((BUILD / "vocab_index.json").read_text(encoding="utf-8"))
    cur = yaml.safe_load((CURADO / "prototipo.yaml").read_text(encoding="utf-8"))
    for c in cur["kanji"].values():
        c["_estado"], c["_lote"] = ESTADO_PROTOTIPO, "prototipo"
    # Componentes y kanji del mazo completo, en archivos por lote. El prototipo tiene prioridad.
    for f in ([] if ONLY_PROTO else sorted((CURADO / "componentes").glob("*.yaml"))):
        for ch, c in (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).items():
            cur["componentes"].setdefault(ch, c)
    kfiles = [SOLO_LOTE] if SOLO_LOTE else sorted((CURADO / "kanji").glob("*.yaml"))
    for f in ([] if ONLY_PROTO else kfiles):
        for k, c in (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).items():
            if k in cur["kanji"]:
                if cur["kanji"][k]["_lote"] != "prototipo":
                    errors.append(f"{k}: definido en dos lotes ({cur['kanji'][k]['_lote']} y {f.stem})")
                continue
            c["_estado"], c["_lote"] = c.get("estado") or ESTADO_LOTE, f.stem
            cur["kanji"][k] = c
    # Un carácter que ya es kanji del mazo no se repite como componente (舌 en el prototipo).
    for ch in [ch for ch in cur["componentes"] if ch in cur["kanji"]]:
        del cur["componentes"][ch]
    rad = yaml.safe_load((CURADO / "radicales.yaml").read_text(encoding="utf-8"))
    return src, vocab, cur, rad


# ---------------------------------------------------------------- Validación del contenido curado

def check_example(k: str, ex: list, target: str, vocab: dict, label: str) -> dict:
    word, reading, meaning = ex[0], ex[1], ex[2]
    entry = vocab.get(f"{word}|{reading}")
    if not entry:
        errors.append(f"{k}: el ejemplo {word} ({reading}) no está en JMdict")
        return {"palabra": word, "lectura": reading, "es": meaning, "jmdict": None, "frecuente": False, "exacta": False}
    score, segs, _spa, jid = entry[:4]
    if len(entry) > 4 and not entry[4]:
        best = [key.split("|")[1] for key, v in vocab.items() if key.startswith(word + "|") and len(v) > 4 and v[4]]
        errors.append(f"{k}: el ejemplo {word} ({reading}) usa una lectura minoritaria; la estándar es {'/'.join(best) or '?'}")
    if score == 0:
        warnings.append(f"{k}: el ejemplo {word} ({reading}) no tiene marca de uso frecuente en JMdict")
    used = [hira(rt) for ruby, rt in segs if ruby == k]
    ok_forms = forms(target)
    base_stems = {f for f in ok_forms}
    allowed = base_stems | variants_of(base_stems)
    if not used:
        errors.append(f"{k}: el ejemplo {word} no contiene el kanji")
    elif not any(u in allowed for u in used):
        errors.append(f"{k}: en {word} ({reading}) el kanji se lee {used}, no {label} {target}")
    # Comprueba el segmento del kanji, no una coincidencia en otro lugar de la palabra.
    full = hira(target).replace(".", "").replace("-", "")
    exact = any(hira(rt) == full or (
        full.startswith(hira(rt)) and i + 1 < len(segs) and not segs[i + 1][1]
        and hira(rt + segs[i + 1][0]).startswith(full)
    ) for i, (ruby, rt) in enumerate(segs) if ruby == k)
    return {"palabra": word, "lectura": reading, "es": meaning, "jmdict": jid,
            "frecuente": score > 0, "exacta": exact}


def load_pos_classes(need: set[tuple[str, str]]) -> dict[tuple[str, str], str]:
    """Extrae de JMdict la clase de conjugación verificada de cada objetivo con okurigana."""
    if not need or not JMDICT.exists():
        return {}
    st = JMDICT.stat()
    sig = f"{st.st_size}:{st.st_mtime_ns}"
    cache_path = BUILD / "pos_index.json"
    pos_map: dict[str, list[str]] | None = None
    if cache_path.exists():
        try:
            cached = json.loads(cache_path.read_text(encoding="utf-8"))
            if cached.get("sig") == sig:
                pos_map = cached.get("pos")
        except Exception:
            pos_map = None
    if pos_map is None:
        raw: dict[str, set[str]] = {}
        with gzip.open(JMDICT, "rb") as f:
            for _, elem in ET.iterparse(f, events=("end",)):
                if elem.tag != "entry":
                    continue
                kebs = [e.text for e in elem.findall("k_ele/keb") if e.text]
                rebs = [e.text for e in elem.findall("r_ele/reb") if e.text]
                poses = {p.text for p in elem.findall("sense/pos") if p.text}
                cls = set()
                for p in poses:
                    if p == "Kuru verb - special class":
                        cls.add("vk")
                    elif p == "Godan verb - Iku/Yuku special class":
                        cls.add("v5s")
                    elif p == "Godan verb with 'u' ending (special class)":
                        cls.add("v5u")
                    elif p == "Ichidan verb":
                        cls.add("v1")
                    elif p.startswith("Godan verb with '"):
                        cls.add("v5")
                    elif p == "adjective (keiyoushi)":
                        cls.add("ai")
                if cls:
                    for k in kebs:
                        for r in rebs:
                            raw.setdefault(f"{k}|{r}", set()).update(cls)
                elem.clear()
        pos_map = {k: sorted(v) for k, v in raw.items()}
        cache_path.write_text(json.dumps({"sig": sig, "pos": pos_map}, ensure_ascii=False), encoding="utf-8")
    out: dict[tuple[str, str], str] = {}
    for pair in need:
        classes = pos_map.get(f"{pair[0]}|{pair[1]}")
        if classes and len(classes) == 1:
            out[pair] = classes[0]
    return out


def build_items(src, vocab, cur, rad):
    kd = src["kanji"]
    comps = cur["componentes"]
    kanji_cur = cur["kanji"]
    items = {}
    kana_re = re.compile(r"^[ぁ-ゖー]+$")
    need_pos: set[tuple[str, str]] = set()
    for k, c in kanji_cur.items():
        for raw_t in [c["lectura"]] + ([c["lectura2"]] if c.get("lectura2") else []):
            if "." in raw_t:
                a, b = raw_t.split(".", 1)
                need_pos.add((k + b, hira(a + b).replace("-", "")))
    pos_classes = load_pos_classes(need_pos)
    vocab_words: dict[str, set[str]] = {}
    for key, val in vocab.items():
        score, segs = val[0], val[1]
        if score < 1:
            continue
        word, reading = key.split("|", 1)
        if len(word) <= 1:
            continue
        r = hira(reading)
        if not kana_re.match(r):
            continue
        for seg_k, _ in segs:
            for ch in seg_k:
                if ch in kanji_cur:
                    vocab_words.setdefault(ch, set()).add(r)
    # Significados aceptados de cada elemento, para detectar choques y kanji parecidos.
    for k, c in kanji_cur.items():
        if k not in kd:
            errors.append(f"{k}: no es un kanji Jōyō según KANJIDIC2")
            continue
        s = kd[k]
        on_h = [hira(r) for r in s["on"]]
        kun_h = s["kun"]
        all_forms = set(on_h)
        for r in kun_h:
            all_forms |= forms(r)
        targets = [c["lectura"]] + ([c["lectura2"]] if c.get("lectura2") else [])
        types = []
        for t in targets:
            f = forms(t)
            in_on = hira(t) in on_h
            in_kun = any(hira(r).replace("-", "") == hira(t) or forms(r) & f == f for r in kun_h)
            if not (in_on or in_kun):
                errors.append(f"{k}: la lectura objetivo {t} no figura en KANJIDIC2 ({s['on']} / {s['kun']})")
            types.append("on" if in_on else "kun")
        if len(types) == 2 and types[0] == types[1]:
            errors.append(f"{k}: las dos lecturas objetivo son {types[0]}'yomi; los anversos serían idénticos")
        # Variantes fonéticas observadas en palabras frecuentes (rendaku, geminación).
        observed = set(s["uso_lecturas"])
        variants = sorted((variants_of(all_forms) & observed) | set(c.get("variantes_extra") or []))
        acc = [c["significado"]] + list(c.get("secundarios") or []) + list(c.get("aceptadas_extra") or [])
        if len({norm_meaning(a) for a in acc}) != len(acc):
            errors.append(f"{k}: respuestas aceptadas duplicadas {acc}")
        ex1 = [check_example(k, e, targets[0], vocab, "lectura") for e in c.get("ejemplos") or []]
        ex2 = [check_example(k, e, targets[1], vocab, "lectura 2") for e in c.get("ejemplos2") or []] if len(targets) > 1 else []
        if not ex1:
            warnings.append(f"{k}: sin ejemplos de vocabulario para la lectura objetivo")
        if len(targets) > 1 and not ex2:
            warnings.append(f"{k}: sin ejemplos para la segunda lectura objetivo")
        r = rad.get(s["radical_clasico"])
        if not r:
            errors.append(f"{k}: falta el nombre del radical nº {s['radical_clasico']}")
        for comp in c.get("componentes") or []:
            if comp == k:
                errors.append(f"{k}: se incluye a sí mismo como componente")
            elif comp not in kanji_cur and comp not in comps and not (PARTIAL and comp in kd):
                errors.append(f"{k}: el componente {comp} no está definido")
        for sk in c.get("similares") or []:
            if sk not in kanji_cur and not (PARTIAL and sk in kd):
                errors.append(f"{k}: el kanji similar {sk} no está en el mazo")
        basic_forms = set(on_h)
        for kr in kun_h:
            rk = hira(kr).replace("-", "")
            if "." in rk:
                a, b = rk.split(".", 1)
                basic_forms |= {a, a + b}
            else:
                basic_forms.add(rk)
        ex_words = {
            hira(e["lectura"]) for e in (ex1 + ex2)
            if len(e["palabra"]) > 1 and kana_re.match(hira(e["lectura"]))
        }
        words = sorted((vocab_words.get(k, set()) | ex_words) - (basic_forms | set(variants)))
        classes = []
        for raw_t in targets:
            if "." in raw_t:
                a, b = raw_t.split(".", 1)
                classes.append(pos_classes.get((k + b, hira(a + b).replace("-", "")), ""))
            else:
                classes.append("")
        items[k] = {"tipo": "kanji", "k": k, "cur": c, "src": s, "acc": acc, "targets": targets, "types": types,
                    "classes": classes, "variants": variants, "words": words, "ex1": ex1, "ex2": ex2, "rad": r}
    for ch, c in comps.items():
        items[ch] = {"tipo": "componente", "k": ch, "cur": c, "acc": [c["nombre"]] + [a for a in c["aceptadas"] if a != c["nombre"]]}
    # Dependencias: cada componente usado debe existir; el orden se calcula después.
    return items


def collisions(items):
    seen: dict[str, list[str]] = {}
    primary: dict[str, list[str]] = {}
    for it in items.values():
        for a in dict.fromkeys(fold(x) for x in it["acc"]):
            seen.setdefault(a, []).append(f"{it['k']}({it['tipo'][0]})")
        if it["tipo"] == "kanji":
            primary.setdefault(fold(it["acc"][0]), []).append(it["k"])
    for a, ks in primary.items():
        if len(ks) > 1:
            errors.append(f"Significado principal repetido: «{a}» → {ks}")
    for a, ks in seen.items():
        kanji_only = [x for x in ks if x.endswith("(k)")]
        if len(kanji_only) > 1:
            owners = primary.get(a, [])
            others = [x for x in kanji_only if x[:-3] not in owners]
            if owners and others:
                # Sin tarjetas inversas no hay ambigüedad: aceptar «cielo» en 天 no confunde con 空.
                warnings.append(f"«{a}» es el significado principal de {owners[0]} y también se acepta en {others}")
            elif not owners:
                warnings.append(f"Respuesta secundaria compartida por varios kanji: «{a}» → {kanji_only}")
        elif len(ks) > 1:
            warnings.append(f"Respuesta compartida entre kanji y componente (tarjetas distintas, sin conflicto): «{a}» → {ks}")
    # Formas sin tilde que coinciden con otra respuesta aceptada de otro elemento.
    ambig = {}
    plain = {norm_meaning(a): it["k"] for it in items.values() for a in it["acc"]}
    for it in items.values():
        for a in it["acc"]:
            n = norm_meaning(a)
            s = strip_accents(n)
            if s != n and s in plain and plain[s] != it["k"]:
                ambig.setdefault(it["k"], []).append(s)
    return ambig


# ---------------------------------------------------------------- Orden pedagógico

def order_items(items):
    """Orden híbrido: dependencias de componentes primero; entre los disponibles, se prioriza la
    frecuencia y la sencillez visual, y se penaliza introducir seguidos kanji parecidos."""
    kanji = {k: it for k, it in items.items() if it["tipo"] == "kanji"}

    def freq_rank(it):
        f = it["src"]["frecuencia_corpus"]
        ranks = [f[x] for x in ("news", "wikipedia", "aozora") if x in f]
        return sum(ranks) / len(ranks) if ranks else 3000

    def base_cost(it):
        return 0.65 * math.log(freq_rank(it) + 1) / math.log(3000) + 0.35 * it["src"]["trazos"] / 20

    # De dos kanji parecidos, primero el de grado escolar más bajo (土 antes que 士, 本 antes que 末/未).
    sim_of = {k: set(kanji[k]["cur"].get("similares") or []) & set(kanji) for k in kanji}
    for k in kanji:
        for s in list(sim_of[k]):
            sim_of[s].add(k)
    # Salvo que uno contenga al otro (味 contiene 未): entonces mandan los componentes.
    def contains(k, target, seen=None):
        seen = seen or set()
        for c in kanji[k]["cur"].get("componentes") or []:
            if c == target or (c in kanji and c not in seen and (seen.add(c) or contains(c, target, seen))):
                return True
        return False
    before = {k: {s for s in sim_of[k] if kanji[s]["src"]["grado"] < kanji[k]["src"]["grado"] and not contains(s, k)}
              for k in kanji}

    placed: list[str] = []
    placed_set: set[str] = set()
    remaining = set(kanji)
    while remaining:
        ready = [k for k in remaining if all(c in placed_set or c not in kanji for c in kanji[k]["cur"].get("componentes") or [])]
        # La regla de parecidos es una preferencia: si bloquea (cadenas 庭→廷, 延→廷, 庭→延), mandan los componentes.
        avail = [k for k in ready if before[k] <= placed_set] or ready
        if not avail:
            errors.append(f"Dependencias circulares: {sorted(remaining)}")
            break

        def cost(k):
            c = base_cost(kanji[k])
            recent = placed[-6:]
            if sim_of[k].intersection(recent):
                c += 0.5  # separar kanji visualmente parecidos
            return c

        k = min(sorted(avail), key=cost)
        for comp in kanji[k]["cur"].get("componentes") or []:
            if comp not in kanji and comp not in placed_set:
                placed.append(comp)
                placed_set.add(comp)
        placed.append(k)
        placed_set.add(k)
        remaining.remove(k)
    return placed


# ---------------------------------------------------------------- Campos

def ja(s: str) -> str:
    return f'<span class="kz-ja" lang="ja">{html.escape(s)}</span>'


def name_of(items, ch):
    it = items.get(ch)
    if not it:
        return ""
    return it["cur"]["significado"] if it["tipo"] == "kanji" else it["cur"]["nombre"]


def comp_html(items, k):
    parts = []
    # componentes_nombres: nombre propio en este kanji (p. ej. la parte de 青 que parece 月 pero no es «luna»)
    labels = items[k]["cur"].get("componentes_nombres") or {}
    for c in items[k]["cur"].get("componentes") or []:
        if items.get(c, {}).get("tipo") == "kanji":
            parts.append(f'<span class="kz-c kz-c-kanji">{ja(c)} {html.escape(labels.get(c) or name_of(items, c))}</span>')
        else:  # imagen: los componentes poco comunes pueden faltar en las fuentes del sistema
            img = f'<img class="kz-cimg" src="kvgc-{ord(c):05x}-n.svg" alt="{c}">'
            parts.append(f'<span class="kz-c kz-c-comp">{img} {html.escape(labels.get(c) or name_of(items, c))}</span>')
    return " + ".join(parts) if parts else '<span class="kz-small">Carácter básico (no se descompone en este mazo).</span>'


AUDIO_DIR = BUILD / "audio"
AUDIO = json.loads((AUDIO_DIR / "manifest.json").read_text(encoding="utf-8")) if (AUDIO_DIR / "manifest.json").exists() else {}
AUDIO_USED: set[str] = set()
HUMAN = ("Kanji alive", "WaniKani")


def audio_of(e):
    a = AUDIO.get(f'{e["palabra"]}|{hira(e["lectura"])}')
    return a if a and (AUDIO_DIR / a["archivo"]).exists() else None


def ex_html(exs):
    if not exs:
        return ""
    lis = []
    for e in exs:
        a = audio_of(e)
        play = ""
        if a:
            AUDIO_USED.add(a["archivo"])
            play = (f'<button class="kz-play" type="button" aria-label="Escuchar {html.escape(e["palabra"])}">▶</button>'
                    f'<audio preload="none" src="{a["archivo"]}"></audio>')
        lis.append(f'<li><span class="kz-w" lang="ja">{html.escape(e["palabra"])}</span>'
                   f'<span class="kz-r" lang="ja">{html.escape(e["lectura"])}</span>{html.escape(e["es"])}{play}</li>')
    return f'<ul class="kz-ex">{"".join(lis)}</ul>'


def main_audio(exs):
    """Prioriza la lectura exacta, después la voz humana y finalmente el orden curado."""
    candidates = [(e["exacta"], a) for e in exs or [] if (a := audio_of(e))]
    if not candidates:
        return ""
    _, best = max(candidates, key=lambda pair: (pair[0], pair[1]["fuente"].startswith(HUMAN)))
    AUDIO_USED.add(best["archivo"])
    return f'[sound:{best["archivo"]}]'


def audio_credits(exs_lists):
    fu = []
    for exs in exs_lists:
        for e in exs or []:
            a = audio_of(e)
            if a and a["fuente"] not in fu:
                fu.append(a["fuente"])
    return " · ".join(fu)


def grade_text(g):
    return {1: "1.º de primaria", 2: "2.º de primaria", 3: "3.º de primaria", 4: "4.º de primaria",
            5: "5.º de primaria", 6: "6.º de primaria", 8: "Secundaria (resto del Jōyō)"}.get(g, "")


def freq_text(s):
    f = s["frecuencia_corpus"]
    parts = []
    for key, label in (("news", "prensa"), ("wikipedia", "Wikipedia"), ("aozora", "literatura")):
        if key in f:
            parts.append(f"nº {f[key]} en {label}")
    if s["freq_kanjidic"]:
        parts.append(f"nº {s['freq_kanjidic']} en KANJIDIC2 (prensa, años 90)")
    return " · ".join(parts)


SOURCES_KANJI = ("Lecturas, trazos, grado y frecuencia: KANJIDIC2 (EDRDG, CC BY-SA 4.0). "
                 "Descomposición y diagrama de trazos: KanjiVG (CC BY-SA 3.0). "
                 "Ejemplos verificados en JMdict (EDRDG, CC BY-SA 4.0) y JmdictFurigana (CC BY-SA 4.0). "
                 "Frecuencia en corpus: scriptin/kanji-frequency (CC BY 4.0). "
                 "JLPT orientativo: listas de Jonathan Waller (tanos.co.uk, CC BY). "
                 "Significados, mnemotecnias y selección de lecturas: Kanji ES (original).")
LICENSE = "CC BY-SA 4.0 · Kanji ES"

KANJI_FIELDS = [
    "Kanji", "ID", "Significado principal", "Significados secundarios", "Respuestas aceptadas",
    "Lectura objetivo", "Lectura objetivo 2", "On'yomi", "Kun'yomi",
    "Mnemotecnia de significado", "Mnemotecnia de lectura", "Mnemotecnia de lectura 2",
    "Radicales", "Componentes", "Componente fonético", "Componente semántico",
    "Número de trazos", "Diagrama de trazos", "Frecuencia", "JLPT orientativo", "Grado escolar",
    "Nivel de aprendizaje", "Ejemplos de vocabulario", "Ejemplos de vocabulario 2", "Kanji similares",
    "Origen", "Notas", "Notas personales", "Sinónimos personales", "Fuentes", "Licencia",
    "Estado de revisión", "Datos de validación", "Audio lectura", "Audio lectura 2", "Créditos de audio",
]
COMP_FIELDS = [
    "Componente", "ID", "Nombre", "Respuestas aceptadas", "Imagen", "Descripción", "Mnemotecnia",
    "Aparece en", "Nivel de aprendizaje", "Notas personales", "Sinónimos personales", "Fuentes", "Licencia",
    "Datos de validación",
]


def safe_json(obj) -> str:
    return (json.dumps(obj, ensure_ascii=False, separators=(",", ":"))
            .replace("&", "\\u0026").replace("<", "\\u003c").replace(">", "\\u003e").replace("'", "\\u0027"))


def fon_family(srcs: dict, cur: dict, k: str) -> tuple[str, str, bool, list[str]]:
    """Componente, lectura (katakana), si el componente se lee así por sí solo, y otros kanji Jōyō de la familia."""
    fo = str(cur.get(k, {}).get("fonetico") or "")
    m = re.findall(r"[ァ-ヿ]+", fo)
    if not fo or not m:
        return fo[:1], "", False, []
    comp, r = fo[0], m[0]

    def used(x):  # on'yomi con uso real (≥ 10 % de la lectura más usada) o enseñadas en el mazo
        s, u = srcs[x], srcs[x].get("uso_lecturas") or {}
        top = max(u.values(), default=0)
        taught = {hira(str((cur.get(x) or {}).get(f) or "").split(".")[0]) for f in ("lectura", "lectura2")}
        return {o for o in s["on"] if not u or u.get(hira(o), 0) >= max(2, top * 0.1) or hira(o) in taught}
    own = comp in srcs and r in used(comp)
    sib = [x for x, s in srcs.items() if x not in (k, comp) and r in s["on"] and r in used(x)
           and (s.get("fonetico_kvg") == comp or str((cur.get(x) or {}).get("fonetico") or "")[:1] == comp)]
    sib.sort(key=lambda x: (srcs[x].get("grado") or 99, srcs[x].get("freq_kanjidic") or 9999))
    return comp, r, own, sib


def fon_html(items, k):
    srcs = {x: it["src"] for x, it in items.items() if it.get("src")}
    cur = {x: items[x]["cur"] for x in srcs}
    fo = cur[k].get("fonetico") or ""
    comp, r, own, sib = fon_family(srcs, cur, k)
    if not r:
        return html.escape(fo)
    out = f"{ja(comp)} → {r}"
    if sib:
        out += f' <span class="kz-small">(familia: {ja("、".join(sib[:4]))})</span>'
    return out


def kanji_record(items, k, level, ambig):
    it = items[k]
    c, s = it["cur"], it["src"]
    sims = c.get("similares") or []
    r = it["rad"] or {}
    rad_html = f'{ja(r.get("forma", ""))} {html.escape(r.get("nombre", ""))} <span class="kz-small">(radical nº {s["radical_clasico"]})</span>' if r else ""
    val = {"types": it["types"], "variants": it["variants"],
           "sim": [{"k": x, "acc": items[x]["acc"]} for x in sims if x in items],
           "ambig": sorted(set(ambig.get(k, [])))}
    if any(it["classes"]):
        val["c"] = it["classes"]
    if it["words"]:
        val["w"] = " ".join(it["words"])
    rec = {
        "Kanji": k,
        "ID": f"K-{ord(k):05x}",
        "Significado principal": c["significado"],
        "Significados secundarios": ", ".join(c.get("secundarios") or []),
        "Respuestas aceptadas": "; ".join(it["acc"]),
        "Lectura objetivo": pretty_kun(it["targets"][0]),
        "Lectura objetivo 2": pretty_kun(it["targets"][1]) if len(it["targets"]) > 1 else "",
        "On'yomi": "、".join(s["on"]),
        "Kun'yomi": "、".join(pretty_kun(x) for x in s["kun"]),
        "Mnemotecnia de significado": html.escape(c.get("mnemo_significado", "")),
        "Mnemotecnia de lectura": html.escape(c.get("mnemo_lectura", "")),
        "Mnemotecnia de lectura 2": html.escape(c.get("mnemo_lectura2", "")),
        "Radicales": rad_html,
        "Componentes": comp_html(items, k),
        "Componente fonético": fon_html(items, k),
        "Componente semántico": html.escape(c.get("semantico", "")),
        "Número de trazos": str(s["trazos"]),
        "Diagrama de trazos": f'<img src="kvg-{ord(k):05x}.svg" alt="Orden de trazos de {k}">' if kvg_svg(k) else "",
        "Frecuencia": freq_text(s),
        "JLPT orientativo": f"N{s['jlpt_waller']}" if s["jlpt_waller"] else "",
        "Grado escolar": grade_text(s["grado"]),
        "Nivel de aprendizaje": str(level),
        "Ejemplos de vocabulario": ex_html(it["ex1"]),
        "Ejemplos de vocabulario 2": ex_html(it["ex2"]),
        "Kanji similares": " · ".join(f'{ja(x)} {html.escape(name_of(items, x))}' for x in sims),
        "Origen": html.escape(c.get("origen", "")),
        "Notas": html.escape(c.get("notas", ""), quote=False),
        "Notas personales": "",
        "Sinónimos personales": "",
        "Fuentes": SOURCES_KANJI,
        "Licencia": LICENSE,
        "Estado de revisión": c.get("_estado", ESTADO_LOTE),
        "Datos de validación": safe_json(val),
        "Audio lectura": main_audio(it["ex1"]),
        "Audio lectura 2": main_audio(it["ex2"]),
        "Créditos de audio": html.escape(audio_credits([it["ex1"], it["ex2"]])),
    }
    return rec


def comp_record(items, ch, level, users, img):
    c = items[ch]["cur"]
    return {
        "Componente": ch,
        "ID": f"C-{ord(ch):05x}",
        "Nombre": c["nombre"],
        "Respuestas aceptadas": "; ".join(items[ch]["acc"]),
        "Imagen": f'<img src="{img}" alt="{ch}">' if img else "",
        "Descripción": html.escape(c.get("descripcion", "")),
        "Mnemotecnia": html.escape(c.get("mnemotecnia", "")),
        "Aparece en": " · ".join(f'{ja(u)} {html.escape(name_of(items, u))}' for u in users),
        "Nivel de aprendizaje": str(level),
        "Notas personales": "",
        "Sinónimos personales": "",
        "Fuentes": "Forma del componente: KanjiVG (CC BY-SA 3.0). Nombre y mnemotecnia: Kanji ES (original).",
        "Licencia": LICENSE,
        "Datos de validación": safe_json({"types": [], "variants": [], "sim": [], "ambig": []}),
    }


# ---------------------------------------------------------------- Plantillas

def tpl(name: str) -> str:
    text = (TPL / name).read_text(encoding="utf-8")
    if "{{" in text or "}}" in text:
        raise SystemExit(f"{name} contiene llaves dobles: Anki las interpretaría como marcadores de plantilla")
    return text


def script(call: str) -> str:
    return f"<script>\n{tpl('kanji.js')}\nKanjiES.{call}();\n</script>"


DATA_KANJI = """<div class="kz-data" hidden aria-hidden="true">
<div id="kz-acc">{{Respuestas aceptadas}}</div><div id="kz-pers">{{Sinónimos personales}}</div>
<div id="kz-on">{{On'yomi}}</div><div id="kz-kun">{{Kun'yomi}}</div>
<div id="kz-r1">{{Lectura objetivo}}</div><div id="kz-r2">{{Lectura objetivo 2}}</div>
<div id="kz-val" data-v='{{Datos de validación}}'></div>
</div>"""

DATA_COMP = """<div class="kz-data" hidden aria-hidden="true">
<div id="kz-acc">{{Respuestas aceptadas}}</div><div id="kz-pers">{{Sinónimos personales}}</div>
<div id="kz-val" data-v='{{Datos de validación}}'></div>
</div>"""

HERO_KANJI = '<div class="kz-hero"><div class="kz-kind">Kanji</div><div class="kz-char" lang="ja">{{Kanji}}</div></div>'
HERO_COMP = ('<div class="kz-hero"><div class="kz-kind">Componente</div><div class="kz-char" lang="ja">'
             '{{#Imagen}}{{Imagen}}{{/Imagen}}{{^Imagen}}{{Componente}}{{/Imagen}}</div></div>')


def section(sec, title, body, cond=None):
    """Sección siempre visible (sin desplegable): lo que se repasa en cada tarjeta."""
    d = f'<div class="kz-sec" data-sec="{sec}"><div class="kz-h">{title}</div><div class="kz-body">{body}</div></div>'
    return f"{{{{#{cond}}}}}{d}{{{{/{cond}}}}}" if cond else d


def sub(title, body, cond=None):
    """Apartado dentro del desplegable «Más»."""
    d = f'<div class="kz-subsec"><div class="kz-h">{title}</div>{body}</div>'
    return f"{{{{#{cond}}}}}{d}{{{{/{cond}}}}}" if cond else d


def more(sec, hint, body):
    """Un único desplegable al final con la consulta secundaria."""
    return (f'<details class="kz-more" data-sec="{sec}"><summary>Más <span class="kz-more-hint">· {hint}</span></summary>'
            f'<div class="kz-body">{body}</div></details>')


def details(sec, title, body, open_=False, cond=None):
    d = f'<details data-sec="{sec}"{" open" if open_ else ""}><summary>{title}</summary><div class="kz-body">{body}</div></details>'
    return f"{{{{#{cond}}}}}{d}{{{{/{cond}}}}}" if cond else d


READINGS_BODY = ("<p><span class=\"kz-label\">On'yomi:</span> <span class=\"kz-ja\" lang=\"ja\">{{On'yomi}}</span></p>"
                 "<p><span class=\"kz-label\">Kun'yomi:</span> <span class=\"kz-ja\" lang=\"ja\">{{Kun'yomi}}</span></p>"
                 "<p><span class=\"kz-label\">Lecturas objetivo:</span> <span class=\"kz-ja\" lang=\"ja\">{{Lectura objetivo}}"
                 "{{#Lectura objetivo 2}} · {{Lectura objetivo 2}}{{/Lectura objetivo 2}}</span></p>")
PHONETIC_BODY = "{{#Componente fonético}}<p><span class=\"kz-label\">Fonético:</span> <span class=\"kz-ja\" lang=\"ja\">{{Componente fonético}}</span></p>{{/Componente fonético}}"
COMP_BODY = ("{{Componentes}}"
             "{{#Componente semántico}}<p><span class=\"kz-label\">Semántico:</span> <span class=\"kz-ja\" lang=\"ja\">{{Componente semántico}}</span></p>{{/Componente semántico}}"
             + PHONETIC_BODY +
             "{{#Radicales}}<p><span class=\"kz-label\">Radical:</span> {{Radicales}}</p>{{/Radicales}}")
INFO_BODY = ("<dl class=\"kz-grid\">"
             "<dt>Trazos</dt><dd>{{Número de trazos}}</dd>"
             "{{#JLPT orientativo}}<dt>JLPT</dt><dd>{{JLPT orientativo}} <span class=\"kz-small\">(orientativo)</span></dd>{{/JLPT orientativo}}"
             "{{#Grado escolar}}<dt>Escuela</dt><dd>{{Grado escolar}}</dd>{{/Grado escolar}}"
             "{{#Frecuencia}}<dt>Frecuencia</dt><dd>{{Frecuencia}}</dd>{{/Frecuencia}}"
             "<dt>Nivel</dt><dd>{{Nivel de aprendizaje}}</dd>"
             "<dt>Revisión</dt><dd>{{Estado de revisión}}</dd>"
             "</dl><p class=\"kz-small\">{{Fuentes}} · {{Licencia}}</p>"
             "{{#Créditos de audio}}<p class=\"kz-small\">Audio: {{Créditos de audio}}</p>{{/Créditos de audio}}")
NOTES_BODY = ("{{#Origen}}<p><span class=\"kz-label\">Origen:</span> {{Origen}}</p>{{/Origen}}"
              "{{#Notas}}<p>{{Notas}}</p>{{/Notas}}"
              "{{#Notas personales}}<p><span class=\"kz-label\">Mis notas:</span> {{Notas personales}}</p>{{/Notas personales}}")


def kanji_templates():
    def front(kind, slot, typed, prompt):
        cls = "kz-meaning" if kind == "meaning" else "kz-reading"
        key = f"{{{{ID}}}}-{kind[0]}{slot}"
        return (f'<div id="kz" class="kz kz-kanji kz-front {cls}" data-card="{kind}" data-slot="{slot}" data-key="{key}">'
                f'{HERO_KANJI}<div class="kz-prompt">{prompt}</div>'
                f'<div class="kz-input">{{{{type:{typed}}}}}</div><div id="kz-msg" class="kz-msg" aria-live="polite"></div>'
                f'{DATA_KANJI}</div>{script("front")}')

    def back(kind, slot, typed, prompt, answer, sections):
        cls = "kz-meaning" if kind == "meaning" else "kz-reading"
        key = f"{{{{ID}}}}-{kind[0]}{slot}"
        return (f'<div id="kz" class="kz kz-kanji kz-back {cls}" data-card="{kind}" data-slot="{slot}" data-key="{key}">'
                f'{HERO_KANJI}<div class="kz-prompt">{prompt}</div>'
                f'<div class="kz-typeans">{{{{type:{typed}}}}}</div><div id="kz-result" class="kz-result" aria-live="polite"></div>'
                f'<div class="kz-answer">{answer}</div><div id="kz-grade" class="kz-grade"></div>'
                f'<div class="kz-sections">{sections}</div>{DATA_KANJI}</div>{script("back")}')

    strokes = sub("Orden de trazos", '<div class="kz-strokes">{{Diagrama de trazos}}</div>', cond="Diagrama de trazos")
    similar = sub("Kanji parecidos", "{{Kanji similares}}", cond="Kanji similares")
    info = sub("Datos", INFO_BODY)
    notes = ("{{#Origen}}" + sub("Notas", NOTES_BODY) + "{{/Origen}}"
             "{{^Origen}}{{#Notas}}" + sub("Notas", NOTES_BODY) + "{{/Notas}}{{/Origen}}"
             "{{^Origen}}{{^Notas}}{{#Notas personales}}" + sub("Notas", NOTES_BODY) + "{{/Notas personales}}{{/Notas}}{{/Origen}}")
    examples_all = sub("Palabras de ejemplo", "{{Ejemplos de vocabulario}}{{Ejemplos de vocabulario 2}}", cond="Ejemplos de vocabulario")

    m_answer = ('<div class="kz-main">{{Significado principal}}</div>'
                '{{#Significados secundarios}}<div class="kz-sub">También: {{Significados secundarios}}</div>{{/Significados secundarios}}'
                '{{#Sinónimos personales}}<div class="kz-sub">Tus sinónimos: {{Sinónimos personales}}</div>{{/Sinónimos personales}}')
    structure = COMP_BODY.removeprefix("{{Componentes}}").replace(PHONETIC_BODY, "")
    extra = sub("Radical y función", structure) if BETA else ""
    m_sections = (section("m-comp", "Componentes", "{{Componentes}}" + PHONETIC_BODY if BETA else COMP_BODY)
                  + section("m-mnemo", "Mnemotecnia", '<div class="kz-mnemo">{{Mnemotecnia de significado}}</div>', cond="Mnemotecnia de significado")
                  + more("m-more", "lecturas, ejemplos, trazos",
                         extra + similar + sub("Lecturas", READINGS_BODY) + examples_all + strokes + notes + info))

    def r_answer(field, audio):
        return (f'<div class="kz-main" lang="ja">{{{{{field}}}}}</div>'
                f'{{{{#{audio}}}}}<div class="kz-audio">{{{{{audio}}}}}</div>{{{{/{audio}}}}}'
                '<div class="kz-sub"><span class="kz-tag kz-rtype">lectura</span> · {{Significado principal}}</div>'
                '<div class="kz-rhint kz-small"></div>')

    def r_sections(mnemo, exfield):
        return (section("r-mnemo", "Mnemotecnia de lectura", f'<div class="kz-mnemo">{{{{{mnemo}}}}}</div>', cond=mnemo)
                + section("r-ex", "Palabras con esta lectura", f"{{{{{exfield}}}}}", cond=exfield)
                + more("r-more", "todas las lecturas, componentes, trazos",
                       sub("Todas las lecturas", READINGS_BODY) + sub("Componentes", COMP_BODY) + strokes + notes + info))

    return [
        {"name": "1 · Significado",
         "qfmt": front("meaning", 1, "Significado principal", "Significado"),
         "afmt": back("meaning", 1, "Significado principal", "Significado", m_answer, m_sections)},
        {"name": "2 · Lectura",
         "qfmt": front("reading", 1, "Lectura objetivo",
                       'Lectura <span class="kz-tag kz-rtype">…</span>'),
         "afmt": back("reading", 1, "Lectura objetivo", 'Lectura', r_answer("Lectura objetivo", "Audio lectura"),
                      r_sections("Mnemotecnia de lectura", "Ejemplos de vocabulario"))},
        {"name": "3 · Segunda lectura",
         "qfmt": "{{#Lectura objetivo 2}}" + front("reading", 2, "Lectura objetivo 2", 'Lectura <span class="kz-tag kz-rtype">…</span>') + "{{/Lectura objetivo 2}}",
         "afmt": back("reading", 2, "Lectura objetivo 2", 'Lectura', r_answer("Lectura objetivo 2", "Audio lectura 2"),
                      r_sections("Mnemotecnia de lectura 2", "Ejemplos de vocabulario 2"))},
    ]


def comp_templates():
    front = ('<div id="kz" class="kz kz-comp kz-front kz-meaning" data-card="meaning" data-slot="1" data-key="{{ID}}-c">'
             f'{HERO_COMP}<div class="kz-prompt">Nombre del componente</div>'
             '<div class="kz-input">{{type:Nombre}}</div><div id="kz-msg" class="kz-msg" aria-live="polite"></div>'
             f'{DATA_COMP}</div>{script("front")}')
    back = ('<div id="kz" class="kz kz-comp kz-back kz-meaning" data-card="meaning" data-slot="1" data-key="{{ID}}-c">'
            f'{HERO_COMP}<div class="kz-prompt">Nombre del componente</div>'
            '<div class="kz-typeans">{{type:Nombre}}</div><div id="kz-result" class="kz-result" aria-live="polite"></div>'
            '<div class="kz-answer"><div class="kz-main">{{Nombre}}</div>'
            '{{#Descripción}}<div class="kz-sub">{{Descripción}}</div>{{/Descripción}}'
            '{{#Sinónimos personales}}<div class="kz-sub">Tus sinónimos: {{Sinónimos personales}}</div>{{/Sinónimos personales}}</div>'
            '<div id="kz-grade" class="kz-grade"></div><div class="kz-sections">'
            + section("c-mnemo", "Mnemotecnia", '<div class="kz-mnemo">{{Mnemotecnia}}</div>', cond="Mnemotecnia")
            + section("c-used", "Aparece en", "{{Aparece en}}", cond="Aparece en")
            + more("c-more", "notas y fuentes",
                   sub("Mis notas", "{{Notas personales}}", cond="Notas personales")
                   + sub("Fuentes", '<p class="kz-small">{{Fuentes}} · {{Licencia}}</p>'))
            + f'</div>{DATA_COMP}</div>{script("back")}')
    return [{"name": "Componente · Nombre", "qfmt": front, "afmt": back}]


# ---------------------------------------------------------------- Principal

def stable_guid(id_: str) -> str:
    return genanki.guid_for(GUID_NS, id_)


def main() -> int:
    src, vocab, cur, rad = load()
    items = build_items(src, vocab, cur, rad)
    ambig = collisions(items)
    order = order_items(items)
    # Componentes usados por cada uno
    users: dict[str, list[str]] = {}
    for k, it in items.items():
        if it["tipo"] == "kanji":
            for c in it["cur"].get("componentes") or []:
                users.setdefault(c, []).append(k)
    for ch, it in items.items():
        if it["tipo"] == "componente" and ch not in users:
            warnings.append(f"Componente {ch} definido pero no usado")

    # Niveles: bloques de 15 kanji (los componentes van en el nivel del primer kanji que los usa)
    level_of: dict[str, int] = {}
    kanji_order = [x for x in order if items[x]["tipo"] == "kanji"]
    for i, x in enumerate(kanji_order):
        level_of[x] = i // 15 + 1
    for x in order:
        if items[x]["tipo"] == "componente":
            level_of[x] = min((level_of[u] for u in users.get(x, [])), default=1)

    # Medios
    media_dir = BUILD / "media"
    if media_dir.exists():
        shutil.rmtree(media_dir)
    media_dir.mkdir(parents=True)
    media = []
    for k, it in items.items():
        if it["tipo"] == "kanji" and kvg_svg(k):
            dst = media_dir / f"kvg-{ord(k):05x}.svg"
            shutil.copy(kvg_svg(k), dst)
            media.append(dst)
    comp_img = {}
    for ch, it in items.items():
        if it["tipo"] == "componente":
            dst = media_dir / f"kvgc-{ord(ch):05x}.svg"
            dst_n = media_dir / f"kvgc-{ord(ch):05x}-n.svg"  # trazo oscuro, para el texto
            if component_svg(ch, it["cur"]["svg_de"], dst) and component_svg(ch, it["cur"]["svg_de"], dst_n, "#1d1d1f"):
                media += [dst, dst_n]
                comp_img[ch] = dst.name
            else:
                errors.append(f"No se pudo extraer el componente {ch} del SVG de {it['cur']['svg_de']}")

    css = tpl("style.css")
    prefix = "Kanji ES Beta" if BETA else "Kanji ES"
    kanji_fields = KANJI_FIELDS + (["Trazos beta"] if BETA else [])
    kt, ct = kanji_templates(), comp_templates()
    if BETA:
        css += "\n" + tpl("beta.css")
        beta.layout(kt, tpl("beta.js"), True)
        beta.layout(ct, "", False)
    m_kanji = genanki.Model(MODEL_KANJI_ID, prefix + " · Kanji", fields=[{"name": f} for f in kanji_fields],
                            templates=kt, css=css, sort_field_index=0)
    m_comp = genanki.Model(MODEL_COMP_ID, prefix + " · Componente", fields=[{"name": f} for f in COMP_FIELDS],
                           templates=ct, css=css, sort_field_index=0)
    deck = genanki.Deck(DECK_ID, DECK_NAME, description=(
        f"Kanji en español, con respuestas escritas. {sum(1 for it in items.values() if it['tipo'] == 'kanji')} kanji y "
        f"{sum(1 for it in items.values() if it['tipo'] == 'componente')} componentes. "
        "Escribe la respuesta y pulsa Enter. On'yomi (音): lectura de origen chino, habitual en compuestos. "
        "Kun'yomi (訓): lectura japonesa, habitual sola o con okurigana. "
        "Proyecto y README: https://github.com/hectorAguero/kanji-es<br><br>"
        "Licencia: CC BY-SA 4.0 (contenido) y MIT (plantillas). Fuentes: KANJIDIC2 y JMdict (EDRDG), JmdictFurigana, "
        "KanjiVG (Ulrich Apel y colaboradores), kanji-frequency (scriptin), listas JLPT de Jonathan Waller. "
        "Audio: Kanji alive (CC BY 4.0), Tofugu / WaniKani (CC BY-SA 4.0) y VOICEVOX:冥鳴ひまり."))

    records = []
    for pos, x in enumerate(order, start=1):
        it = items[x]
        if it["tipo"] == "kanji":
            rec = kanji_record(items, x, level_of[x], ambig)
            model, fields = m_kanji, kanji_fields
            if BETA:
                rec["Trazos beta"] = beta.strokes(kvg_svg(x), it["cur"].get("componentes") or [])
            tags = ["kanji-es", f"nivel::{level_of[x]:02d}", "kanji"]
            if it["src"]["jlpt_waller"]:
                tags.append(f"jlpt::N{it['src']['jlpt_waller']}")
        else:
            rec = comp_record(items, x, level_of[x], users.get(x, []), comp_img.get(x))
            model, fields = m_comp, COMP_FIELDS
            tags = ["kanji-es", f"nivel::{level_of[x]:02d}", "componente"]
        rec["_orden"] = pos
        records.append(rec)
        note = genanki.Note(model=model, fields=[rec[f] for f in fields], guid=stable_guid(rec["ID"]), tags=tags, due=pos)
        deck.add_note(note)

    # Comprobaciones finales
    ids = [r["ID"] for r in records]
    if len(ids) != len(set(ids)):
        errors.append("IDs duplicados")
    chars = [r.get("Kanji") or r.get("Componente") for r in records]
    if len(chars) != len(set(chars)):
        errors.append("Caracteres duplicados")
    for r in records:
        if "Kanji" in r:
            for f in ("Significado principal", "Respuestas aceptadas", "Lectura objetivo", "Diagrama de trazos"):
                if not r[f]:
                    errors.append(f"{r['Kanji']}: campo vacío «{f}»")
    pos_of = {x: i for i, x in enumerate(order)}
    for k, it in items.items():
        if it["tipo"] == "kanji":
            for c in it["cur"].get("componentes") or []:
                if pos_of.get(c, 10**9) > pos_of[k]:
                    errors.append(f"Orden: {k} aparece antes que su componente {c}")
    checks.append(f"{sum(1 for r in records if 'Kanji' in r)} kanji y {sum(1 for r in records if 'Componente' in r)} componentes")
    checks.append(f"{sum(1 + (1 if r.get('Lectura objetivo 2') else 0) + 1 for r in records if 'Kanji' in r) + sum(1 for r in records if 'Componente' in r)} tarjetas")
    checks.append(f"{len(media)} archivos multimedia (+ {len(AUDIO_USED)} clips de audio)")

    if errors:
        print("ERRORES:", *errors, sep="\n  ", file=sys.stderr)
        return 1

    DIST.mkdir(exist_ok=True)
    out = (BUILD if BETA else DIST) / f"{OUT_STEM}.apkg"
    media += [AUDIO_DIR / f for f in sorted(AUDIO_USED)]
    genanki.Package(deck, media_files=[str(m) for m in media]).write_to_file(str(out))

    if BETA:
        count = sum(bool(r.get("Trazos beta", "").split("|")[0]) for r in records)
        print("OK", out, *checks, f"Color por componente en {count} kanji", sep="\n  ")
        return 0

    # Base de datos
    db = {"version": VERSION, "kanjidic2": src["meta"]["kanjidic2_version"], "orden": order, "elementos": records}
    (DIST / f"{OUT_STEM}.json").write_text(json.dumps(db, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(DIST / f"{OUT_STEM}-kanji.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["_orden"] + KANJI_FIELDS)
        w.writeheader()
        w.writerows([r for r in records if "Kanji" in r])
    with open(DIST / f"{OUT_STEM}-componentes.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["_orden"] + COMP_FIELDS)
        w.writeheader()
        w.writerows([r for r in records if "Componente" in r])

    # Plantillas exportadas (las mismas que van dentro del .apkg)
    tdir = DIST / "plantillas"
    if tdir.exists():
        shutil.rmtree(tdir)
    tdir.mkdir()
    (tdir / "estilo.css").write_text(css, encoding="utf-8")
    shutil.copy(TPL / "kanji.js", tdir / "kanji.js")
    for model in (m_kanji, m_comp):
        for t in model.templates:
            base = re.sub(r"[^a-z0-9]+", "-", strip_accents(f"{model.name} {t['name']}").lower()).strip("-")
            (tdir / f"{base}.anverso.html").write_text(t["qfmt"], encoding="utf-8")
            (tdir / f"{base}.reverso.html").write_text(t["afmt"], encoding="utf-8")

    report = {"errores": errors, "avisos": warnings, "comprobaciones": checks, "orden": order,
              "niveles": {x: level_of[x] for x in order}, "apkg_sha256": hashlib.sha256(out.read_bytes()).hexdigest()}
    (BUILD / "qa_build.json").write_text(json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8")
    print("OK", out, *checks, sep="\n  ")
    if warnings:
        print("Avisos:", *warnings, sep="\n  ")
    print("Orden:", " ".join(order))
    return 0


if __name__ == "__main__":
    sys.exit(main())
