# -*- coding: utf-8 -*-
r"""Baut die Bruecke, die es sonst nirgends gibt: Vorhaben zu Studie.

## Der Befund, aus dem das Skript entstand

Gemessen am 21.12.2026: Keines der 861 Innovationsfonds-Vorhaben nennt
eine DRKS-Nummer, und keine der 22.443 DRKS-Studien nennt ein
Foerderkennzeichen. Der Gemeinsame Bundesausschuss weiss darum nicht,
welche seiner gefoerderten Vorhaben registriert sind, und das BfArM nicht,
welche seiner Studien gefoerdert werden.

Diese Verbindung kann nur rechnen, wer beide Bestaende hat.

## Drei Wege, drei Sicherheiten

**Erstens, ueber die gemeinsame Publikation.** Das Vorhaben nennt eine
DOI in den Foerdermetadaten, die Studie nennt dieselbe DOI im Register.
Dann gehoeren beide zusammen. Beide Seiten sind unabhaengig voneinander
gesichert, die Verbindung ist es damit auch. Sie heisst `gesichert`.

**Zweitens, ueber das Akronym.** Beide Seiten fuehren Akronyme, und ein
Akronym wie TeamBaby oder RubiN ist in der Praxis eindeutig. Verlangt
werden mindestens fuenf Zeichen, denn AOK oder DMP traefe zu viel. Dazu
muss das Jahresfenster passen. Sie heisst `gemeldet`.

**Drittens, ueber den Titel.** Dasselbe Verfahren wie in
`..\dienstleister-gesundheit\gleiche_arbeiten_ab.py`, mit beiden Massen
und beiden Schranken. Sie heisst `erschlossen` und gehoert ohne Nachschau
in keinen Text.

## Was es nicht kann

Ein Vorhaben ohne Publikation und ohne Akronym bleibt unverbunden, auch
wenn eine Studie dazu im Register steht. Die einzige saubere Loesung
waere, dass beide Register die Nummer der anderen Seite fuehren. Genau
das ist der Vorschlag an den G-BA und das BfArM.

  py -I verbinde_vorhaben_studien.py
"""
from __future__ import annotations

import collections
import datetime
import pathlib
import re
import sqlite3
import sys

HIER = pathlib.Path(__file__).resolve().parent
DB = HIER / "db" / "forschungs-hub.sqlite"
HEUTE = datetime.date.today().isoformat()

MINDESTAKRONYM = 5     # kuerzere Akronyme treffen zu viel
MINDESTWOERTER = 4     # so viele unterscheidende Woerter muessen gleich sein
MINDESTJACCARD = 0.25  # darunter ist der Titel zu allgemein
MINDESTDECKUNG = 0.55
NACHSICHT = 2          # Jahre, die eine Studie vom Vorhaben abweichen darf
HAEUFIG = 300          # ab so vielen Studientiteln ist ein Wort unbrauchbar

FUELL = {
    "eine", "einer", "eines", "einem", "einen", "oder", "und", "der", "die",
    "das", "den", "dem", "des", "bei", "mit", "von", "fuer", "ueber",
    "unter", "nach", "zur", "zum", "durch", "gegen", "ohne", "sowie",
    "studie", "studien", "study", "trial", "randomisierte",
    "randomisierten", "randomized", "kontrollierte", "kontrollierten",
    "controlled", "klinische", "klinischen", "clinical", "untersuchung",
    "evaluation", "projekt", "projektes", "patienten", "patientinnen",
    "patients", "deutschland", "german", "germany", "versorgung",
    "behandlung", "therapie", "treatment", "wirksamkeit", "effectiveness",
    "efficacy", "vergleich", "comparison", "entwicklung", "development",
    "verbesserung", "improvement", "einfluss", "effekt", "effects",
    "multizentrische", "prospektive", "prospective", "pilotstudie",
    "machbarkeitsstudie", "teilprojekt", "verbundprojekt",
}


def woerter(titel: str) -> frozenset[str]:
    klein = titel.lower()
    for a, b in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        klein = klein.replace(a, b)
    klein = re.sub(r"&#?\w+;", " ", klein)
    klein = re.sub(r"[^a-z0-9]+", " ", klein)
    return frozenset(w for w in klein.split()
                     if len(w) >= 4 and w not in FUELL)


def akronym_putz(wert: str | None) -> str:
    if not wert:
        return ""
    roh = re.sub(r"[^A-Za-z0-9]", "", str(wert)).upper()
    return roh if len(roh) >= MINDESTAKRONYM else ""


def jahr_aus(wert) -> int | None:
    treffer = re.search(r"(19|20)\d\d", str(wert or ""))
    return int(treffer.group(0)) if treffer else None


