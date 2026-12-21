# -*- coding: utf-8 -*-
r"""Setzt in den Erzeugnissen echte Umlaute.

## Warum es das gibt

Peter Stegmaier am 20.12.2026: „Umlaute bitte ändern". In allem, was er
liest, stehen echte Umlaute, nicht ae, oe, ue und ss. Das gilt für die
Portalseite, die Berichte, das MANUAL und jeden Text, der nach außen
geht.

## Warum keine blinde Ersetzung

„Adresse", „Anlass", „Fachgebiet", „Quelle", „Messungen" und „Sequenz"
enthalten dieselben Buchstabenfolgen und dürfen nicht angefasst werden.
Deshalb eine Wortliste statt einer Regel. Jedes Wort steht hier, weil es
in einem Erzeugnis tatsächlich vorkam.

## Aufruf

   py -I umlaute.py                prüft alle Erzeugnisse
   py -I umlaute.py --schreiben    setzt die Umlaute

Die Skripte selbst werden nicht angefasst. Dort steht die
Umschreibung in Kommentaren und Docstrings, und das stört niemanden.
Geändert werden nur die Erzeugnisse.
"""
from __future__ import annotations

import argparse
import pathlib
import re
import sys

HIER = pathlib.Path(__file__).resolve().parent

ERZEUGNISSE = (
    "ansicht/index.html",
    "messungen/WAS-NUR-HIER-SICHTBAR-IST.md",
    "MANUAL.md",
    "ENTWURF-ANFRAGE-GEPRIS.md",
)

# Wort für Wort, längere zuerst. Die Reihenfolge entscheidet.
TABELLE = {
    # Förderung
    "Foerderkennzeichen": "Förderkennzeichen",
    "Foerderpublikationen": "Förderpublikationen",
    "Foerdermetadaten": "Fördermetadaten",
    "Foerderkataloge": "Förderkataloge",
    "Foerderbereichs": "Förderbereichs",
    "Foerdervolumen": "Fördervolumen",
    "Foerderangaben": "Förderangaben",
    "Foerderangabe": "Förderangabe",
    "Foerderlinien": "Förderlinien",
    "Foerderfrage": "Förderfrage",
    "Foerdersumme": "Fördersumme",
    "Foerderseite": "Förderseite",
    "Foerderspur": "Förderspur",
    "Foerderung": "Förderung",
    "Foerderer": "Förderer",
    "gefoerderten": "geförderten",
    "gefoerderte": "geförderte",
    "Gefoerderte": "Geförderte",
    "gefoerdert": "gefördert",
    "foerdert": "fördert",
    "foerder": "förder",
    # Brücke und Verknüpfung
    "Verknuepfungen": "Verknüpfungen",
    "Verknuepfung": "Verknüpfung",
    "verknuepft": "verknüpft",
    "Bruecke": "Brücke",
    "Luecke": "Lücke",
    "Luecken": "Lücken",
    # Zusammenführung
    "Zusammenfuehrung": "Zusammenführung",
    "Konsortialfuehrung": "Konsortialführung",
    "Konsortialfuehrungen": "Konsortialführungen",
    "zusammengefuehrte": "zusammengeführte",
    "zusammengefuehrt": "zusammengeführt",
    "durchgefuehrt": "durchgeführt",
    "Leitungsinstitutionen": "Leitungsinstitutionen",
    "fuehren": "führen",
    "fuehrt": "führt",
    "Fuehrer": "Führer",
    # Allgemein
    "ausschliesslich": "ausschließlich",
    "Sicherheitsstufen": "Sicherheitsstufen",
    "Spurenpruefung": "Spurenprüfung",
    "Nichtuebertragbare": "Nichtübertragbare",
    "Vorhabensquelle": "Vorhabensquelle",
    "Publikationsspuren": "Publikationsspuren",
    "Publikationsspur": "Publikationsspur",
    "Einzelquelle": "Einzelquelle",
    "Quellenangabe": "Quellenangabe",
    "Ortszusaetze": "Ortszusätze",
    "Rueckmeldung": "Rückmeldung",
    "Messskripte": "Messskripte",
    "Empfaenger": "Empfänger",
    "Bestaende": "Bestände",
    "Praezision": "Präzision",
    "Gruessen": "Grüßen",
    "Antraege": "Anträge",
    "enthaelt": "enthält",
    "Geprueft": "Geprüft",
    "geprueft": "geprüft",
    "Pruefung": "Prüfung",
    "pruefen": "prüfen",
    "Woerter": "Wörter",
    "Laeufe": "Läufe",
    "moeglich": "möglich",
    "noetig": "nötig",
    "Ueber": "Über",
    "ueber": "über",
    "Fuenf": "Fünf",
    "fuenf": "fünf",
    "dafuer": "dafür",
    "darueber": "darüber",
    "wofuer": "wofür",
    "Fuer": "Für",
    "fuer": "für",
    "aussen": "außen",
    "groesste": "größte",
    "groessten": "größten",
    "waere": "wäre",
    "waeren": "wären",
    "haelt": "hält",
    "zaehlt": "zählt",
    "erklaert": "erklärt",
    "naemlich": "nämlich",
    "spaeter": "später",
    "Jahresfenster": "Jahresfenster",
    "Themenfelder": "Themenfelder",
    "Einrichtungen": "Einrichtungen",
    "Registrierungspflicht": "Registrierungspflicht",
    "registrierungspflichtig": "registrierungspflichtig",
    "Studienregistrierungen": "Studienregistrierungen",
    "wissenschaftsjournalistische": "wissenschaftsjournalistische",
    "bibliometrische": "bibliometrische",
    "untersagt": "untersagt",
    "abgegrenzten": "abgegrenzten",
    "Ansprechperson": "Ansprechperson",
    "veroeffentlichen": "veröffentlichen",
    "Teilbestands": "Teilbestands",
    "Schnittstelle": "Schnittstelle",
    "Datenexport": "Datenexport",
    "gewoehnlichen": "gewöhnlichen",
    "stillschweigend": "stillschweigend",
    "ungueltige": "ungültige",
    "ungueltig": "ungültig",
    "Ergebnispublikation": "Ergebnispublikation",
    "Studienprotokoll": "Studienprotokoll",
    "Teilprojekt": "Teilprojekt",
    "Durchsicht": "Durchsicht",
    "Abschlussbericht": "Abschlussbericht",
    "bgeschlossen": "bgeschlossen",
    "abgeschlossen": "abgeschlossen",
    "Innovationsausschuss": "Innovationsausschuss",
    "Bundesausschuss": "Bundesausschuss",
    "Bundesausschusses": "Bundesausschusses",
    "Dasselbe": "Dasselbe",
    "dasselbe": "dasselbe",
    "Hessen": "Hessen",
    "Adresse": "Adresse",
    "Anlass": "Anlass",
    "Fassung": "Fassung",
    "Sequenz": "Sequenz",
    "Pressestelle": "Pressestelle",
    "Messungen": "Messungen",
    "Quelle": "Quelle",
    "Quellen": "Quellen",
    "Crossref": "Crossref",
    "dessen": "dessen",
    "dass": "dass",
    "frisst": "frisst",
    "Bauen": "Bauen",
    "bauen": "bauen",
    "baue": "baue",
    "zusammenfuehrt": "zusammenführt",
    "zugehoerigen": "zugehörigen",
    "oeffentlich": "öffentlich",
    "oeffentlicher": "öffentlicher",
    "haeufigen": "häufigen",
    "haeufig": "häufig",
    "haengen": "hängen",
    "koennen": "können",
    "koennte": "könnte",
    "gehoert": "gehört",
    "moechten": "möchten",
    "klaeren": "klären",
    "laesst": "lässt",
    "laeuft": "läuft",
    "heisst": "heißt",
    "heissen": "heißen",
    "weiss": "weiß",
    "traegt": "trägt",
    "traegen": "tragen",
    "schliesst": "schließt",
    "beschliesst": "beschließt",
    "Massen": "Maßen",
    "Masse": "Maße",
    "Mass": "Maß",
    "schliesslich": "schließlich",
    "grosse": "große",
    "grossen": "großen",
    "gross": "groß",
    "Grosse": "Große",
    "weisst": "weißt",
    "Aussage": "Aussage",
    "aussen": "außen",
    "Strasse": "Straße",
    "schwaechere": "schwächere",
    "staerkere": "stärkere",
    "traefe": "träfe",
    "naechste": "nächste",
    "naechsten": "nächsten",
    "tragfaehige": "tragfähige",
    "tragfaehig": "tragfähig",
    "ueberschreibt": "überschreibt",
    "ueberblick": "überblick",
    "Gemessen": "Gemessen",
    "gemessen": "gemessen",
}


