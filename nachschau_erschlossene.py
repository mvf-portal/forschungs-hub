# -*- coding: utf-8 -*-
r"""Legt die erschlossenen Verbindungen zur Nachschau vor.

Eine erschlossene Kante ist ueber Titel, Jahr oder Ort gerechnet. Sie
geht ohne Durchsicht in keinen Text. Dieses Skript schreibt sie so auf,
dass die Durchsicht moeglich ist: Vorhabenstitel neben Studientitel, mit
beiden Massen und beiden Links.

Das Urteil traegt die Redaktion ein, Spalte `Urteil`: ja, nein oder
unklar. Ein zweiter Lauf liest die Urteile wieder ein und schreibt sie in
die Datenbank zurueck.

  py -I nachschau_erschlossene.py              legt die Liste vor
  py -I nachschau_erschlossene.py --einlesen   traegt die Urteile ein

Die Urteile liegen in `messungen\nachschau-erschlossene.csv`. ⚠ Ein Lauf
ohne `--einlesen` ueberschreibt sie NICHT, sondern legt die Liste nur an,
wenn sie fehlt. Sonst waere die Arbeit der Durchsicht weg.
"""
from __future__ import annotations

import argparse
import csv
import datetime
import pathlib
import sqlite3
import sys

HIER = pathlib.Path(__file__).resolve().parent
DB = HIER / "db" / "forschungs-hub.sqlite"
ZIEL = HIER / "messungen" / "nachschau-erschlossene.csv"
HEUTE = datetime.date.today().isoformat()

SPALTEN = ["Urteil", "Kennzeichen", "Akronym Vorhaben", "Titel Vorhaben",
           "Status", "DRKS-ID", "Akronym Studie", "Titel Studie",
           "Jahr Studie", "Deckung", "Herkunft", "Vorhaben im Netz",
           "Studie im Netz"]


def hole(c) -> list[dict]:
    zeilen = []
    for r in c.execute("""
            select v.foerderkennzeichen, v.akronym, v.titel, v.status,
                   v.quelle_url, s.register_id, s.akronym, s.titel,
                   s.jahr, vs.mass, vs.herkunft, s.quelle_url
            from vorhaben_studie vs
            join vorhaben v on v.id = vs.vorhaben_id
            join studie s on s.id = vs.studie_id
            where vs.sicherheit = 'erschlossen'
            order by vs.mass desc"""):
        zeilen.append({
            "Urteil": "", "Kennzeichen": r[0] or "",
            "Akronym Vorhaben": r[1] or "", "Titel Vorhaben": r[2] or "",
            "Status": r[3] or "", "DRKS-ID": r[5] or "",
            "Akronym Studie": r[6] or "", "Titel Studie": r[7] or "",
            "Jahr Studie": r[8] or "",
            "Deckung": str(r[9] or "").replace(".", ","),
            "Herkunft": r[10] or "", "Vorhaben im Netz": r[4] or "",
            "Studie im Netz": r[11] or
            (f"https://drks.de/search/de/trial/{r[5]}" if r[5] else ""),
        })
    return zeilen


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--einlesen", action="store_true",
                   help="die eingetragenen Urteile in die Datenbank schreiben")
    args = p.parse_args()
    if not DB.is_file():
        raise SystemExit("Die Datenbank fehlt. Erst baue_hub.py.")
    c = sqlite3.connect(DB)
    ZIEL.parent.mkdir(parents=True, exist_ok=True)

    if args.einlesen:
        if not ZIEL.is_file():
            raise SystemExit(f"{ZIEL.name} fehlt. Erst die Liste anlegen.")
        ja = nein = unklar = offen = 0
        with open(ZIEL, encoding="utf-8-sig", newline="") as f:
            for z in csv.DictReader(f, delimiter=";"):
                urteil = (z.get("Urteil") or "").strip().lower()
                kz, drks = z.get("Kennzeichen", ""), z.get("DRKS-ID", "")
                if not (kz and drks):
                    continue
                if urteil in ("ja", "j", "x"):
                    # Von Hand geprueft, also kein Rechenergebnis mehr
                    c.execute("""
                        update vorhaben_studie set sicherheit = 'gesichert',
                          herkunft = herkunft || ', von der Redaktion
                          bestaetigt ' || ?, stand = ?
                        where vorhaben_id = (select id from vorhaben
                                             where foerderkennzeichen = ?)
                          and studie_id = (select id from studie
                                           where register_id = ?)""".replace(
                        "\n                          ", " "),
                        (HEUTE, HEUTE, kz, drks))
                    ja += 1
                elif urteil in ("nein", "n"):
                    c.execute("""
                        delete from vorhaben_studie
                        where vorhaben_id = (select id from vorhaben
                                             where foerderkennzeichen = ?)
                          and studie_id = (select id from studie
                                           where register_id = ?)""",
                        (kz, drks))
                    nein += 1
                elif urteil:
                    unklar += 1
                else:
                    offen += 1
        c.commit()
        print(f"{ja} bestaetigt, {nein} verworfen, {unklar} unklar, "
              f"{offen} noch offen")
        c.close()
        return

    if ZIEL.is_file():
        # ⚠ Die eingetragenen Urteile nicht ueberschreiben
        with open(ZIEL, encoding="utf-8-sig", newline="") as f:
            alt = list(csv.DictReader(f, delimiter=";"))
        mit = sum(1 for z in alt if (z.get("Urteil") or "").strip())
        print(f"{ZIEL.name} liegt schon vor, {len(alt)} Zeilen, "
              f"{mit} davon beurteilt. Nichts ueberschrieben.")
        print("Zum Einlesen: py -I nachschau_erschlossene.py --einlesen")
        c.close()
        return

    zeilen = hole(c)
    with open(ZIEL, "w", encoding="utf-8-sig", newline="") as f:
        schreiber = csv.DictWriter(f, delimiter=";", fieldnames=SPALTEN)
        schreiber.writeheader()
        schreiber.writerows(zeilen)
    c.close()
    print(f"{len(zeilen)} erschlossene Verbindungen zur Nachschau")
    print("Spalte Urteil fuellen mit: ja, nein oder unklar")
    print(f"-> {ZIEL}")


if __name__ == "__main__":
    main()
