"""Erschliesst die Gattung einer Einrichtung aus ihrem Namen.

Peter Stegmaier am 20.12.2026: "Zudem filtern nach Gattung, Uni,
Arztnetz, Klinik etc."

## Warum das noetig ist

Die Organisationslandkarte nennt bei 2.563 der 20.611 Einrichtungen
eine Art. Bei den uebrigen 18.048 steht nichts, weil sie aus dem
Studienregister und aus Publikationsadressen stammen, und dort gibt es
kein solches Feld. Ein Filter nach Gattung waere damit bei 87 Prozent
des Bestandes leer.

## Was belegt ist und was gerechnet

Was die Landkarte sagt, gilt und wird nie ueberschrieben. Alles andere
rechnet dieses Modul aus dem Namen, und die Liste weist es als
gerechnet aus. Gemessen am 20.12.2026: 13.770 der 18.048 lassen sich so
einordnen, 4.278 bleiben offen.

## Die Reihenfolge entscheidet

"Universitaetsklinikum Koeln" traegt sowohl "universit" als auch
"klinik". Deshalb wird von der engsten Regel zur weitesten geprueft,
und die erste, die greift, gewinnt.
"""
from __future__ import annotations

import re

# Von eng nach weit. Die erste Regel, die greift, gewinnt.
MUSTER: list[tuple[str, str]] = [
    ("Universitätsklinikum",
     r"universit(ä|ae)tsklinik|uniklinik|university hospital"
     r"|klinikum der universit|universit(ä|ae)tsmedizin"),
    ("Universität / Hochschule",
     r"universit|hochschule|university|fachhochschule|\buni\b"
     r"|medizinische fakult"),
    ("Praxis / Arztnetz",
     r"\bpraxis|praxen|\bmvz\b|medizinisches versorgungszentrum"
     r"|(ä|ae)rztenetz|(ä|ae)rztliche gemeinschaft|hausarzt|facharzt"
     r"|gemeinschaftspraxis|(ä|ae)rztehaus"),
    ("Krankenhaus / Klinik",
     r"klinik|krankenhaus|hospital|sanatorium|rehazentrum|reha-"
     r"|fachklinik|tagesklinik"),
    ("Forschungsinstitut",
     r"institut|institute|research|forschungszentrum"),
    ("Verband / Fachgesellschaft",
     r"\be\.?\s?v\.?$|verband|gesellschaft f(ü|ue)r|fachgesellschaft"
     r"|bundesvereinigung|stiftung|kammer|kassen(ä|ae)rztliche"),
    ("Krankenkasse / Kostenträger",
     r"krankenkasse|\baok\b|\bbarmer\b|techniker krankenkasse"
     r"|\bikk\b|\bbkk\b|knappschaft|kostentr(ä|ae)ger|krankenversicher"),
    ("Pflege / Wohlfahrt",
     r"pflege|caritas|diakonie|\bawo\b|wohlfahrt|altenheim|senioren"
     r"|hospiz"),
    ("Öffentliche Verwaltung",
     r"ministerium|bundesamt|landesamt|gesundheitsamt|beh(ö|oe)rde"
     r"|robert koch|paul-ehrlich|\bbfarm\b|\bg-ba\b"),
    ("Unternehmen",
     r"gmbh|\bag\b|kgaa|\bse\b|\bltd\b|\binc\b|pharma|\bkg\b"),
]

# Die Landkarte schreibt manches anders als wir. Beides zu einem Satz.
GLEICH = {
    "Krankenhaus": "Krankenhaus / Klinik",
    "Forschung": "Forschungsinstitut",
    "Kammer": "Verband / Fachgesellschaft",
    "Kassenärztliche Vereinigung": "Verband / Fachgesellschaft",
}

OFFEN = ""


def gattung(name: str, gemeldet: str = "") -> tuple[str, bool]:
    """Gibt die Gattung und ob sie belegt ist.

    Was die Landkarte meldet, gilt. Sonst wird aus dem Namen
    gerechnet. Zweiter Rueckgabewert: True heisst belegt,
    False heisst gerechnet.
    """
    g = (gemeldet or "").strip()
    if g:
        return GLEICH.get(g, g), True
    k = (name or "").lower()
    for art, muster in MUSTER:
        if re.search(muster, k):
            return art, False
    return OFFEN, False


def sortierschluessel(name: str) -> str:
    """Raeumt den Namen fuer die alphabetische Ordnung auf.

    Ohne das stand die "Carol Davila" University auf Platz eins,
    weil das Anfuehrungszeichen vor jedem Buchstaben kommt.
    """
    k = (name or "").strip()
    k = re.sub(r'^[^0-9A-Za-zÄÖÜäöüß]+', "", k)
    return k.lower()


if __name__ == "__main__":
    import collections
    import pathlib
    import sqlite3

    db = pathlib.Path(__file__).resolve().parent / "db" / "forschungs-hub.sqlite"
    c = sqlite3.connect(f"file:{db}?mode=ro", uri=True)
    zahl: collections.Counter = collections.Counter()
    belegt = 0
    for name, typ in c.execute("select name, typ from organisation"):
        art, ist_belegt = gattung(name, typ)
        zahl[art or "(bleibt offen)"] += 1
        belegt += ist_belegt
    gesamt = sum(zahl.values())
    print(f"{gesamt} Einrichtungen, {belegt} mit belegter Gattung, "
          f"{gesamt - belegt - zahl['(bleibt offen)']} gerechnet, "
          f"{zahl['(bleibt offen)']} offen\n")
    for art, n in zahl.most_common():
        print(f"{n:>6}  {art}")