def setze(text: str) -> tuple[str, int]:
    """Setzt die Umlaute. Gibt den Text und die Zahl der Ersetzungen."""
    zahl = 0
    # Lange Woerter zuerst, sonst zerschneidet ein kurzes ein langes
    for alt in sorted(TABELLE, key=len, reverse=True):
        neu = TABELLE[alt]
        if alt == neu:
            continue
        muster = re.compile(r"\b" + re.escape(alt) + r"\b")
        text, n = muster.subn(neu, text)
        zahl += n
    return text, zahl


def rest(text: str) -> list[str]:
    """Woerter, die noch eine Umschreibung tragen koennten."""
    offen = set()
    nackt = re.sub(r"<style.*?</style>|<script.*?</script>|<[^>]+>", " ",
                   text, flags=re.S)
    for w in re.findall(r"[A-Za-zÄÖÜäöüß]{4,}", nackt):
        if re.search(r"ae|oe|ue|ss", w.lower()) and not re.search(
                r"[äöüß]", w) and w not in TABELLE:
            offen.add(w)
    return sorted(offen)


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser()
    p.add_argument("--schreiben", action="store_true")
    p.add_argument("dateien", nargs="*",
                   help="statt der Erzeugnisse diese Dateien")
    a = p.parse_args()

    ziele = [pathlib.Path(d) for d in a.dateien] or [
        HIER / d for d in ERZEUGNISSE]
    gesamt = 0
    for pfad in ziele:
        if not pfad.is_file():
            print(f"  ⚠ fehlt: {pfad}")
            continue
        text = pfad.read_text(encoding="utf-8")
        neu, zahl = setze(text)
        gesamt += zahl
        offen = rest(neu)
        kennzeichen = "geschrieben" if a.schreiben else "nur gezählt"
        print(f"{pfad.name}: {zahl} Umlaute, {kennzeichen}")
        if offen:
            print(f"  noch zu prüfen: {', '.join(offen[:12])}")
        if a.schreiben and zahl:
            pfad.write_text(neu, encoding="utf-8", newline="\n")
    print(f"\n{gesamt} Ersetzungen insgesamt")
    if not a.schreiben:
        print("Zum Schreiben: py -I umlaute.py --schreiben")


if __name__ == "__main__":
    main()
