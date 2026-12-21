"""Nimmt die Beitraege von Monitor Versorgungsforschung in den Hub auf.

Peter Stegmaier am 20.12.2026: "Wo kann MVF und all die in MVF
veroeffentlichten Artikel hier auftauchen?"

## Warum sie bisher fehlten

Eine Arbeit kommt in diesen Bestand, wenn sie an einer registrierten
Studie oder einem gefoerderten Vorhaben haengt. Ein MVF-Beitrag nennt
weder eine DRKS-Nummer noch ein Foerderkennzeichen, deshalb standen von
1.550 Beitraegen nur zwei im Hub, und die auch nur, weil eine Studie
sie im Register selbst angegeben hatte.

## Was dieses Skript macht

Es nimmt alle Beitraege mit DOI aus `cms-beitraege.csv` auf und sucht
drei Verbindungen:

1. das Akronym eines Innovationsfonds-Vorhabens im Titel
2. das Akronym einer registrierten Studie im Titel
3. die Titeldeckung gegen Vorhaben und Studien

Jede Verbindung traegt ihre Sicherheit und ihre Herkunft, wie jede
andere Kante auch.

Aufruf:
    py -I spiele_mvf_ein.py
"""
from __future__ import annotations

import csv
import datetime
import pathlib
import re
import sqlite3
import sys

HIER = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HIER))

DB = HIER / "db" / "forschungs-hub.sqlite"
QUELLE = HIER.parent / "mvf-sichtbarkeit" / "cms-beitraege.csv"
BLATT = "Monitor Versorgungsforschung"
HEUTE = datetime.date.today().isoformat()

MINDESTAKRONYM = 5   # kuerzere Akronyme treffen zu viel
MINDESTWOERTER = 4   # so viele unterscheidende Woerter muessen gleich sein
MINDESTDECKUNG = 0.5

LEER = {
    "der", "die", "das", "den", "dem", "des", "ein", "eine", "einer",
    "und", "oder", "von", "vom", "zur", "zum", "fuer", "für", "mit",
    "bei", "als", "auf", "aus", "im", "in", "an", "am", "ist", "sind",
    "eine", "einem", "einen", "durch", "nach", "ueber", "über", "bis",
    "the", "and", "for", "with", "from", "that", "this",
    "studie", "study", "projekt", "project", "versorgung", "patienten",
    "deutschland", "evaluation", "ergebnisse", "analyse",
}


def worte(text: str) -> set[str]:
    """Zerlegt einen Titel in unterscheidende Woerter ab vier Zeichen."""
    k = (text or "").lower()
    for alt, neu in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        k = k.replace(alt, neu)
    return {w for w in re.findall(r"[a-z0-9]+", k)
            if len(w) >= 4 and w not in LEER}


def deckung(a: set[str], b: set[str]) -> float:
    """Anteil der Woerter des kuerzeren Titels, die beide teilen."""
    if not a or not b:
        return 0.0
    return len(a & b) / min(len(a), len(b))


