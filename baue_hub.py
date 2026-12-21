# -*- coding: utf-8 -*-
"""Baut die Nationale Forschungsdatenbank aus den vorhandenen Messungen.

## Wozu

Der Gemeinsame Bundesausschuss weiss nicht, welche seiner gefoerderten
Vorhaben im Studienregister stehen, und das BfArM weiss nicht, welche
seiner Studien gefoerdert werden. Gemessen am 21.12.2026: Keines der 861
Innovationsfonds-Vorhaben nennt eine DRKS-Nummer, und keine der 22.443
DRKS-Studien nennt ein Foerderkennzeichen.

Diese Datenbank haelt beide Seiten unter einer Kennung zusammen, dazu die
Publikationen, die Einrichtungen und die Themenfelder der
Knowledge-Hubs. An jeder Verbindung steht, wie sicher sie ist und woher
sie kommt.

## Was sie NICHT tut

Sie ruft nichts ab. Jede Zeile kommt aus einer Datei, die schon gemessen
ist. Das haelt den Bau kostenlos und wiederholbar. Wer neue Daten
braucht, laesst erst die Messskripte in `..\\dienstleister-gesundheit`
laufen.

## Die Sicherheitsstufen

  gesichert    beide Seiten nennen einander, oder eine amtliche Quelle
  gemeldet     eine Seite nennt die andere
  erschlossen  ueber Titel, Jahr oder Ort gerechnet, nachzusehen

Eine erschlossene Kante geht nie ohne Nachschau in einen Text.

  py -I baue_hub.py              baut neu, vorhandene Datenbank wird ersetzt
  py -I baue_hub.py --ergaenzen  nur fehlende Saetze nachtragen
"""
from __future__ import annotations

import argparse
import csv
import datetime
import json
import pathlib
import re
import sqlite3
import sys

HIER = pathlib.Path(__file__).resolve().parent
DB = HIER / "db" / "forschungs-hub.sqlite"
SCHEMA = HIER / "schema.sql"

DG = HIER.parent / "dienstleister-gesundheit"
M = DG / "messungen"
INNO = HIER.parent / "innovationsfonds" / "db" / "innovationsfonds.sqlite"

HEUTE = datetime.date.today().isoformat()

# Die Hubs. Die Portaladresse holt adresse_aus_cname() aus dem
# CNAME des Portalordners.
#
# ⚠ Hier standen bis zum 20.12.2026 erfundene Adressen der Form
# <kuerzel>-wissen.de. Die Portale liegen aber unter <kuerzel>.m-vf.de,
# und die Versorgungsforschung unter wissen.m-vf.de. Eine Adresse wird
# nie geraten, sie wird nachgesehen. Hausregel 1.
HUBS = {
    "adipositas": ("Adipositas", "adipositas"),
    "auge": ("Augenheilkunde", "auge"),
    "diabetes": ("Diabetes", "diabetes"),
    "gender": ("Geschlecht und Gesundheit", "gender"),
    "genom": ("Genom und Praezision", "genom"),
    "healthliteracy": ("Gesundheitskompetenz", "healthliteracy"),
    "impfen": ("Impfen", "impfen"),
    "kardio": ("Kardiologie", "kardio"),
    "ki": ("KI und Gesundheit", "ki-gesundheit"),
    "kinder": ("Kinder und Jugendliche", "kinder"),
    "klima": ("Klima und Gesundheit", "klima-gesundheit"),
    "longevity": ("Langlebigkeit", "longevity"),
    "mental": ("Psychische Gesundheit", "mental"),
    "muskel": ("Muskel und Skelett", "muskel"),
    "ncd": ("Nichtuebertragbare Krankheiten", "ncd"),
    "neuro": ("Neurologie", "neuro"),
    "onkologie": ("Onkologie", "onkologie"),
    "pflege": ("Pflege", "pflege"),
    "safety": ("Patientensicherheit", "safety"),
    "schlaf": ("Schlaf", "schlaf"),
    "versorgungsforschung": ("Versorgungsforschung",
                             "versorgungsforschung"),
}


def adresse_aus_cname(ordner: str) -> str:
    """Liest die Portaladresse aus dem CNAME des Portalordners.

    Die Datei enthaelt genau eine Zeile mit dem Hostnamen. Fehlt sie,
    gibt es keine Adresse, und der Hub wird ohne Verweis angezeigt.
    """
    pfad = HIER.parent / f"{ordner}-portal" / "CNAME"
    if not pfad.is_file():
        return ""
    return pfad.read_text(encoding="utf-8").strip().splitlines()[0].strip()


