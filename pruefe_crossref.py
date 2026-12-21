"""Prueft die Crossref-Zuordnungen des DRKS-Freitextes nach.

Peter Stegmaier am 20.12.2026: "Arbeiten, da ist eine studie zur
Philosophie. Wie kommt die da rein."

## Was schiefging

Das DRKS hat ein Freitextfeld, in das Forschende ihre Veroeffentlichungen
als Satz eintragen, etwa "deutscher Abschlussbericht zur Klinischen
Pruefung SKADI". Dieser Satz wurde bei Crossref gesucht. Crossref gibt
auf eine unscharfe Suche immer das Nächstbeste zurück, auch wenn nichts
passt, und liefert dazu einen Score, den wir nicht mitgeschrieben haben.
So kam zu einer DRKS-Studie von 2022 ein Kant-Vergleich von 2008.

## Was dieses Skript rechnet

Fuer jede der Crossref-Zeilen die Wortdeckung zwischen der
Freitextangabe des DRKS und dem Titel, den Crossref geliefert hat, und
ob die Arbeit vor der Registrierung der Studie erschien. Nichts wird
abgerufen, nichts kostet.

Aufruf:
    py -I pruefe_crossref.py              nur messen
    py -I pruefe_crossref.py --loeschen   die unplausiblen Kanten entfernen
"""
from __future__ import annotations

import csv
import pathlib
import re
import sqlite3
import sys

HIER = pathlib.Path(__file__).resolve().parent
DB = HIER / "db" / "forschungs-hub.sqlite"
ROH = (HIER.parent / "dienstleister-gesundheit" / "messungen"
       / "publikationen" / "crossref-treffer.csv")
HERKUNFT = "Crossref loest die Freitextangabe des DRKS auf"
LISTE = HIER / "messungen" / "crossref-verworfen.csv"

# Woerter, die in jeder zweiten Beschreibung stehen und nichts
# unterscheiden
LEER = {
    "der", "die", "das", "den", "dem", "des", "ein", "eine", "einer",
    "eines", "und", "oder", "von", "vom", "zur", "zum", "fuer", "für",
    "mit", "bei", "als", "auf", "aus", "im", "in", "an", "am", "ist",
    "sind", "the", "a", "an", "of", "for", "and", "to", "in", "on",
    "with", "study", "studie", "trial", "bericht", "abschlussbericht",
    "veroeffentlichung", "veröffentlichung", "publikation", "paper",
    "artikel", "deutscher", "deutsche", "deutsch", "englisch",
    "klinischen", "klinische", "prüfung", "pruefung", "siehe",
    "unter", "beim", "zu", "nach", "ueber", "über",
}


# Crossref-Arten, die nie das Ergebnis einer klinischen Studie sind.
# Peter Stegmaier am 20.12.2026: "Oder das polnische Woerterbuch."
# Ein Fachwoerterbuch vergibt je Stichwort eine eigene DOI, deshalb
# steht in unserem Bestand eine Arbeit mit dem Titel "G" und eine mit
# "geschwaerzt". Buch, Buchkapitel, Monografie und Dissertation
# bleiben, denn die koennen ein Ergebnis sein.
NIE = {
    "reference-entry", "reference-book", "component", "journal",
    "journal-issue", "journal-volume", "book-series", "book-part",
    "standard", "grant", "peer-review", "database", "edited-book",
}


# Blätter aus Fächern, die nichts mit Gesundheit zu tun haben.
# Peter Stegmaier am 20.12.2026: "Oder Datenschutz. Menschen-
# Rechtskonvention. Wir fokussieren auf Gesundheit." Und: "Oder FISG."
# Im Bestand standen ein Kant-Vergleich, ein Beitrag aus "Theologie
# als Zeit-Ansage" und das Finanzmarktintegritaetsstaerkungsgesetz
# aus der "Zeitschrift Interne Revision".
FACHFREMD = (
    "theolog", "philosoph", "jurpc", "buchwesen", "geotechn",
    "woerterbuch", "wörterbuch", "lexikon", "germanist", "interne revision",
    "literaturforsch", "musik", "bibel", "kirch", "verfassung",
    "neue-musik", "welthistorie", "film", "theater", "kunstgeschichte",
    "sprachwissen", "rechnungsleg", "wirtschaftspruef", "wirtschaftsprüf",
    "steuerrecht", "handelsrecht", "gesellschaftsrecht", "baurecht",
    "elektroenergie", "maschinenbau", "bauwesen", "landwirtschaft",
    "vergleichenden literatur",
)
# Diese Woerter im Blattnamen holen ein Blatt zurueck. "Datenschutz im
# Gesundheitswesen" ist unser Fach, "Der betriebliche
# Datenschutzbeauftragte" nicht.
DOCH = (
    "gesundheit", "medizin", "health", "klinik", "klinisch", "therapie",
    "patient", "pflege", "arzt", "ärzt", "aerzt", "medical", "clinical",
    "versorgung", "hygiene", "epidemiolog", "psychiatr", "psychother",
    "rehabilitation", "palliativ", "onkolog", "chirurg", "nursing",
    "cochrane", "anesthes", "anaesthes", "pharma", "cancer",
    "diabet", "cardio", "kardio", "neurolog", "pediatr", "paediatr",
    "surgery", "trials", "bmj", "lancet", "springerreference",
)


def medizinisch(blatt: str) -> bool:
    """Sagt, ob der Name des Blattes selbst den Gesundheitsbezug zeigt."""
    k = (blatt or "").lower()
    return any(w in k for w in DOCH)


