"""Importa la estable y la beta en la misma colección y compara las notas y el progreso."""
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from anki.collection import Collection, ImportAnkiPackageOptions, ImportAnkiPackageRequest

ROOT = Path(__file__).resolve().parents[1]


def main():
    with TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "beta.anki2")
        stable = ROOT / "dist/kanji-es.apkg"
        beta = ROOT / "build/kanji-es-beta.apkg"
        previous = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else None
        packages = [stable, previous, beta] if previous else [stable, beta]
        for package in packages:
            col = Collection(db)
            try:
                col.import_anki_package(ImportAnkiPackageRequest(
                    package_path=str(package), options=ImportAnkiPackageOptions(with_scheduling=False)))
                if package == stable:
                    ids = set(col.find_cards(""))
                    assert len(ids) == 5131
                    card = col.get_card(min(ids))
                    card.reps = 17
                    col.update_card(card)
                    sample = card.id
                    original = {n["ID"]: n.fields for n in map(col.get_note, col.find_notes(""))}
                    assert len(original) == 2495
                else:
                    assert set(col.find_cards('deck:"Kanji ES"')) == ids
                    assert col.get_card(sample).reps == 17
                    new = set(col.find_cards('deck:"Kanji ES Beta"'))
                    assert len(new) == 5131 and not ids.intersection(new)
                    assert len(col.find_notes("")) == 4990
                    if package == previous:
                        beta_ids = new
                        beta_notes = set(col.find_notes('deck:"Kanji ES Beta"'))
                        control = col.get_card(min(new))
                        control.reps = 12
                        col.update_card(control)
                        control_id = control.id
                    elif previous:
                        assert new == beta_ids and col.get_card(control_id).reps == 12
                        assert beta_notes == set(col.find_notes('deck:"Kanji ES Beta"'))
                    if package == beta:
                        sample_id = col.find_notes('deck:"Kanji ES Beta" Kanji:語')[0]
                        meaning = next(c for c in col.get_note(sample_id).cards() if c.ord == 0)
                        assert 'class="kb-data" data-s="' in meaning.question()
                        col.set_browser_card_columns(["question", "answer"])
                        cells = [text for text, _, _ in col.browser_row_for_id(meaning.id)[0]]
                        assert all("12|1M" not in cell for cell in cells), cells
                        assert 'Fonético:' in meaning.answer().split('<details')[0]
                        nt = meaning.note_type()
                        assert '.kz-c.kb-c1 .kz-cimg' in nt['css']
                        assert nt['tmpls'][2]['qfmt'].endswith('{{/Lectura objetivo 2}}')
                    for name in ("Kanji ES", "Kanji ES Beta"):
                        notes = col.find_notes(f'deck:"{name}"')
                        assert len(notes) == 2495
                        for nid in notes:
                            n = col.get_note(nid)
                            fields = original[n["ID"]]
                            assert n.fields[:len(fields)] == fields, n["ID"]
                    assert not col.media.check().missing
                    print("OK · 2 mazos independientes, 10.262 tarjetas, mismos datos y progreso estable intacto")
            finally:
                col.close()


if __name__ == "__main__":
    main()
