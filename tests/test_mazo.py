"""Importa el .apkg en una colección nueva con la biblioteca oficial de Anki y comprueba el resultado.

También genera build/sim/index.html: un simulador del revisor de Anki para probar las tarjetas en
un navegador (misma inserción de la caja de respuesta y del formato de comparación que Anki).
Uso:  python tests/test_mazo.py
"""
from __future__ import annotations

import html
import json
import re
import sys
import tempfile
from pathlib import Path

from anki.collection import Collection, ImportAnkiPackageOptions, ImportAnkiPackageRequest

ROOT = Path(__file__).resolve().parents[1]
APKG = ROOT / "dist" / (sys.argv[1] if len(sys.argv) > 1 else "kanji-es-prototipo.apkg")
BETA = APKG.name.endswith("-beta.apkg")
PROTO = "prototipo" in APKG.name
PREFIX = "Kanji ES Beta" if BETA else "Kanji ES"
TYPE_PAT = re.compile(r"\[\[type:(.+?)\]\]")
INPUT_HTML = ('<center><input type=text id=typeans onkeypress="_typeAnsPress();" '
              'style="font-family: \'Arial\'; font-size: 20px;"></center>')

fails: list[str] = []


def check(cond: bool, msg: str) -> None:
    if not cond:
        fails.append(msg)


def visible_text(h: str) -> str:
    h = re.sub(r"<script.*?</script>", " ", h, flags=re.S)
    h = re.sub(r'<div class="kz-data".*?</div>\s*</div>', " ", h, flags=re.S)
    h = re.sub(r"<style.*?</style>", " ", h, flags=re.S)
    return html.unescape(re.sub(r"<[^>]+>", " ", h))