def putz(wert) -> str:
    if wert is None:
        return ""
    t = re.sub(r"<[^>]+>", " ", str(wert))
    t = t.replace("&#038;", "&").replace("&amp;", "&").replace("&nbsp;", " ")
    return re.sub(r"\s+", " ", t).strip()


def namensschluessel(name: str) -> str:
    """Normiert einen Einrichtungsnamen fuer den Vergleich.

    Rechtsformen und Ortszusaetze stehen mal da, mal nicht. "Universitaet
    zu Koeln" und "Universitaet Koeln" sind dieselbe Einrichtung.
    """
    k = putz(name).lower()
    for alt, neu in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        k = k.replace(alt, neu)
    k = re.sub(r"\b(gmbh|mbh|e\.?\s?v|ggmbh|ag|kg|ohg|gbr|kdoer|aoer)\b",
               " ", k)
    k = re.sub(r"\b(der|des|den|dem|die|das|zu|zur|zum|in|im|am|an|fuer|"
               r"und|von|vom)\b", " ", k)
    k = re.sub(r"[^a-z0-9]+", "", k)
    return k


def doi_putz(wert) -> str:
    roh = putz(wert).lower()
    roh = roh.replace("https://doi.org/", "").replace(
        "http://dx.doi.org/", "").replace("doi:", "").strip()
    return roh.rstrip(".,;)") if roh.startswith("10.") else ""


def jahr_aus(wert) -> int | None:
    treffer = re.search(r"(19|20)\d\d", putz(wert))
    return int(treffer.group(0)) if treffer else None


def zahl_aus(wert) -> float | None:
    roh = putz(wert).replace(".", "").replace(",", ".")
    try:
        return float(roh) if roh else None
    except ValueError:
        return None


def csv_lesen(pfad: pathlib.Path):
    if not pfad.is_file():
        print(f"  ⚠ fehlt: {pfad.name}")
        return
    with open(pfad, encoding="utf-8-sig", newline="") as f:
        yield from csv.DictReader(f, delimiter=";")


# ---------------------------------------------------------------
# Die Knoten
# ---------------------------------------------------------------

def spiele_vorhaben(c: sqlite3.Connection) -> dict[str, int]:
    """Die Vorhaben des Innovationsfonds. Kennung NFH-IF-<fkz>."""
    if not INNO.is_file():
        print("  ⚠ Innovationsfonds-Datenbank fehlt")
        return {}
    q = sqlite3.connect(f"file:{INNO}?mode=ro", uri=True)
    q.row_factory = sqlite3.Row
    nach_fkz: dict[str, int] = {}
    zahl = 0
    for r in q.execute(
            "select id, slug, url, akronym, titel, foerderbereich, "
            "bundesland, foerderkennzeichen, start_ym, ende_ym, status, "
            "foerdersumme_eur, leitung_person, leitung_institution "
            "from projekt"):
        fkz = putz(r["foerderkennzeichen"]).upper()
        kennung = f"NFH-IF-{fkz}" if fkz else f"NFH-IF-S{r['id']}"
        c.execute(
            "insert or ignore into vorhaben (kennung, foerderkennzeichen, "
            "foerderer, titel, akronym, status, start_ym, ende_ym, "
            "foerdersumme_eur, foerderbereich, bundesland, leitung_person, "
            "leitung_institution, quelle, quelle_id, quelle_url, stand) "
            "values (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
            (kennung, fkz or None, "Innovationsfonds des Gemeinsamen "
             "Bundesausschusses", putz(r["titel"]), putz(r["akronym"]),
             putz(r["status"]), putz(r["start_ym"]), putz(r["ende_ym"]),
             r["foerdersumme_eur"], putz(r["foerderbereich"]),
             putz(r["bundesland"]), putz(r["leitung_person"]),
             putz(r["leitung_institution"]), "innovationsfonds.sqlite",
             str(r["id"]), putz(r["url"]), HEUTE))
        reihe = c.execute("select id from vorhaben where kennung = ?",
                          (kennung,)).fetchone()
        if reihe:
            zahl += 1
            # Ein Satz kann mehrere Kennzeichen tragen
            for stueck in re.split(r"[,;/ ]+", fkz):
                if stueck:
                    nach_fkz[stueck] = reihe[0]
    q.close()
    print(f"  {zahl} Vorhaben, {len(nach_fkz)} Foerderkennzeichen")
    return nach_fkz


