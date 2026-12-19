"""Importa la estable y la beta en la misma colección y compara las notas y el progreso."""
from pathlib import Path
from tempfile import TemporaryDirectory

from anki.collection import Collection, ImportAnkiPackageOptions, ImportAnkiPackageRequest

ROOT = Path(__file__).resolve().parents[1]


def main():
    with TemporaryDirectory() as tmp:
        db = str(Path(tmp) / "beta.anki2")
        stable = ROOT / "dist/kanji-es.apkg"
        beta = ROOT / "build/kanji-es-beta.apkg"
        for package in (stable, beta):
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
