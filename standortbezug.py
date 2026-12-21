"""Verknuepft die Einrichtungen des Hubs mit den Standortprofilen der
Studienlandkarte.

Peter Stegmaier am 20.12.2026: "Die Abgrenzung Studienlandkarte zu
nationaler Forschungs-Hub muss geschaerft werden" und "Die Inhalte
ueberschneiden sich, bei Standorten, Instituten etc."

Die Ueberschneidung ist gemessen und sie ist keine Doppelarbeit,
sondern eine Lieferkette: die 2.564 geprueften Einrichtungen der
Landkarte sind genau die 2.563 Eintraege, deren Gattung im Hub belegt
ist. Der Hub rechnet 18.047 weitere hinzu, die Landkarte haelt dafuer
63 Standortprofile mit Koordinaten und 5.355 Forschende.

Dieses Skript schreibt die Bruecke: zu jeder Einrichtung des Hubs, die
ein Standortprofil hat, die Adresse des Profils.

Aufruf:
  py -I standortbezug.py

Ausgabe: messungen\standortbezug.json
"""
import json
import pathlib

HIER = pathlib.Path(__file__).resolve().parent
LANDKARTE = HIER.parent / "vf-landkarte" / "daten" / "standorte.json"
ZIEL = HIER / "messungen" / "standortbezug.json"
ADRESSE = "https://studien.m-vf.de/standort/"


def schluessel(name: str) -> str:
    return (name or "").strip().lower()


def main() -> None:
    if not LANDKARTE.is_file():
        print(f"Nicht da: {LANDKARTE}")
        return
    d = json.loads(LANDKARTE.read_text(encoding="utf-8"))
    nach_name, nach_ror = {}, {}
    for s in d["standorte"]:
        ziel = {"adresse": ADRESSE + s["datei"], "ort": s.get("ort", ""),
                "studien": s.get("studien", 0)}
        nach_name[schluessel(s["name"])] = ziel
        if s.get("ror"):
            nach_ror[s["ror"]] = ziel
    ZIEL.parent.mkdir(exist_ok=True)
    ZIEL.write_text(json.dumps(
        {"stand": d["stand"], "quelle": "Studienlandkarte, studien.m-vf.de",
         "nach_name": nach_name, "nach_ror": nach_ror},
        ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
    print(f"{len(nach_name)} Standortprofile, davon {len(nach_ror)} mit ROR")
    print(f"-> {ZIEL}")


if __name__ == "__main__":
    main()