def spiele_studien(c: sqlite3.Connection) -> dict[str, int]:
    nach_id: dict[str, int] = {}
    for z in csv_lesen(M / "drks-studien.csv"):
        kennung = putz(z.get("DRKS-ID"))
        if not kennung:
            continue
        c.execute(
            "insert or ignore into studie (register, register_id, titel, "
            "akronym, registriert, jahr, quelle_url, stand) "
            "values ('DRKS',?,?,?,?,?,?,?)",
            (kennung, putz(z.get("Titel")), putz(z.get("Akronym")),
             putz(z.get("Registrierungsdatum")), jahr_aus(z.get("Jahr")),
             putz(z.get("Adresse")), HEUTE))
    for r in c.execute("select id, register_id from studie "
                       "where register = 'DRKS'"):
        nach_id[r[0 + 1]] = r[0]
    # Status und Teilnehmende aus den Hub-Dateien nachtragen
    gesehen = set()
    for kuerzel in HUBS:
        for z in csv_lesen(M / "hubs" / f"{kuerzel}-drks.csv"):
            kennung = putz(z.get("DRKS-ID"))
            if not kennung or kennung in gesehen:
                continue
            gesehen.add(kennung)
            c.execute(
                "update studie set status = ?, teilnehmende = ?, "
                "beginn = ? where register = 'DRKS' and register_id = ?",
                (putz(z.get("Status")) or None,
                 int(zahl_aus(z.get("Teilnehmende geplant")) or 0) or None,
                 putz(z.get("Beginn")) or None, kennung))
    print(f"  {len(nach_id)} Studien, davon {len(gesehen)} mit Status")
    return nach_id


def spiele_hubs(c: sqlite3.Connection) -> dict[str, int]:
    for kuerzel, (name, ordner) in HUBS.items():
        c.execute("insert or ignore into hub (kuerzel, name, adresse) "
                  "values (?,?,?)",
                  (kuerzel, name, adresse_aus_cname(ordner)))
    return {r[1]: r[0] for r in c.execute("select id, kuerzel from hub")}


def spiele_organisationen(c: sqlite3.Connection) -> dict[str, int]:
    zahl = 0
    for z in csv_lesen(M / "organisationen-landkarte.csv"):
        schluessel = putz(z.get("Schluessel"))
        if not schluessel:
            continue
        zahl += 1
        c.execute(
            "insert or ignore into organisation (schluessel, name, typ, "
            "ror, ort, bundesland, laengengrad, breitengrad, internet, "
            "stand) values (?,?,?,?,?,?,?,?,?,?)",
            (schluessel, putz(z.get("Name")), putz(z.get("Typ")),
             putz(z.get("ROR")), putz(z.get("Orte")).split(",")[0].strip(),
             putz(z.get("Bundesland")), zahl_aus(z.get("Laengengrad")),
             zahl_aus(z.get("Breitengrad")), putz(z.get("Internet")),
             HEUTE))
    print(f"  {zahl} Organisationen")
    return {r[1]: r[0] for r in c.execute(
        "select id, schluessel from organisation")}


def publikation_merken(c: sqlite3.Connection, doi: str = "", pmid: str = "",
                       openalex: str = "", **rest) -> int | None:
    """Legt eine Publikation an oder findet die vorhandene."""
    doi = doi_putz(doi)
    if doi:
        reihe = c.execute("select id from publikation where doi = ?",
                          (doi,)).fetchone()
        if reihe:
            return reihe[0]
    elif pmid:
        reihe = c.execute("select id from publikation where pmid = ?",
                          (pmid,)).fetchone()
        if reihe:
            return reihe[0]
    elif openalex:
        reihe = c.execute("select id from publikation where openalex = ?",
                          (openalex,)).fetchone()
        if reihe:
            return reihe[0]
    else:
        return None
    c.execute(
        "insert into publikation (doi, pmid, openalex, titel, zeitschrift, "
        "issn, jahr, sprache, art, frei, adresse, stand) "
        "values (?,?,?,?,?,?,?,?,?,?,?,?)",
        (doi or None, pmid or None, openalex or None,
         rest.get("titel"), rest.get("zeitschrift"), rest.get("issn"),
         rest.get("jahr"), rest.get("sprache"), rest.get("art"),
         rest.get("frei"), rest.get("adresse"), HEUTE))
    return c.execute("select last_insert_rowid()").fetchone()[0]