def fachfremd(blatt: str) -> bool:
    """Sagt, ob ein Blatt aus einem Fach ohne Gesundheitsbezug kommt."""
    k = (blatt or "").lower()
    if not k:
        return False
    if any(w in k for w in DOCH):
        return False
    return any(w in k for w in FACHFREMD)


def worte(text: str) -> set[str]:
    """Zerlegt einen Text in unterscheidende Woerter ab vier Zeichen."""
    k = (text or "").lower()
    for alt, neu in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        k = k.replace(alt, neu)
    return {w for w in re.findall(r"[a-z0-9]+", k)
            if len(w) >= 4 and w not in LEER}


def deckung(a: set[str], b: set[str]) -> float:
    """Anteil der Woerter der Beschreibung, die im Titel wiederkehren."""
    if not a:
        return 0.0
    return len(a & b) / len(a)


def main() -> None:
    loeschen = "--loeschen" in sys.argv
    if not ROH.is_file():
        sys.exit(f"Die Messdatei fehlt: {ROH}")

    # Die Freitextangabe je Paar aus DRKS-Nummer und DOI
    beschreibung: dict[tuple[str, str], str] = {}
    with ROH.open(encoding="utf-8-sig", newline="") as f:
        for z in csv.DictReader(f, delimiter=";"):
            schluessel = ((z.get("DRKS-ID") or "").strip(),
                          (z.get("DOI") or "").strip().lower())
            beschreibung[schluessel] = z.get("Beschreibung") or ""

    c = sqlite3.connect(DB)
    zeilen = c.execute(
        "select s.register_id, p.doi, p.titel, p.jahr, s.registriert, "
        "       sp.studie_id, sp.publikation_id, p.art, p.zeitschrift "
        "from studie_publikation sp "
        "join studie s on s.id = sp.studie_id "
        "join publikation p on p.id = sp.publikation_id "
        "where sp.herkunft = ?", (HERKUNFT,)).fetchall()

    gruende: dict[str, int] = {"Art taugt nicht": 0, "Fach taugt nicht": 0,
                               "zu früh und zu fern": 0}
    weg: dict[tuple[int, int], str] = {}
    belege: dict[str, list[str]] = {g: [] for g in gruende}

    for (reg_id, doi, titel, jahr, registriert, sid, pid, art,
         blatt) in zeilen:
        frei = beschreibung.get((reg_id or "", (doi or "").lower()), "")
        d = deckung(worte(frei), worte(titel)) if frei.strip() else None
        frueh = bool(jahr and registriert
                     and jahr < int(str(registriert)[:4]))

        grund = ""
        if (art or "") in NIE and not medizinisch(blatt):
            # Ein Cochrane-Review steht in Crossref als reference-entry.
            # Das Blatt entscheidet, nicht die Art allein.
            grund = "Art taugt nicht"
        elif fachfremd(blatt):
            grund = "Fach taugt nicht"
        elif frueh and (d is None or d < 0.25):
            # Zwei unabhaengige Anzeichen zugleich
            grund = "zu früh und zu fern"
        if grund:
            gruende[grund] += 1
            weg[(sid, pid)] = grund
            if len(belege[grund]) < 3:
                belege[grund].append(
                    f"{jahr or '?'}  {(blatt or '?')[:40]}  "
                    f"{(titel or '')[:42]}")

    print(f"{len(zeilen)} Zuordnungen über Crossref")
    print("Das DRKS-Freitextfeld wurde bei Crossref nachgeschlagen, "
          "und Crossref\ngibt auf eine unscharfe Suche immer das "
          "Nächstbeste zurück.\n")
    for grund, n in gruende.items():
        print(f"  {grund:<22} {n:>5}  "
              f"{100 * n / len(zeilen):5.1f} Prozent")
        for b in belege[grund]:
            print(f"      {b}")
    print(f"\nzu entfernen: {len(weg)} von {len(zeilen)} "
          f"({100 * len(weg) / len(zeilen):.1f} Prozent)")
    weg = dict(weg)

    # Die Liste bleibt stehen, damit nachvollziehbar ist, was ging
    LISTE.parent.mkdir(parents=True, exist_ok=True)
    with LISTE.open("w", encoding="utf-8-sig", newline="") as f:
        schreiber = csv.writer(f, delimiter=";")
        schreiber.writerow(["Grund", "DRKS", "DOI", "Jahr", "Blatt",
                            "Art", "Titel", "Freitext im DRKS"])
        for (reg_id, doi, titel, jahr, registriert, sid, pid, art,
             blatt) in zeilen:
            grund = weg.get((sid, pid))
            if not grund:
                continue
            schreiber.writerow([
                grund, reg_id or "", doi or "", jahr or "", blatt or "",
                art or "", titel or "",
                beschreibung.get((reg_id or "", (doi or "").lower()), "")])
    print(f"\nDie {len(weg)} Zeilen stehen in {LISTE.name}.")

    if not loeschen:
        print("Nichts geändert. Mit --loeschen werden sie entfernt.")
        return

    c.executemany("delete from studie_publikation where studie_id = ? "
                  "and publikation_id = ?", list(weg))
    # Arbeiten, die danach an nichts mehr haengen, verlassen den Bestand
    verwaist = c.execute(
        "delete from publikation where id not in "
        "(select publikation_id from studie_publikation) "
        "and id not in (select publikation_id from vorhaben_publikation)")
    c.commit()
    print(f"\n{len(weg)} Kanten entfernt, {verwaist.rowcount} Arbeiten "
          "hingen danach an nichts mehr und sind mit gegangen.")


if __name__ == "__main__":
    main()
