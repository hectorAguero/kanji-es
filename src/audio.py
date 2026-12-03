"""
Audio de las palabras de ejemplo.

Para cada palabra de ejemplo del mazo (palabra + lectura) busca una grabación humana con acento
estándar y, si no hay, la sintetiza con VOICEVOX:

  1. Kanji alive (CC BY 4.0): palabras de ejemplo de 1.235 kanji, voces nativas.
  2. WaniKani / Tofugu (CC BY-SA 4.0): solo la voz masculina de Tokio. La femenina tiene acento
     de Kansai según el README del repositorio; se separan por la frecuencia fundamental (< 170 Hz).
  3. VOICEVOX (motor local en http://127.0.0.1:50021), para lo que falte.

Todos los clips se recortan, se normalizan en volumen y se codifican en MP3 mono (22,05 kHz, 40 kbps).
Salida: build/audio/au-<hash>.mp3 y build/audio/manifest.json {"palabra|lectura": {"archivo", "fuente"}}.
Es incremental: no rehace los clips que ya existen.

Uso:
  python src/audio.py                       # solo grabaciones humanas
  python src/audio.py --voicevox 13         # además, sintetiza lo que falte con el estilo 13 de VOICEVOX
"""
from __future__ import annotations

import csv
import hashlib
import json
import re
import subprocess
import sys
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
AUD = ROOT / "sources" / "audio"
KA_DIR = AUD / "ka" / "audio-mp3"
KA_CSV = AUD / "ka_data.csv"
WK_DIR = AUD / "wanikani"
WK_F0 = AUD / "wk_f0.json"
OUT = ROOT / "build" / "audio"
MANIFEST = OUT / "manifest.json"
VV = "http://127.0.0.1:50021"
MALE_MAX_HZ = 170
FILTER = ("silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
          "silenceremove=start_periods=1:start_threshold=-45dB,areverse,"
          "adelay=60,apad=pad_dur=0.12,loudnorm=I=-18:TP=-2:LRA=11")


def hira(s: str) -> str:
    return "".join(chr(ord(c) - 0x60) if "ァ" <= c <= "ヶ" else c for c in s)


def kata(s: str) -> str:
    return "".join(chr(ord(c) + 0x60) if "ぁ" <= c <= "ゖ" else c for c in s)


def clip_name(word: str, reading: str) -> str:
    return "au-" + hashlib.sha1(f"{word}|{reading}".encode()).hexdigest()[:12] + ".mp3"


def deck_words() -> list[tuple[str, str]]:
    cur = dict(yaml.safe_load((ROOT / "data/curado/prototipo.yaml").read_text(encoding="utf-8"))["kanji"])
    for f in sorted((ROOT / "data/curado/kanji").glob("*.yaml")):
        for k, c in (yaml.safe_load(f.read_text(encoding="utf-8")) or {}).items():
            cur.setdefault(k, c)
    seen, out = set(), []
    for c in cur.values():
        for f in ("ejemplos", "ejemplos2"):
            for e in c.get(f) or []:
                if isinstance(e, list) and len(e) == 3 and (e[0], hira(e[1])) not in seen:
                    seen.add((e[0], hira(e[1])))
                    out.append((e[0], hira(e[1])))
    return out


def kanji_alive() -> dict[tuple[str, str], Path]:
    idx = {}
    for row in csv.DictReader(KA_CSV.open(encoding="utf-8")):
        for i, (w, _en) in enumerate(json.loads(row["examples"])):
            m = re.match(r"(.+)（(.+)）", w)
            p = KA_DIR / f"{row['kname']}_06_{chr(97 + i)}.mp3"
            if m and p.exists():
                idx.setdefault((m[1], hira(m[2])), p)
    return idx


def wanikani_male() -> dict[tuple[str, str], Path]:
    f0 = json.loads(WK_F0.read_text(encoding="utf-8"))
    idx = {}
    for name, hz in f0.items():
        m = re.match(r"〜?(.+)【(.+)】\.mp3$", name)
        if m and hz and hz < MALE_MAX_HZ:
            idx[(m[1], hira(m[2]))] = WK_DIR / name
    return idx


def encode(src: Path | None, dst: Path, data: bytes | None = None) -> bool:
    cmd = ["ffmpeg", "-v", "error", "-y", "-i", "-" if data else str(src), "-af", FILTER,
           "-ac", "1", "-ar", "22050", "-codec:a", "libmp3lame", "-b:a", "40k", "-map_metadata", "-1", str(dst)]
    r = subprocess.run(cmd, input=data, capture_output=True)
    return r.returncode == 0 and dst.exists() and dst.stat().st_size > 500


