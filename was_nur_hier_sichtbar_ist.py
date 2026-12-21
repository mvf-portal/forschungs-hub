# -*- coding: utf-8 -*-
r"""Rechnet aus, was erst durch die Zusammenfuehrung sichtbar wird.

## Die Frage, die dieses Skript beantwortet

Was sieht der Hub, das weder der Gemeinsame Bundesausschuss noch das
BfArM noch OpenAlex allein sehen kann?

Die Antwort ist nicht, dass der Hub mehr Daten haette. Er hat weniger als
jeder der drei. Er hat die Daten nur zusammen, und jede der folgenden
Zahlen braucht mindestens zwei Bestaende gleichzeitig.

## Wer was sieht

| | Vorhaben | Studien | Publikationen | Einrichtungen |
|---|---|---|---|---|
| G-BA, Innovationsausschuss | ja | nein | nein | teilweise |
| BfArM, DRKS | nein | ja | teilweise | teilweise |
| OpenAlex, PubMed | nein | nein | ja | teilweise |
| **dieser Hub** | **ja** | **ja** | **ja** | **ja** |

Keines der 861 Innovationsfonds-Vorhaben nennt eine DRKS-Nummer, und
keine der 22.443 DRKS-Studien nennt ein Foerderkennzeichen. Gemessen am
21.12.2026. Die Verbindung dazwischen rechnet dieses Haus.

## Warum ein Medium das kann

Ein Fachblatt ist keine Partei des Verfahrens. Es foerdert nicht, es
registriert nicht, es begutachtet keine Antraege. Es hat deshalb keinen
Grund, eine Luecke zu verschweigen, und keine Pflicht, eine Seite zu
schonen. Was es misst, misst es an beiden Seiten gleich.

Dieses Skript wertet, wie Hausregel 5 es verlangt, nicht. Es zaehlt.

  py -I was_nur_hier_sichtbar_ist.py
"""
from __future__ import annotations

import datetime
import pathlib
import sqlite3
import sys

# ⚠ py -I nimmt den Skriptordner aus sys.path. Ohne diese Zeile findet
# der Import das Nachbarmodul nicht.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from umlaute import setze  # noqa: E402

HIER = pathlib.Path(__file__).resolve().parent
DB = HIER / "db" / "forschungs-hub.sqlite"
ZIEL = HIER / "messungen" / "WAS-NUR-HIER-SICHTBAR-IST.md"
HEUTE = datetime.date.today().isoformat()