def main() -> None:
    if not QUELLE.is_file():
        sys.exit(f"Die Messdatei fehlt: {QUELLE}")
    c = sqlite3.connect(DB)

    # 1. Die Beitraege aufnehmen
    neu = schon = 0
    beitraege: list[tuple[int, str, str]] = []
    with QUELLE.open(encoding="utf-8-sig", newline="") as f:
        for z in csv.DictReader(f, delimiter=";"):
            doi = (z.get("DOI") or "").strip().lower()
            titel = (z.get("Titel deutsch") or "").strip()
            if not doi or not titel:
                continue
            jahr = (z.get("Jahr") or "").strip()
            vor = c.execute("select id from publikation where doi = ?",
                            (doi,)).fetchone()
            if vor:
                pid = vor[0]
                schon += 1
                c.execute("update publikation set zeitschrift = ?, "
                          "stand = ? where id = ?", (BLATT, HEUTE, pid))
            else:
                cur = c.execute(
                    "insert into publikation (doi, titel, zeitschrift, "
                    "jahr, sprache, art, adresse, stand) "
                    "values (?,?,?,?,?,?,?,?)",
                    (doi, titel, BLATT,
                     int(jahr) if jahr.isdigit() else None, "de",
                     "Fachbeitrag", f"https://doi.org/{doi}", HEUTE))
                pid = cur.lastrowid
                neu += 1
            beitraege.append((pid, titel, doi))
    c.commit()
    print(f"{neu} Beiträge neu aufgenommen, {schon} waren schon da, "
          f"{len(beitraege)} insgesamt")

    # 2. Vorhaben und Studien zum Vergleich holen
    vorhaben = [(i, a, t, worte(t)) for i, a, t in c.execute(
        "select id, akronym, titel from vorhaben")]
    studien = [(i, a, t, worte(t)) for i, a, t in c.execute(
        "select id, akronym, titel from studie")]

    traefe_v = {}
    for vid, akr, _, _ in vorhaben:
        k = (akr or "").strip().lower()
        if len(k) >= MINDESTAKRONYM:
            traefe_v.setdefault(k, []).append(vid)
    traefe_s = {}
    for sid, akr, _, _ in studien:
        k = (akr or "").strip().lower()
        if len(k) >= MINDESTAKRONYM:
            traefe_s.setdefault(k, []).append(sid)

    kanten_v: dict[tuple[int, int], tuple[str, str]] = {}
    kanten_s: dict[tuple[int, int], tuple[str, str]] = {}

    for pid, titel, _ in beitraege:
        kl = titel.lower()
        tw = worte(titel)

        # Weg 1 und 2: das Akronym steht im Titel des Beitrags
        for k, ids in traefe_v.items():
            if len(ids) == 1 and re.search(r"\b" + re.escape(k) + r"\b", kl):
                kanten_v[(ids[0], pid)] = (
                    "gemeldet", "Das Akronym des Vorhabens steht im Titel")
        for k, ids in traefe_s.items():
            if len(ids) == 1 and re.search(r"\b" + re.escape(k) + r"\b", kl):
                kanten_s[(ids[0], pid)] = (
                    "gemeldet", "Das Akronym der Studie steht im Titel")

        # Weg 3: die Titel decken sich
        if len(tw) >= MINDESTWOERTER:
            for vid, _, _, vw in vorhaben:
                if (vid, pid) in kanten_v or len(vw) < MINDESTWOERTER:
                    continue
                if (len(tw & vw) >= MINDESTWOERTER
                        and deckung(tw, vw) >= MINDESTDECKUNG):
                    kanten_v[(vid, pid)] = (
                        "erschlossen", "Die Titel decken sich weitgehend")

    for (vid, pid), (sicher, herkunft) in kanten_v.items():
        c.execute(
            "insert into vorhaben_publikation (vorhaben_id, publikation_id, "
            "sicherheit, herkunft, stand) values (?,?,?,?,?) "
            "on conflict do nothing",
            (vid, pid, sicher, herkunft, HEUTE))
    for (sid, pid), (sicher, herkunft) in kanten_s.items():
        c.execute(
            "insert into studie_publikation (studie_id, publikation_id, "
            "art, sicherheit, herkunft, stand) values (?,?,?,?,?,?) "
            "on conflict do nothing",
            (sid, pid, "Fachbeitrag", sicher, herkunft, HEUTE))
    c.commit()

    print(f"{len(kanten_v)} Verbindungen zu Vorhaben, "
          f"{len(kanten_s)} zu Studien")
    ohne = c.execute(
        "select count(*) from publikation p where p.zeitschrift = ? "
        "and not exists (select 1 from studie_publikation sp "
        "                  where sp.publikation_id = p.id) "
        "and not exists (select 1 from vorhaben_publikation vp "
        "                  where vp.publikation_id = p.id)",
        (BLATT,)).fetchone()[0]
    print(f"{ohne} Beiträge stehen ohne Verbindung im Bestand")


if __name__ == "__main__":
    main()