def main() -> int:
    tmp = Path(tempfile.mkdtemp())
    col = Collection(str(tmp / "prueba.anki2"))
    req = ImportAnkiPackageRequest(package_path=str(APKG), options=ImportAnkiPackageOptions(with_scheduling=False))
    col.import_anki_package(req)

    nids = col.find_notes("")
    cids = col.find_cards("")
    print(f"Importado: {len(nids)} notas, {len(cids)} tarjetas")
    if PROTO:
        check(len(nids) == 36, f"se esperaban 36 notas, hay {len(nids)}")
        check(len(cids) == 81, f"se esperaban 81 tarjetas, hay {len(cids)}")
    names = sorted(m["name"] for m in col.models.all())
    check(PREFIX + " · Kanji" in names and PREFIX + " · Componente" in names, f"tipos de nota: {names}")
    check(any(d.name == PREFIX + "::Jōyō" for d in col.decks.all_names_and_ids()), f"falta el mazo {PREFIX}::Jōyō")

    media_dir = Path(col.media.dir())
    referenced = set()
    sim_cards = []
    # El simulador ya incluye esta hoja en <head>. Repetirla en 10.262 caras
    # supera el límite de longitud de un script en Chrome con el mazo completo.
    css = col.models.by_name(PREFIX + " · Kanji")["css"]
    shared_style = f"<style>{css}</style>"
    # Orden de estudio = orden de las tarjetas nuevas
    cards = sorted((col.get_card(c) for c in cids), key=lambda c: (c.due, c.ord))
    for card in cards:
        note = card.note()
        q = card.question()
        a = card.answer()
        for h, side in ((q, "anverso"), (a, "reverso")):
            check("{{" not in visible_text(h), f"{note.fields[0]} {card.template()['name']}: marcador sin resolver en {side}")
            for src in re.findall(r'src="([^"]+)"', h):
                referenced.add(src)
                check((media_dir / src).exists(), f"falta el archivo multimedia {src}")
        m = TYPE_PAT.search(q)
        check(m is not None, f"{note.fields[0]} {card.template()['name']}: falta la caja de respuesta")
        field = m.group(1) if m else ""
        expected = note[field] if field in note else ""
        # El anverso no debe mostrar la respuesta (pistas involuntarias)
        vis = visible_text(TYPE_PAT.sub("", q))
        for leak in [note[f] for f in ("Significado principal", "Lectura objetivo", "Lectura objetivo 2", "Nombre") if f in note]:
            if leak:
                check(leak not in vis, f"{note.fields[0]} {card.template()['name']}: el anverso muestra «{leak}»")
        sim_cards.append({
            "label": f"{note.fields[0]} · {card.template()['name']}",
            "q": TYPE_PAT.sub(INPUT_HTML, q.removeprefix(shared_style)),
            "a": a.removeprefix(shared_style),
            "expected": expected,
            "due": card.due,
        })
    # Tarjeta de otro mazo con respuesta escrita: el JS de Kanji ES no debe interferir con ella.
    sim_cards.append({"label": "Otro mazo · Escribir", "q": "<p>Capital de Francia</p>" + INPUT_HTML,
                      "a": "<p>Capital de Francia</p>[[type:Respuesta]]", "expected": "París", "due": 10**6})
    # 30 diagramas de trazos + 6 componentes + 6 versiones oscuras de componentes no kanji para la lista de componentes
    images = {f for f in referenced if not f.startswith("au-")}
    if PROTO:
        check(len(images) == 42, f"se esperaban 42 imágenes referenciadas, hay {len(images)}")
    on_disk = {f.name for f in Path(col.media.dir()).iterdir()}
    check(referenced <= on_disk, f"referencias sin archivo: {sorted(referenced - on_disk)[:5]}")
    check(all(c.due > 0 for c in cards), "hay tarjetas sin posición de estudio")

    # Primera tarjeta en el orden de estudio debe ser de un elemento sin dependencias
    first = cards[0].note().fields[0]
    print("Primeras tarjetas:", " ".join(f"{c.note().fields[0]}{c.ord + 1}" for c in cards[:12]))

    sim_dir = ROOT / "build" / "sim"
    sim_dir.mkdir(parents=True, exist_ok=True)
    for f in media_dir.iterdir():
        (sim_dir / f.name).write_bytes(f.read_bytes())
    page = (ROOT / "tests" / "simulador.html").read_text(encoding="utf-8")
    page = page.replace("/*CSS*/", css).replace("/*CARDS*/", json.dumps(sim_cards, ensure_ascii=False).replace("</", "<\\/"))
    (sim_dir / "index.html").write_text(page, encoding="utf-8")
    # Audio: nada suena en el anverso; Anki reconoce como usados todos los clips (también los de ▶).
    mc = col.media.check()
    unused_au = [f for f in mc.unused if f.startswith("au-")]
    check(not unused_au, f"Anki considera sin usar {len(unused_au)} clips de audio (p. ej. {unused_au[:3]})")
    check(not list(mc.missing), f"faltan archivos multimedia: {list(mc.missing)[:5]}")
    auto = 0
    for card in cards:
        check(not card.question_av_tags(), f"el anverso de {card.note().fields[0]} ({card.ord + 1}) reproduce audio")
        if card.ord in (1, 2) and card.answer_av_tags():
            auto += 1
    check(auto == (45 if PROTO else 2636), f"cantidad inesperada de tarjetas con audio: {auto}")
    print(f"Tarjetas de lectura con audio automático en el reverso: {auto}")
    # El navegador de tarjetas de Anki no debe mostrar el JSON ni la lista de palabras de validación.
    col.set_browser_card_columns(["question", "answer"])
    for sample_k in ("人", "語"):
        sample_nids = col.find_notes(f"Kanji:{sample_k}")
        if sample_nids:
            for c in col.get_note(sample_nids[0]).cards():
                q_cell, a_cell = [t for t, _, _ in col.browser_row_for_id(c.id)[0]]
                check(all('"types":' not in cell and '"w":' not in cell and 'ものがたり' not in cell for cell in (q_cell, a_cell))
                      and 'にほんご' not in q_cell,
                      f"{sample_k} ({c.ord + 1}): el navegador muestra Datos de validación")
    col.close()

    if fails:
        print("FALLOS:", *fails, sep="\n  ")
        return 1
    print("OK: importación, plantillas, multimedia y ausencia de pistas en el anverso. Primer elemento:", first)
    print("Simulador:", sim_dir / "index.html")
    return 0


if __name__ == "__main__":
    sys.exit(main())