def vv_post(path: str, params: dict, body: bytes | None = None, ctype: str = "application/json") -> bytes:
    req = urllib.request.Request(f"{VV}{path}?{urllib.parse.urlencode(params)}", data=body or b"", method="POST",
                                 headers={"Content-Type": ctype})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read()


def vv_speakers() -> list:
    with urllib.request.urlopen(f"{VV}/speakers", timeout=10) as r:
        return json.loads(r.read())


O_ROW = set("おこごそぞとどのほぼぽもよょろを")
E_ROW = set("えけげせぜてでねへべぺめれ")


def pron(r: str) -> str:
    """Forma pronunciada, como la escribe VOICEVOX: おう→おお, えい→ええ, ー→vocal anterior."""
    out = []
    for ch in hira(r):
        prev = out[-1] if out else ""
        if ch == "う" and prev in O_ROW:
            ch = "お"
        elif ch == "い" and prev in E_ROW:
            ch = "え"
        out.append(ch)
    return "".join(out).replace("ー", "")


def vv_clip(word: str, reading: str, style: int) -> tuple[bytes, str]:
    """Sintetiza con la palabra escrita (mejor acento); si VOICEVOX la leería distinto, usa la lectura en kana."""
    q = json.loads(vv_post("/audio_query", {"text": word.replace("𠮟", "叱"), "speaker": style}))
    said = hira("".join(m["text"] for ph in q["accent_phrases"] for m in ph["moras"]))
    how = "escrita"
    if pron(said) != pron(reading):
        q = json.loads(vv_post("/audio_query", {"text": kata(reading), "speaker": style}))
        how = "kana"
    q.update(speedScale=0.95, prePhonemeLength=0.1, postPhonemeLength=0.1, outputSamplingRate=24000)
    return vv_post("/synthesis", {"speaker": style}, json.dumps(q).encode()), how


def main() -> int:
    style = int(sys.argv[sys.argv.index("--voicevox") + 1]) if "--voicevox" in sys.argv else None
    OUT.mkdir(parents=True, exist_ok=True)
    manifest = json.loads(MANIFEST.read_text(encoding="utf-8")) if MANIFEST.exists() else {}
    words = deck_words()
    ka, wk = kanji_alive(), wanikani_male()
    jobs, missing = [], []
    for w, r in words:
        key, dst = f"{w}|{r}", OUT / clip_name(w, r)
        old = manifest.get(key)
        if old and (OUT / old["archivo"]).exists() and not (old["fuente"].startswith("VOICEVOX") and ((w, r) in ka or (w, r) in wk)):
            continue
        src = ka.get((w, r)) or ka.get((w + "する", r + "する")) or wk.get((w, r))
        if src:
            fuente = "Kanji alive (CC BY 4.0)" if src.is_relative_to(KA_DIR) else "WaniKani / Tofugu (CC BY-SA 4.0)"
            jobs.append((key, src, dst, fuente))
        else:
            missing.append((key, w, r, dst))

    def run(job):
        key, src, dst, fuente = job
        return key, dst.name, fuente, encode(src, dst)
    with ThreadPoolExecutor(8) as ex:
        for key, name, fuente, ok in ex.map(run, jobs):
            if ok:
                manifest[key] = {"archivo": name, "fuente": fuente}
            else:
                print("FALLO", key, file=sys.stderr)

    if style is not None and missing:
        sp = {s["id"]: f"VOICEVOX:{p['name']}" for p in vv_speakers() for s in p["styles"]}
        credit = sp.get(style, f"VOICEVOX:{style}")

        def synth(item):
            key, w, r, dst = item
            try:
                wav, how = vv_clip(w, r, style)
                return key, dst.name, how, encode(None, dst, wav)
            except Exception as e:  # noqa: BLE001
                print("FALLO", key, e, file=sys.stderr)
                return key, dst.name, "", False
        with ThreadPoolExecutor(4) as ex:
            for n, (key, name, how, ok) in enumerate(ex.map(synth, missing), 1):
                if ok:
                    manifest[key] = {"archivo": name, "fuente": credit, "sintesis": how}
                if n % 250 == 0:
                    print(f"  VOICEVOX {n}/{len(missing)}", file=sys.stderr)
                    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=0), encoding="utf-8")
        missing = [m for m in missing if m[0] not in manifest]

    keep = {f"{w}|{r}" for w, r in words}
    manifest = {k: v for k, v in manifest.items() if k in keep}
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=0), encoding="utf-8")
    by = {}
    for v in manifest.values():
        by[v["fuente"]] = by.get(v["fuente"], 0) + 1
    print(f"{len(words)} palabras · con audio {len(manifest)} · sin audio {len(words) - len(manifest)}")
    for k, v in sorted(by.items(), key=lambda x: -x[1]):
        print(f"  {v:5d}  {k}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