def merke(c, vid, sid, sicherheit, mass, herkunft, schon) -> int:
    """Eine staerkere Verbindung ueberschreibt eine schwaechere."""
    rang = {"gesichert": 3, "gemeldet": 2, "erschlossen": 1}
    paar = (vid, sid)
    if paar in schon and rang[schon[paar]] >= rang[sicherheit]:
        return 0
    c.execute(
        "insert into vorhaben_studie (vorhaben_id, studie_id, sicherheit, "
        "mass, herkunft, stand) values (?,?,?,?,?,?) "
        "on conflict(vorhaben_id, studie_id) do update set "
        "sicherheit = excluded.sicherheit, mass = excluded.mass, "
        "herkunft = excluded.herkunft, stand = excluded.stand",
        (vid, sid, sicherheit, mass, herkunft, HEUTE))
    neu = 0 if paar in schon else 1
    schon[paar] = sicherheit
    return neu


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if not DB.is_file():
        raise SystemExit("Die Datenbank fehlt. Erst baue_hub.py laufen lassen.")
    c = sqlite3.connect(DB)
    c.execute("insert into lauf (skript, begonnen) values (?,?)",
              ("verbinde_vorhaben_studien.py",
               datetime.datetime.now().isoformat(" ", "seconds")))
    schon = {(r[0], r[1]): r[2] for r in c.execute(
        "select vorhaben_id, studie_id, sicherheit from vorhaben_studie")}

    # ---- Erstens: ueber die gemeinsame Publikation
    neu = 0
    for vid, sid, zahl in c.execute(
            "select vp.vorhaben_id, sp.studie_id, count(*) "
            "from vorhaben_publikation vp "
            "join studie_publikation sp "
            "  on sp.publikation_id = vp.publikation_id "
            "group by vp.vorhaben_id, sp.studie_id").fetchall():
        neu += merke(c, vid, sid, "gesichert", None,
                     f"{zahl} gemeinsame Publikation(en), beidseitig belegt",
                     schon)
    c.commit()
    print(f"ueber die gemeinsame Publikation: {neu}")

    # ---- Zweitens: ueber das Akronym
    nach_akronym = collections.defaultdict(list)
    for sid, akr, jahr in c.execute(
            "select id, akronym, jahr from studie where akronym is not null "
            "and akronym != ''"):
        schluessel = akronym_putz(akr)
        if schluessel:
            nach_akronym[schluessel].append((sid, jahr))
    neu = 0
    mehrdeutig = 0
    for vid, akr, start in c.execute(
            "select id, akronym, start_ym from vorhaben "
            "where akronym is not null and akronym != ''"):
        schluessel = akronym_putz(akr)
        if not schluessel or schluessel not in nach_akronym:
            continue
        vjahr = jahr_aus(start)
        passend = [(sid, sjahr) for sid, sjahr in nach_akronym[schluessel]
                   if not (vjahr and sjahr)
                   or abs(sjahr - vjahr) <= NACHSICHT + 2]
        if len(passend) > 3:
            # Ein Akronym, das auf mehr als drei Studien passt, ist keins
            mehrdeutig += 1
            continue
        for sid, _ in passend:
            neu += merke(c, vid, sid, "gemeldet", None,
                         f"gleiches Akronym {schluessel}, Jahresfenster passt",
                         schon)
    c.commit()
    print(f"ueber das Akronym: {neu}, {mehrdeutig} Akronyme verworfen")

    # ---- Drittens: ueber den Titel
    studien = [(r[0], r[1], r[2]) for r in c.execute(
        "select id, titel, jahr from studie")]
    index = collections.defaultdict(set)
    mengen = {}
    for sid, titel, jahr in studien:
        menge = woerter(titel or "")
        mengen[sid] = (menge, jahr)
        for w in menge:
            index[w].add(sid)
    unbrauchbar = {w for w, s in index.items() if len(s) > HAEUFIG}
    print(f"  {len(unbrauchbar)} Woerter als zu haeufig verworfen")

    neu = 0
    for vid, titel, start in c.execute(
            "select id, titel, start_ym from vorhaben"):
        menge = woerter(titel or "") - unbrauchbar
        if len(menge) < MINDESTWOERTER:
            continue
        vjahr = jahr_aus(start)
        zaehler = collections.Counter()
        for w in menge:
            for sid in index.get(w, ()):
                zaehler[sid] += 1
        for sid, gemeinsam in zaehler.items():
            if gemeinsam < MINDESTWOERTER:
                continue
            smenge, sjahr = mengen[sid]
            smenge = smenge - unbrauchbar
            if not smenge:
                continue
            if vjahr and sjahr and abs(sjahr - vjahr) > NACHSICHT + 3:
                continue
            mass = gemeinsam / len(menge | smenge)
            deckung = gemeinsam / min(len(menge), len(smenge))
            if mass < MINDESTJACCARD:
                continue
            if max(mass, deckung) < MINDESTDECKUNG:
                continue
            neu += merke(c, vid, sid, "erschlossen", round(deckung, 3),
                         f"Titel: {gemeinsam} gemeinsame Woerter, "
                         f"Jaccard {mass:.2f}, Deckung {deckung:.2f}",
                         schon)
    c.execute("update lauf set beendet = ? where id = (select max(id) from lauf)",
              (datetime.datetime.now().isoformat(" ", "seconds"),))
    c.commit()
    print(f"ueber den Titel: {neu}")

    print("\nStand der Bruecke Vorhaben zu Studie:")
    for sicherheit, zahl in c.execute(
            "select sicherheit, count(*) from vorhaben_studie "
            "group by sicherheit order by 2 desc"):
        print(f"  {sicherheit:<14} {zahl:>6}")
    vorhaben = c.execute("select count(distinct vorhaben_id) "
                         "from vorhaben_studie").fetchone()[0]
    studien_n = c.execute("select count(distinct studie_id) "
                          "from vorhaben_studie").fetchone()[0]
    gesamt = c.execute("select count(*) from vorhaben").fetchone()[0]
    print(f"\n{vorhaben} von {gesamt} Vorhaben haben jetzt mindestens eine "
          f"Studie, {studien_n} Studien sind betroffen")
    c.close()


if __name__ == "__main__":
    main()