def eine(c, sql: str, *werte) -> int:
    reihe = c.execute(sql, werte).fetchone()
    return reihe[0] if reihe and reihe[0] is not None else 0


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if not DB.is_file():
        raise SystemExit("Die Datenbank fehlt. Erst baue_hub.py.")
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    ZIEL.parent.mkdir(parents=True, exist_ok=True)

    vorhaben = eine(c, "select count(*) from vorhaben")
    studien = eine(c, "select count(*) from studie")
    pub = eine(c, "select count(*) from publikation")
    orgs = eine(c, "select count(*) from organisation")

    # 1. Die Bruecke selbst
    bruecke = eine(c, "select count(distinct vorhaben_id) from vorhaben_studie")
    br_studien = eine(c, "select count(distinct studie_id) from vorhaben_studie")
    nach_sicherheit = dict(c.execute(
        "select sicherheit, count(*) from vorhaben_studie "
        "group by sicherheit").fetchall())

    # 2. Gefoerdert, registriert, aber ohne Ergebnis im Register
    stumm = eine(c, """
        select count(distinct v.id) from vorhaben v
        join vorhaben_studie vs on vs.vorhaben_id = v.id
        join studie s on s.id = vs.studie_id
        where not exists (
          select 1 from studie_publikation sp
          where sp.studie_id = s.id
            and sp.art in ('Ergebnispublikation', 'Studienprotokoll'))""")

    # 3. Publiziert, aber das Register weiss nichts davon
    nur_foerderseite = eine(c, """
        select count(distinct p.id)
        from publikation p
        join vorhaben_publikation vp on vp.publikation_id = p.id
        where not exists (select 1 from studie_publikation sp
                            where sp.publikation_id = p.id)""")

    # 4. Registriert, publiziert, aber kein Foerderer in den Metadaten
    ohne_foerderangabe = eine(c, """
        select count(distinct p.id)
        from publikation p
        join studie_publikation sp on sp.publikation_id = p.id
        where not exists (select 1 from vorhaben_publikation vp
                            where vp.publikation_id = p.id)""")

    # 5. Gefoerdert und beendet, aber nirgends eine Spur
    ohne_spur = eine(c, "select count(*) from v_ohne_spur")
    beendet_ohne = eine(c, """
        select count(*) from v_ohne_spur
        where status like '%bgeschlossen%' or status like '%eendet%'""")

    # 6. Die Sprache
    deutsch = eine(c, """
        select count(distinct p.id) from publikation p
        join vorhaben_publikation vp on vp.publikation_id = p.id
        where p.sprache = 'de'""")
    englisch = eine(c, """
        select count(distinct p.id) from publikation p
        join vorhaben_publikation vp on vp.publikation_id = p.id
        where p.sprache = 'en'""")

    # 7. Wo die Forschung sitzt
    orte = c.execute("""
        select o.bundesland, count(distinct vo.vorhaben_id) z
        from vorhaben_organisation vo
        join organisation o on o.id = vo.organisation_id
        where o.bundesland is not null and o.bundesland != ''
        group by o.bundesland order by z desc limit 8""").fetchall()

    # 8. Die Themenfelder, in denen gefoerdert UND registriert wird
    themen = c.execute("""
        select h.name,
               count(distinct sh.studie_id) studien,
               count(distinct vs.vorhaben_id) vorhaben
        from hub h
        join studie_hub sh on sh.hub_id = h.id
        left join vorhaben_studie vs on vs.studie_id = sh.studie_id
        group by h.id order by studien desc limit 10""").fetchall()

    # 9. Vorhaben mit der groessten Publikationsspur
    spitze = c.execute("""
        select v.foerderkennzeichen, v.akronym, v.titel,
               count(distinct vp.publikation_id) z
        from vorhaben v
        join vorhaben_publikation vp on vp.vorhaben_id = v.id
        group by v.id order by z desc limit 8""").fetchall()

    b = [
        "# Was erst durch die Zusammenfuehrung sichtbar wird", "",
        f"Gerechnet am {HEUTE} aus `db\\forschungs-hub.sqlite`, "
        "Skript `was_nur_hier_sichtbar_ist.py`.", "",
        "## Wer was sieht", "",
        "| | Vorhaben | Studien | Publikationen | Einrichtungen |",
        "|---|---|---|---|---|",
        "| G-BA, Innovationsausschuss | ja | nein | nein | teilweise |",
        "| BfArM, DRKS | nein | ja | teilweise | teilweise |",
        "| OpenAlex, PubMed | nein | nein | ja | teilweise |",
        "| **dieser Hub** | **ja** | **ja** | **ja** | **ja** |", "",
        f"Im Bestand: **{vorhaben}** gefoerderte Vorhaben, "
        f"**{studien}** registrierte Studien, **{pub}** Publikationen, "
        f"**{orgs}** Einrichtungen.", "",
        "Der Hub hat von jedem einzelnen Bestand weniger als dessen "
        "Fuehrer. Er hat sie nur zusammen. Jede Zahl unten braucht "
        "mindestens zwei davon gleichzeitig, keine ist aus einer Quelle "
        "allein zu rechnen.", "",
        "## ⚠ Die Bruecke, die in keinem der beiden Register steht", "",
        "Keines der 861 Innovationsfonds-Vorhaben nennt eine DRKS-Nummer. "
        "Keine der 22.443 DRKS-Studien nennt ein Foerderkennzeichen. "
        "Gesucht wurde in allen Spalten beider Bestaende.", "",
        f"Gerechnet sind jetzt **{bruecke} von {vorhaben} Vorhaben** mit "
        f"mindestens einer Studie, **{br_studien} Studien** sind "
        f"betroffen.", "",
        "| Weg | Verbindungen | Sicherheit |", "|---|---:|---|",
        f"| gemeinsame Publikation, beidseitig belegt | "
        f"{nach_sicherheit.get('gesichert', 0)} | gesichert |",
        f"| gleiches Akronym, Jahresfenster passt | "
        f"{nach_sicherheit.get('gemeldet', 0)} | gemeldet |",
        f"| Titeldeckung ueber beiden Schranken | "
        f"{nach_sicherheit.get('erschlossen', 0)} | erschlossen, nachzusehen |",
        "",
        "Eine erschlossene Verbindung geht ohne Nachschau in keinen "
        "Text. Das steht an jeder Kante in der Datenbank.", "",
        "## Fuenf Fragen, die nur hier zu beantworten sind", "",
        "### 1. Welche gefoerderten Studien melden kein Ergebnis?", "",
        f"**{stumm}** Vorhaben haben eine registrierte Studie, bei der "
        "weder eine Ergebnispublikation noch ein Protokoll im Register "
        "steht. Der G-BA sieht das Vorhaben, aber nicht das Register. Das "
        "BfArM sieht das Register, aber nicht die Foerderung.", "",
        "### 2. Welche Publikationen kennt das Register nicht?", "",
        f"**{nur_foerderseite}** Publikationen tragen ein "
        "Foerderkennzeichen, sind aber in keiner DRKS-Spur. Sie sind "
        "erschienen, ohne dass das Register davon weiss.", "",
        "### 3. Wie viele Arbeiten tragen keine Foerderangabe?", "",
        f"**{ohne_foerderangabe}** Publikationen haengen an einer "
        "registrierten Studie, tragen aber keinen Foerderer in ihren "
        "Metadaten. Die Zahl sagt nichts darueber, ob diese Studien "
        "oeffentlich gefoerdert wurden. Viele sind es nicht. Sie sagt, "
        "dass die Foerderfrage an diesen Arbeiten maschinell nicht zu "
        "beantworten ist.", "",
        "### 4. Welche Foerderung endet ohne jede Spur?", "",
        f"**{ohne_spur}** Vorhaben haben weder eine Publikation noch eine "
        f"Studie, **{beendet_ohne}** davon gelten als abgeschlossen oder "
        "beendet. Ob die Spur fehlt oder nur die Verknuepfung, ist von "
        "aussen nicht zu entscheiden. Beide Seiten koennen es.", "",
        "### 5. In welcher Sprache erscheint, was Deutschland bezahlt?", "",
        f"**{englisch}** englisch, **{deutsch}** deutsch. Was mit "
        "deutschen Beitragsgeldern erforscht wird, erscheint fast "
        "ausschliesslich auf Englisch.", "",
    ]

    if orte:
        b += ["## Wo die gefoerderte Forschung sitzt", "",
              "| Bundesland | Vorhaben |", "|---|---:|"]
        b += [f"| {land} | {z} |" for land, z in orte]
        b += ["", "Gerechnet ueber die Konsortialfuehrung. Nur die "
              "Vorhaben, deren Leitungsinstitution in der "
              "Organisationslandkarte steht.", ""]

    if themen:
        b += ["## Themenfelder: registriert und gefoerdert", "",
              "| Feld | registrierte Studien | davon gefoerderte Vorhaben |",
              "|---|---:|---:|"]
        b += [f"| {name} | {s} | {v} |" for name, s, v in themen]
        b += [""]

    if spitze:
        b += ["## Vorhaben mit der groessten Publikationsspur", "",
              "| Kennzeichen | Akronym | Publikationen |", "|---|---|---:|"]
        for kz, akr, titel, z in spitze:
            b.append(f"| {kz or ''} | {akr or (titel or '')[:40]} | {z} |")
        b += [""]

    b += [
        "## Warum ein Fachblatt das rechnen kann", "",
        "Ein Medium ist keine Partei des Verfahrens. Es foerdert nicht, "
        "es registriert nicht, es begutachtet keine Antraege. Es hat "
        "deshalb keinen Grund, eine Luecke zu verschweigen. Es hat auch "
        "keine Pflicht, eine Seite zu schonen. Was es misst, misst es an "
        "beiden Seiten gleich.", "",
        "Dazu kommt das Handwerk, das dafuer noetig ist und das sonst "
        "niemand zusammen haelt: der Gesamtexport des DRKS, die "
        "Innovationsfonds-Datenbank, die Foerderkataloge aus OpenAlex, "
        "19.897 zusammengefuehrte Einrichtungen und die thematische "
        "Zuordnung aus 21 Knowledge-Hubs.", "",
        "## Was dieser Hub nicht ist", "",
        "Er ist kein Register. Er vergibt keine Nummern, nimmt keine "
        "Meldungen entgegen und ersetzt keine Registrierungspflicht. Er "
        "rechnet aus, was in den vorhandenen Registern steht. Dabei wird "
        "sichtbar, wo sie nicht zusammenpassen.", "",
        "Er ist auch keine Bewertung. Ein Vorhaben ohne Spur ist nicht "
        "gescheitert. Eine Studie ohne Ergebnispublikation ist nicht "
        "verschwiegen. Viele Innovationsfonds-Vorhaben sind keine "
        "klinischen Studien und darum nicht registrierungspflichtig. Was "
        "der Hub zeigt, ist eine Luecke in der Verknuepfung. Ueber die "
        "Arbeit selbst sagt sie nichts.", "",
        "## Stand und Quellen", "",
        f"Gerechnet am {HEUTE}. Quellen: BfArM, Deutsches Register "
        "Klinischer Studien (Gesamtexport). Gemeinsamer Bundesausschuss, "
        "Innovationsausschuss (Projektdatenbank). OpenAlex "
        "(Foerderkataloge, Crossref, PubMed, Europe PMC). Jede Kante in "
        "der Datenbank traegt ihre Herkunft und ihr Abrufdatum.",
    ]

    # Echte Umlaute, nicht ae und oe. Peter Stegmaier am 20.12.2026:
    # "Umlaute bitte ändern".
    fertig, _ = setze("\n".join(b))
    ZIEL.write_text(fertig, encoding="utf-8")
    c.close()
    print(f"{bruecke} von {vorhaben} Vorhaben mit Studie, "
          f"{stumm} ohne gemeldetes Ergebnis, {ohne_spur} ohne jede Spur")
    print(f"-> {ZIEL}")


if __name__ == "__main__":
    main()