# ---------------------------------------------------------------
# Die Kanten
# ---------------------------------------------------------------

def kante_studie_publikation(c, studien, quelle: pathlib.Path,
                             sicherheit: str, herkunft: str,
                             art_spalte: str | None = None,
                             mass_spalte: str | None = None) -> int:
    zahl = 0
    for z in csv_lesen(quelle):
        kennung = putz(z.get("DRKS-ID"))
        sid = studien.get(kennung)
        if not sid:
            continue
        pid = publikation_merken(
            c, doi=z.get("DOI", ""), pmid=putz(z.get("PMID")),
            openalex=putz(z.get("OpenAlex")),
            titel=putz(z.get("Titel")) or putz(z.get("Arbeitstitel")) or None,
            zeitschrift=(putz(z.get("Zeitschrift")) or putz(z.get("Journal"))
                         or putz(z.get("Blatt")) or None),
            jahr=jahr_aus(z.get("Jahr")), sprache=putz(z.get("Sprache")) or None,
            art=putz(z.get("Art")) or None,
            frei=1 if putz(z.get("frei zugaenglich")) == "ja" else None,
            adresse=putz(z.get("Link")) or None)
        if not pid:
            continue
        mass = zahl_aus(z.get(mass_spalte)) if mass_spalte else None
        c.execute(
            "insert or ignore into studie_publikation (studie_id, "
            "publikation_id, art, sicherheit, mass, herkunft, stand) "
            "values (?,?,?,?,?,?,?)",
            (sid, pid, putz(z.get(art_spalte)) if art_spalte else None,
             sicherheit, mass, herkunft, HEUTE))
        zahl += c.execute("select changes()").fetchone()[0]
    return zahl


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    teil = argparse.ArgumentParser(add_help=True)
    teil.add_argument("--ergaenzen", action="store_true",
                      help="vorhandene Datenbank behalten")
    args = teil.parse_args()

    DB.parent.mkdir(parents=True, exist_ok=True)
    if DB.exists() and not args.ergaenzen:
        # Nicht loeschen, sondern beiseitelegen. Peters Hausregel.
        alt = DB.with_suffix(f".sqlite.vor-{HEUTE}")
        if not alt.exists():
            DB.replace(alt)
            print(f"Vorige Fassung liegt als {alt.name}")
        else:
            DB.unlink()

    c = sqlite3.connect(DB)
    c.executescript(SCHEMA.read_text(encoding="utf-8"))
    c.execute("insert into lauf (skript, begonnen) values (?,?)",
              ("baue_hub.py", datetime.datetime.now().isoformat(" ", "seconds")))

    print("Knoten:")
    nach_fkz = spiele_vorhaben(c)
    studien = spiele_studien(c)
    hubs = spiele_hubs(c)
    orgs = spiele_organisationen(c)
    c.commit()

    print("\nKanten Studie zu Publikation:")
    n = kante_studie_publikation(
        c, studien, M / "publikationen" / "drks-publikationen.csv",
        "gemeldet", "DRKS-Feld trialResults.publications", art_spalte="Art")
    print(f"  {n} aus dem DRKS-Feld")
    n = kante_studie_publikation(
        c, studien, M / "pubmed" / "drks-pubmed.csv",
        "gesichert", "PubMed verbindet die Registernummer strukturiert")
    print(f"  {n} aus PubMed")
    n = kante_studie_publikation(
        c, studien, M / "europepmc" / "treffer.csv",
        "gemeldet", "Europe PMC findet die Nummer im Volltext")
    print(f"  {n} aus Europe PMC")
    n = kante_studie_publikation(
        c, studien, M / "publikationen" / "crossref-treffer.csv",
        "erschlossen", "Crossref loest die Freitextangabe des DRKS auf")
    print(f"  {n} aus Crossref")
    n = kante_studie_publikation(
        c, studien, M / "titelabgleich.csv", "erschlossen",
        "Titel und Jahresfenster gegen die deutschsprachigen Blaetter",
        mass_spalte="Deckung")
    print(f"  {n} aus dem Titelabgleich")
    c.commit()

    print("\nKanten Vorhaben zu Publikation:")
    zahl = 0
    for z in csv_lesen(M / "foerderspur.csv"):
        fkz = putz(z.get("Foerderkennzeichen")).upper()
        vid = nach_fkz.get(fkz)
        if not vid:
            continue
        pid = publikation_merken(
            c, doi=z.get("DOI", ""), titel=putz(z.get("Titel")),
            zeitschrift=putz(z.get("Zeitschrift")),
            jahr=jahr_aus(z.get("Jahr")), sprache=putz(z.get("Sprache")),
            frei=1 if putz(z.get("frei")) == "ja" else 0)
        if not pid:
            continue
        c.execute(
            "insert or ignore into vorhaben_publikation (vorhaben_id, "
            "publikation_id, sicherheit, herkunft, stand) values (?,?,?,?,?)",
            (vid, pid, "gesichert",
             "Foerderkennzeichen in den Metadaten der Publikation", HEUTE))
        zahl += c.execute("select changes()").fetchone()[0]
    print(f"  {zahl} ueber das Foerderkennzeichen")
    c.commit()

    print("\nKanten Studie zu Hub:")
    zahl = 0
    for kuerzel, hid in hubs.items():
        for z in csv_lesen(M / "hubs" / f"{kuerzel}-drks.csv"):
            sid = studien.get(putz(z.get("DRKS-ID")))
            if not sid:
                continue
            c.execute(
                "insert or ignore into studie_hub (studie_id, hub_id, weg, "
                "sicherheit, herkunft, stand) values (?,?,?,?,?,?)",
                (sid, hid, putz(z.get("Zuordnung")) or None, "erschlossen",
                 "zuordne_hubs.py ueber ICD und Stichwort", HEUTE))
            zahl += c.execute("select changes()").fetchone()[0]
    print(f"  {zahl} Zuordnungen")
    c.commit()

    print("\nKanten Vorhaben zu Organisation:")
    # ⚠ Die Spalte "Innofonds-Vorhaben" der Landkarte ist eine ANZAHL,
    # kein Verweis. Gemessen am 21.12.2026: Werte wie 23 und 104. Der
    # tragfaehige Weg ist die Leitungsinstitution des Vorhabens gegen die
    # Namen und Namensvarianten der Landkarte.
    nach_name: dict[str, int] = {}
    for z in csv_lesen(M / "organisationen-landkarte.csv"):
        oid = orgs.get(putz(z.get("Schluessel")))
        if not oid:
            continue
        for name in [putz(z.get("Name"))] + [
                t.strip() for t in putz(z.get("Namensvarianten")).split("|")]:
            schluessel = namensschluessel(name)
            # Der erste gewinnt. Ein Name, der auf zwei Saetze passt,
            # bliebe sonst beim letzten haengen.
            if schluessel and schluessel not in nach_name:
                nach_name[schluessel] = oid
    zahl = 0
    ohne = 0
    for vid, leitung in c.execute(
            "select id, leitung_institution from vorhaben "
            "where leitung_institution is not null "
            "and leitung_institution != ''").fetchall():
        oid = nach_name.get(namensschluessel(leitung))
        if not oid:
            ohne += 1
            continue
        c.execute(
            "insert or ignore into vorhaben_organisation "
            "(vorhaben_id, organisation_id, rolle, sicherheit, herkunft, "
            "stand) values (?,?,?,?,?,?)",
            (vid, oid, "Konsortialfuehrung", "gemeldet",
             "Leitungsinstitution gegen die Organisationslandkarte", HEUTE))
        zahl += c.execute("select changes()").fetchone()[0]
    print(f"  {zahl} Konsortialfuehrungen, {ohne} Institutionen nicht "
          "in der Landkarte")

    c.execute("update lauf set beendet = ? where id = "
              "(select max(id) from lauf)",
              (datetime.datetime.now().isoformat(" ", "seconds"),))
    c.commit()

    print("\nStand:")
    for tabelle in ("vorhaben", "studie", "publikation", "organisation",
                    "hub", "vorhaben_studie", "vorhaben_publikation",
                    "studie_publikation", "studie_hub",
                    "vorhaben_organisation"):
        zahl = c.execute(f"select count(*) from {tabelle}").fetchone()[0]
        print(f"  {tabelle:<24} {zahl:>8}")
    c.close()
    print(f"\n-> {DB}")


if __name__ == "__main__":
    main()
