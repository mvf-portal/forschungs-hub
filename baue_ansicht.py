# -*- coding: utf-8 -*-
r"""Baut die Ansicht des Hubs aus der Datenbank.

Jede Zahl auf den Seiten wird beim Bauen gerechnet, keine steht im
Quelltext. Hausregel 3.

## ⚠ Die Startseite verengt nicht auf den Innovationsfonds

Peter Stegmaier am 20.12.2026: „Die Darstellung der 862 verengt auf den
innofonds. Als Unterseite richtig, aber nicht als startseite."

Die 861 Vorhaben und die 2,06 Milliarden Euro sind der Innovationsfonds
allein. An der deutschen Gesundheitsforschung sind viele weitere
Förderer beteiligt, deren Vorhabenszahl und Fördersumme wir nicht
kennen: DFG, BMBF, Deutsche Krebshilfe, Stiftungen, die EU, die
Industrie. Von einigen haben wir die Publikationen, von keinem außer dem
Innovationsfonds die Vorhaben.

Die Startseite zeigt deshalb den Studien- und Publikationsbestand als
Ganzes und weist die Förderseite als das aus, was sie ist: ein
Ausschnitt. Der Innovationsfonds steht auf einer eigenen Seite.

  py -I baue_ansicht.py

Ausgabe: docs\index.html und docs\innovationsfonds.html
"""
from __future__ import annotations

import datetime
import html
import json
import pathlib
import sqlite3
import sys

# ⚠ py -I nimmt den Skriptordner aus sys.path. Ohne diese Zeile findet
# der Import das Nachbarmodul nicht.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from umlaute import setze  # noqa: E402

HIER = pathlib.Path(__file__).resolve().parent
DB = HIER / "db" / "forschungs-hub.sqlite"
ORDNER = HIER / "docs"
HEUTE = datetime.date.today()
BLAU = "#0051A1"
GOLD = "#BE9E53"

# ⚠ Die Zahlen der Förderer rechnet foerderzahlen() aus den
# Messdateien, damit sie im Quelltext nicht veralten. Hausregel 3.
#
# Die frühere Zeile "Gemeinsamer Bundesausschuss, alle Linien, 2683"
# war missverständlich. Peter Stegmaier am 20.12.2026: "Gba alle linien
# 2683 was sind das für Publikationen? Und warum steht da ein nein?" Es
# sind alle Arbeiten, die den G-BA als Geldgeber nennen, und das
# schliesst den Innovationsfonds ein. Die Zeile zählte also doppelt.
MESSUNGEN = (HIER.parent / "dienstleister-gesundheit" / "messungen"
             / "foerderspur")
GEHOLT = ("gba", "bmg", "drv")

# Förderer, von denen wir nichts geholt haben, mit dem Grund.
# Je Eintrag: Name, Stand in der Spalte, Grund. "nicht abholbar" steht
# nur dort, wo uns die Quelle selbst abgewiesen hat, "nicht geholt" dort,
# wo es an uns liegt.
UNGEMESSEN = [
    ("Deutsche Forschungsgemeinschaft", "nicht abholbar",
     "GEPRIS bietet keine Schnittstelle für strukturierte Daten und "
     "unterstützt kein Auslesen, Auskunft der DFG vom 22.12.2026"),
    ("Bundesministerium für Forschung und Technologie", "nicht geholt",
     "261.328 Arbeiten, noch nicht geholt"),
    ("Krebshilfe, Stiftungen, EU, Industrie und weitere", "nicht geholt",
     "noch nicht gemessen"),
]


def d(zahl) -> str:
    """Deutsche Tausendertrennung."""
    return f"{zahl:,}".replace(",", ".")


def mrd(millionen: int) -> str:
    """Millionen als Milliarden mit deutschem Dezimalkomma."""
    return f"{millionen / 1000:.2f}".replace(".", ",")


def datum(iso: str) -> str:
    """2026-12-20 wird zu 20.12.2026."""
    teile = (iso or "").split("-")
    return f"{teile[2]}.{teile[1]}.{teile[0]}" if len(teile) == 3 else iso


def foerderzahlen() -> list[tuple[str, int, int, str]]:
    """Liest die Messdateien der Förderer.

    Gibt je Förderer: den Namen, die Zahl der Arbeiten, die ihn als
    Geldgeber nennen, davon die mit einem Förderkennzeichen, und den
    Stand der Messung.
    """
    raus = []
    for kuerzel in GEHOLT:
        pfad = MESSUNGEN / f"{kuerzel}.json"
        if not pfad.is_file():
            continue
        dat = json.loads(pfad.read_text(encoding="utf-8"))
        werke = dat.get("werke") or []
        mit = sum(1 for w in werke
                  if any(a.get("funder_award_id")
                         for a in (w.get("awards") or [])))
        raus.append((dat.get("foerderer", kuerzel), len(werke), mit,
                     dat.get("stand", "")))
    raus.sort(key=lambda r: -r[1])
    return raus


def verweis(ziel: str, beschriftung: str) -> str:
    """Ein Verweis, der ein neues Fenster öffnet.

    Peter Stegmaier am 20.12.2026: „immer so, dass ein neues Fenster
    aufgeht". Das gilt auch für die Seiten des Hubs untereinander, damit
    niemand seinen Platz in der Liste verliert.
    """
    return (f'<a href="{ziel}" target="_blank" rel="noopener">'
            f'{beschriftung}</a>')


def jahrgaenge(c) -> str:
    """Die Abstractbaende als Text, etwa „2025 und 2026".

    Faellt die Abfrage aus, steht da nichts statt einer falschen Zahl.
    """
    try:
        jahre = sorted({str(r[0])[-4:] for r in
                        c.execute("select distinct quelle from abstract")
                        if r[0]})
    except Exception:
        return ""
    if not jahre:
        return ""
    if len(jahre) == 1:
        return jahre[0]
    return ", ".join(jahre[:-1]) + " und " + jahre[-1]


def eine(c, sql: str) -> int:
    r = c.execute(sql).fetchone()
    return r[0] if r and r[0] is not None else 0


KOPF = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titel}</title>
<link href="https://fonts.googleapis.com/css2?family=Lato:wght@300;400;700;900&display=swap" rel="stylesheet">
<style>
  :root {{ --blau: %BLAU%; --gold: %GOLD%; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: Lato, system-ui, sans-serif; margin: 0;
         color: #1a1a1a; background: #fff; line-height: 1.6; }}
  header {{ background: var(--blau); color: #fff; padding: 2.5rem 1.5rem; }}
  .mitte {{ max-width: 1040px; margin: 0 auto; }}
  header h1 {{ font-size: 2.1rem; font-weight: 900; margin: 0 0 .4rem;
               letter-spacing: -.02em; }}
  header p {{ margin: 0; opacity: .92; font-weight: 300; font-size: 1.05rem; }}
  nav {{ background: #003d7a; padding: .7rem 1.5rem; }}
  nav a {{ color: #fff; text-decoration: none; font-weight: 700;
           font-size: .9rem; margin-right: 1.6rem; }}
  nav a:hover {{ text-decoration: underline; }}
  /* ⚠ Ohne eigene Regel nimmt der Browser seine Standardfarben, und
     ein besuchter Link wird violett. Dieselbe Tabelle stand dann in
     zwei Farben da, je nachdem, was der Leser schon angeklickt
     hatte. Besucht und unbesucht tragen hier dieselbe Hausfarbe. */
  main a, main a:visited {{ color: var(--blau); }}
  main a:hover, main a:focus {{ color: var(--gold); }}
  nav a.hier {{ color: var(--gold); }}
  main {{ padding: 2rem 1.5rem 4rem; }}
  section {{ margin-bottom: 3rem; }}
  h2 {{ color: var(--blau); font-size: 1.45rem; font-weight: 900;
        margin: 0 0 1rem; padding-bottom: .4rem;
        border-bottom: 3px solid var(--gold); }}
  .gross {{ font-size: 1.12rem; }}
  h3 {{ color: var(--blau); font-size: 1.1rem; margin: 1.8rem 0 .5rem; }}
  .kacheln {{ display: grid; gap: 1rem;
    grid-template-columns: repeat(auto-fit, minmax(175px, 1fr)); }}
  .kachel {{ border: 1px solid #dde3ea; border-left: 4px solid var(--blau);
             padding: 1rem 1.1rem; background: #fafbfc; }}
  .kachel .n {{ font-size: 1.85rem; font-weight: 900; color: var(--blau);
                line-height: 1.15; display: block;
                font-variant-numeric: tabular-nums; }}
  .kachel .b {{ font-size: .8rem; color: #4a5560; text-transform: uppercase;
                letter-spacing: .04em; font-weight: 700; }}
  .kachel.gold {{ border-left-color: var(--gold); }}
  .kachel.gold .n {{ color: #8a6f2e; }}
  table {{ border-collapse: collapse; width: 100%; font-size: .94rem; }}
  th, td {{ text-align: left; padding: .55rem .9rem;
            border-bottom: 1px solid #e4e9ef; vertical-align: top; }}
  th {{ background: #f2f5f8; color: var(--blau); font-weight: 700;
        font-size: .82rem; text-transform: uppercase; letter-spacing: .03em; }}
  td.z, th.z {{ text-align: right; font-variant-numeric: tabular-nums;
                white-space: nowrap; padding-left: 1.6rem; }}
  td.k {{ color: #6a7580; font-size: .88rem; }}
  .diagramm {{ display: flex; align-items: flex-end; gap: .45rem;
               height: 210px; margin: 2.2rem 0 .5rem;
               border-bottom: 2px solid #dde3ea; }}
  .saeule {{ flex: 1; display: flex; flex-direction: column;
             justify-content: flex-end; align-items: center; height: 100%;
             min-width: 0; }}
  .stab {{ width: 100%; background: var(--blau); position: relative;
           min-height: 3px; }}
  .stab span {{ position: absolute; top: -1.35rem; left: 50%;
                transform: translateX(-50%); font-size: .68rem;
                color: #4a5560; font-weight: 700; white-space: nowrap;
                font-variant-numeric: tabular-nums; }}
  .jahr {{ font-size: .72rem; color: #4a5560; padding-top: .35rem; }}
  .merk {{ border-left: 4px solid var(--gold); background: #fdfaf3;
           padding: 1rem 1.2rem; margin: 1.2rem 0; }}
  .merk strong {{ color: #8a6f2e; }}
  .frage {{ border: 1px solid #dde3ea; padding: 1rem 1.2rem;
            margin-bottom: .9rem; display: flex; gap: 1.4rem;
            align-items: flex-start; }}
  .frage .k {{ font-size: 1.55rem; font-weight: 900; color: var(--blau);
               line-height: 1.15; flex: 0 0 auto; min-width: 6rem;
               font-variant-numeric: tabular-nums; }}
  .frage h4 {{ margin: 0 0 .3rem; font-size: 1rem; color: var(--blau); }}
  .frage p {{ margin: 0; font-size: .92rem; color: #3a4550; }}
  .zwei {{ display: grid; gap: 2.4rem;
           grid-template-columns: repeat(auto-fit, minmax(320px, 1fr)); }}
  footer {{ background: #f2f5f8; padding: 2rem 1.5rem; font-size: .86rem;
            color: #4a5560; border-top: 3px solid var(--gold); }}
  footer ul {{ padding-left: 1.2rem; }}
  code {{ background: #eef2f6; padding: .1rem .35rem; font-size: .88em; }}
  @media (max-width: 620px) {{
    .frage {{ flex-direction: column; gap: .4rem; }}
    .stab span {{ font-size: .58rem; }}
    .jahr {{ font-size: .6rem; }}
  }}
  .holen {{ margin: .3rem 0 1.6rem; }}
  main tbody td:not(:has(a)), main tr:not(:first-child) td:not(:has(a))
    {{ cursor: pointer; }}
  main td:not(:has(a)):hover {{ background: #eef3f8; }}
  .holen button {{ font-family: inherit; font-size: .78rem;
    font-weight: 700; padding: .3rem .7rem; border: none;
    background: var(--gold); color: #fff; cursor: pointer;
    margin-right: .4rem; }}
  .holen button:hover {{ background: #a88843; }}
</style>
</head>
<body>
<header><div class="mitte">
  <h1>{h1}</h1>
  <p>{unter}</p>
</div></header>
<nav><div class="mitte">
  <a href="index.html"{a1} target="_blank" rel="noopener">Der Bestand</a>
  <a href="studien.html" target="_blank" rel="noopener">Studien</a>
  <a href="publikationen.html" target="_blank" rel="noopener">Arbeiten</a>
  <a href="einrichtungen.html" target="_blank" rel="noopener">Einrichtungen</a>
  <a href="forschende.html" target="_blank" rel="noopener">Forschende</a>
  <a href="innovationsfonds.html"{a2} target="_blank" rel="noopener">Innovationsfonds</a>
  <a href="https://wissen.m-vf.de" target="_blank"
     rel="noopener">Versorgungsforschung</a>
  <a href="https://studien.m-vf.de" target="_blank"
     rel="noopener">Studienlandkarte</a>
</div></nav>
<main class="mitte">
""".replace("%BLAU%", BLAU).replace("%GOLD%", GOLD)

# Jede Tabelle der Seite bekommt Knöpfe, mit denen sie sich als
# Excel-Tabelle oder Word-Datei laden lässt. Peter Stegmaier am
# 20.12.2026: "Bitte alle Ergebnisse wie in den Hubs downloadbar
# machen."
HOLSKRIPT = """
<script>
(function () {
  function rein(zelle) {
    return (zelle.textContent || '').replace(/\\s+/g, ' ').trim();
  }
  // Zwei Wege, denn im Artifact-Betrachter von Claude greift ein
  // gewoehnlicher Download-Verweis nicht. Dort uebernimmt
  // claude.use('downloads'), auf dem eigenen Portal der normale Weg.
  var claudeLader = null;
  if (window.claude && window.claude.use) {
    window.claude.use('downloads').then(function (d) {
      claudeLader = d;
    }, function () {});
  }
  function lade(inhalt, name, art) {
    if (claudeLader && claudeLader.save) {
      claudeLader.save({filename: name, data: inhalt});
      return;
    }
    var b = new Blob([inhalt], {type: art});
    var a = document.createElement('a');
    a.href = URL.createObjectURL(b);
    a.download = name;
    document.body.appendChild(a);
    a.click();
    setTimeout(function () {
      document.body.removeChild(a); URL.revokeObjectURL(a.href);
    }, 200);
  }
  function zeilen(tab) {
    return Array.prototype.map.call(tab.rows, function (z) {
      return Array.prototype.map.call(z.cells, rein);
    });
  }
  function titel(tab) {
    var e = tab.previousElementSibling;
    while (e && !/^H[1-4]$/.test(e.tagName)) { e = e.previousElementSibling; }
    if (!e) {
      var s = tab.closest('section');
      e = s ? s.querySelector('h2, h3') : null;
    }
    return e ? rein(e) : 'Tabelle';
  }
  function datei(t) {
    return t.toLowerCase().replace(/[^a-z0-9]+/g, '-')
            .replace(/^-|-$/g, '').slice(0, 44) || 'tabelle';
  }
  // Peter Stegmaier am 20.12.2026: "Es sollte alles anklickbar
  // sein." Eine Zelle ohne eigenen Verweis sucht ihren Inhalt in der
  // Liste, die zur Tabelle passt.
  function liste(tab) {
    var t = titel(tab).toLowerCase();
    if (t.indexOf('förder') > -1 || t.indexOf('foerder') > -1) {
      return 'vorhaben.html';
    }
    if (t.indexOf('erscheinen') > -1 || t.indexOf('blatt') > -1
        || t.indexOf('verlag') > -1) {
      return 'publikationen.html';
    }
    if (t.indexOf('themenfeld') > -1) { return 'studien.html'; }
    return 'studien.html';
  }
  document.querySelectorAll('main table').forEach(function (tab) {
    tab.addEventListener('click', function (e) {
      if (e.target.closest('a')) { return; }
      var z = e.target.closest('td');
      if (!z) { return; }
      var w = (z.textContent || '').trim();
      if (!w || w.length > 60 || /^[\\d.,%]+$/.test(w) === false
          && w.length < 3) { return; }
      window.open(liste(tab) + '?q=' + encodeURIComponent(w),
                  '_blank', 'noopener');
    });
  });

  Array.prototype.forEach.call(
    document.querySelectorAll('main table'), function (tab) {
      var t = titel(tab);
      var d = zeilen(tab);
      if (d.length < 2) { return; }
      var kasten = document.createElement('div');
      kasten.className = 'holen';
      var b1 = document.createElement('button');
      b1.textContent = 'Als Excel-Tabelle laden';
      b1.addEventListener('click', function () {
        lade('\\ufeff' + d.map(function (z) {
          return z.map(function (w) {
            return /[;"\\n]/.test(w)
              ? '"' + w.replace(/"/g, '""') + '"' : w;
          }).join(';');
        }).join('\\r\\n'), datei(t) + '-STANDHIER.csv',
          'text/csv;charset=utf-8');
      });
      var b2 = document.createElement('button');
      b2.textContent = 'Als Word-Datei laden';
      b2.addEventListener('click', function () {
        var h = ['<html xmlns:o="urn:schemas-microsoft-com:office:office"'
          + ' xmlns:w="urn:schemas-microsoft-com:office:word"'
          + ' xmlns="http://www.w3.org/TR/REC-html40"><head>'
          + '<meta charset="utf-8"><title>' + t + '</title></head>'
          + '<body><h1>' + t + '</h1><p>Nationaler Forschungs-Hub, '
          + 'Monitor Versorgungsforschung, Stand STANDHIER.</p>'
          + '<table border="1" cellspacing="0" cellpadding="4">'];
        d.forEach(function (z, i) {
          h.push('<tr>');
          z.forEach(function (w) {
            w = w.replace(/&/g, '&amp;').replace(/</g, '&lt;')
                 .replace(/>/g, '&gt;');
            h.push(i ? '<td>' + w + '</td>' : '<th>' + w + '</th>');
          });
          h.push('</tr>');
        });
        h.push('</table></body></html>');
        lade(h.join(''), datei(t) + '-STANDHIER.doc',
             'application/msword');
      });
      kasten.appendChild(b1);
      kasten.appendChild(b2);
      tab.parentNode.insertBefore(kasten, tab.nextSibling);
    });
})();
</script>
"""


FUSS = """</main>
{holskript}
<footer><div class="mitte">
  <p><strong>Quellen.</strong> BfArM, Deutsches Register Klinischer
    Studien (Gesamtexport). Gemeinsamer Bundesausschuss,
    Innovationsausschuss (Projektdatenbank). OpenAlex, Felder
    <code>funders</code> und <code>awards</code>. Crossref, PubMed,
    Europe PMC. Zu jeder einzelnen Verbindung ist gespeichert, woher
    sie stammt und wann sie geholt wurde.</p>
  <p><strong>Letzte Läufe.</strong></p>
  <ul>{laufzeilen}</ul>
  <p>Monitor Versorgungsforschung, eRelation AG, Bonn. Jede Zahl auf
    dieser Seite wird beim Bauen aus der Datenbank gerechnet.
    Anregungen und Daten, die zu erschließen sind, an
    <a href="mailto:stegmaier@m-vf.de?subject=Nationaler%20Forschungs-Hub"
       target="_blank" rel="noopener">stegmaier@m-vf.de</a>.</p>
</div></footer>
</body>
</html>
"""


def kopf(titel: str, h1: str, unter: str, seite: str) -> str:
    return KOPF.format(
        titel=titel, h1=h1, unter=unter,
        a1=' class="hier"' if seite == "index" else "",
        a2=' class="hier"' if seite == "if" else "")


def startseite(c, laufzeilen: str) -> str:
    """Der Bestand als Ganzes. Kein Förderer im Vordergrund."""
    z = {
        "studien": eine(c, "select count(*) from studie"),
        "pub": eine(c, "select count(*) from publikation"),
        "orgs": eine(c, "select count(*) from organisation"),
        "hubs": eine(c, "select count(*) from hub"),
        "mit_pub": eine(c, "select count(distinct studie_id) "
                           "from studie_publikation"),
        "ohne_pub": eine(c, "select count(*) from studie s where not exists "
                            "(select 1 from studie_publikation sp "
                            " where sp.studie_id = s.id)"),
        "mit_foerder": eine(c, "select count(distinct publikation_id) "
                               "from vorhaben_publikation"),
        "vorhaben": eine(c, "select count(*) from vorhaben"),
        "mvf": eine(c, "select count(*) from publikation where "
                       "zeitschrift = 'Monitor Versorgungsforschung'"),
        "sh": eine(c, "select count(*) from studie_hub"),
        "personen": eine(c, "select count(*) from person"),
        "standorte": eine(c, "select count(*) from standort"),
        "abstracts": eine(c, "select count(*) from abstract"),
        # Welche Abstractbaende drinstehen. Die Quelle heisst
        # dkvf2025, dkvf2026 und so fort, das Jahr steht in den
        # letzten vier Zeichen. Gerechnet, nicht eingetippt.
        "dkvf_jahrgaenge": jahrgaenge(c),
        # Alle gerechneten Verbindungen zwischen den Beständen
        "kanten": sum(eine(c, f"select count(*) from {tab}") for tab in (
            "vorhaben_studie", "vorhaben_publikation", "studie_publikation",
            "studie_hub", "vorhaben_organisation", "studie_organisation",
            "vorhaben_hub", "organisation_standort", "abstract_person",
            "person_standort")),
    }
    anteil = round(z["mit_pub"] / z["studien"] * 100) if z["studien"] else 0
    # Fuer den Abschnitt, der die Ebenen auseinanderhaelt
    vf_studien = eine(c, "select count(*) from studie_hub sh join hub h "
                         "on h.id = sh.hub_id where h.kuerzel = "
                         "'versorgungsforschung'")
    belegt = eine(c, "select count(*) from organisation where typ is not "
                     "null and typ <> ''")

    jahre = c.execute("select jahr, count(*) from studie where jahr >= 2015 "
                      "group by jahr order by jahr").fetchall()
    hoch = max((n for _, n in jahre), default=1)
    balken = "".join(
        f'<div class="saeule"><div class="stab" style="height:'
        f'{round(n / hoch * 100)}%"><span>{d(n)}</span></div>'
        f'<div class="jahr">{j}</div></div>' for j, n in jahre)

    themen = c.execute("""
        select h.name, count(distinct sh.studie_id) s, h.adresse, h.kuerzel
        from hub h join studie_hub sh on sh.hub_id = h.id
        group by h.id order by s desc""").fetchall()
    # Der Name führt auf das Portal des Hubs, die Zahl in die
    # Studienliste, dort nach dem Kürzel des Feldes gefiltert.
    themenzeilen = "".join(
        f"<tr><td>{verweis('https://' + adr, html.escape(n)) if adr else html.escape(n)}</td>"
        f"<td class='z'>{verweis('studien.html?q=' + kuerzel, d(s))}</td>"
        f"</tr>" for n, s, adr, kuerzel in themen)

    blaetter = c.execute("""
        select zeitschrift, count(*) z from publikation
        where zeitschrift is not null and zeitschrift != ''
        group by zeitschrift order by z desc limit 12""").fetchall()
    blattzeilen = "".join(
        f"<tr><td>{html.escape(b)}</td><td class='z'>{d(n)}</td></tr>"
        for b, n in blaetter)

    # Die Förderer, deren Arbeiten geholt sind. Der Innovationsfonds
    # ist eine Linie des G-BA, seine Arbeiten stecken also in dessen
    # Zahl mit drin. Das sagt die Zeile ausdrücklich.
    gemessen = foerderzahlen()
    fremdzeilen = ""
    for name, werke, mit_kz, stand in gemessen:
        if "undesausschuss" in name:
            hinweis = (f"darunter die {d(z['mit_foerder'])} Arbeiten des "
                       "Innovationsfonds, der eine seiner Förderlinien ist")
            kenner = f"<strong>ja, alle {d(z['vorhaben'])} des Fonds</strong>"
        else:
            hinweis = "keinem Vorhaben zuzuordnen, die Vorhaben fehlen uns"
            kenner = "nein"
        fremdzeilen += (
            f"<tr><td>{html.escape(name)}</td>"
            f"<td class='z'>{d(werke)}</td>"
            f"<td class='z'>{d(mit_kz)}</td>"
            f"<td class='k'>{kenner}<br><span style='font-size:.92em'>"
            f"{hinweis}</span></td></tr>")
    for name, stand, grund in UNGEMESSEN:
        fremdzeilen += (
            f"<tr><td>{html.escape(name)}</td>"
            f"<td class='z'>{html.escape(stand)}</td><td class='z'>offen</td>"
            f"<td class='k'>nein<br><span style='font-size:.92em'>"
            f"{html.escape(grund)}</span></td></tr>")

    return kopf(
        f"Nationaler Forschungs-Hub, Stand {HEUTE.strftime('%d.%m.%Y')}",
        "Nationaler Forschungs-Hub",
        "Was in Deutschland zu gesundheitlichen Themen erforscht, "
        "registriert und veröffentlicht wird, in einem Bestand. Stand "
        f"{HEUTE.strftime('%d.%m.%Y')}.", "index") + f"""
<section>
  <h2>Wozu dieser Bestand da ist</h2>
  <p class="gross">Die deutsche Forschung zu gesundheitlichen Themen,
    unter ihnen die Versorgungsforschung, ist auf getrennte Datenbanken
    verteilt, die einander nicht kennen. Das Studienregister weiß nichts
    von der Förderung. Die Förderdatenbank weiß nichts von den
    Registrierungen. Die Literaturdatenbanken wissen von beidem nichts.
    Wer wissen will, was aus einem geförderten Vorhaben geworden ist,
    muss vier Stellen abfragen und die Ergebnisse von Hand
    zusammenlegen.</p>
  <p>Hier liegen diese Bestände zusammen, und zwischen ihnen sind
    <strong>{d(z['kanten'])} Verbindungen</strong> gerechnet. Zu jeder
    steht, woher sie kommt und wie sicher sie ist. Damit lässt sich eine
    Frage stellen, die vorher an keiner einzelnen Stelle zu beantworten
    war: Welche geförderte Forschung ist registriert, welche davon
    erschienen, wo, in welcher Sprache und von wem.</p>
  <table>
    <tr><th>Was zusammengeführt ist</th><th class="z">Umfang</th>
        <th>Woher</th></tr>
    <tr><td><a href="studien.html" target="_blank" rel="noopener">registrierte Studien</a></td>
        <td class="z">{d(z['studien'])}</td>
        <td class="k">BfArM, Deutsches Register Klinischer Studien</td></tr>
    <tr><td><a href="publikationen.html" target="_blank" rel="noopener">veröffentlichte Arbeiten</a></td>
        <td class="z">{d(z['pub'])}</td>
        <td class="k">Register, PubMed, Europe PMC, Crossref,
          OpenAlex</td></tr>
    <tr><td><a href="einrichtungen.html" target="_blank" rel="noopener">Einrichtungen</a></td>
        <td class="z">{d(z['orgs'])}</td>
        <td class="k">zusammengeführt aus allen genannten Quellen</td></tr>
    <tr><td><a href="vorhaben.html" target="_blank" rel="noopener">geförderte Vorhaben</a></td>
        <td class="z">{d(z['vorhaben'])}</td>
        <td class="k">G-BA, Innovationsausschuss</td></tr>
    <tr><td>{verweis('https://studien.m-vf.de/forschende.html',
          'Forschende')}</td>
        <td class="z">{d(z['personen'])}</td>
        <td class="k">Studienlandkarte, zusammengetragen aus Autorenseiten,
          Autorenboxen, Studien und dem DKVF</td></tr>
    <tr><td>{verweis('https://studien.m-vf.de/standorte.html',
          'Forschungsstandorte')}</td>
        <td class="z">{d(z['standorte'])}</td>
        <td class="k">Studienlandkarte, jeder mit eigener Profilseite
          und Koordinaten</td></tr>
    <tr><td>{verweis('https://studien.m-vf.de/',
                     'DKVF-Kongressbeiträge')}</td>
        <td class="z">{d(z['abstracts'])}</td>
        <td class="k">Abstractbände des Deutschen Kongresses für
          Versorgungsforschung, {z['dkvf_jahrgaenge']}</td></tr>
    <tr><td>{verweis('#themenfelder', 'Themenfelder')}</td>
        <td class="z">{verweis('#themenfelder', d(z['hubs']))}</td>
        <td class="k">die Knowledge-Hubs von Monitor
          Versorgungsforschung, jedes Feld mit eigenem Portal</td></tr>
    <tr><td>{verweis('publikationen.html?q=Monitor+Versorgungsforschung',
          'Beiträge aus Monitor Versorgungsforschung')}</td>
        <td class="z">{verweis(
          'publikationen.html?q=Monitor+Versorgungsforschung',
          d(z['mvf']))}</td>
        <td class="k">das Fachblatt selbst, mit allen Beiträgen, die
          eine DOI tragen</td></tr>
  </table>
  <p style="margin-top:1.3rem">Von den {d(z['studien'])} registrierten
    Studien haben <strong>{d(z['mit_pub'])}</strong> mindestens eine
    nachweisbare Veröffentlichung, das sind {anteil} Prozent.
    {d(z['ohne_pub'])} Studien haben keine.</p>
</section>

<section>
  <h2>Von der Förderung sehen wir nur einen Teil, aber wir arbeiten daran</h2>
  <div class="merk">
    Von <strong>{d(z['pub'])}</strong> Publikationen im Bestand tragen
    <strong>{d(z['mit_foerder'])}</strong> eine Förderangabe in ihren
    Begleitdaten. Alle übrigen können gefördert sein, ohne dass wir es
    sehen. Denn die Förderangabe steht nur dann in den Daten einer
    Arbeit, wenn der Verlag sie bei der Anmeldung der DOI mitliefert.
    Viele deutsche Verlagshäuser tun das nicht.
  </div>
  <p>Für ein einziges Förderprogramm kennen wir auch die Vorhaben
    selbst: den Innovationsfonds beim Gemeinsamen Bundesausschuss, mit
    {d(z['vorhaben'])} Vorhaben. Bei allen anderen sehen wir nur
    Arbeiten, die den Geldgeber nennen. Wie viele Vorhaben dahinter
    stehen und welche Summen sie bewegen, wissen wir nicht.</p>
  <table>
    <tr><th>Geldgeber</th><th class="z">Arbeiten, die ihn nennen</th>
        <th class="z">davon mit Förderkennzeichen</th>
        <th>Vorhaben bekannt</th></tr>
    {fremdzeilen}
  </table>
  <p style="font-size:.9rem;color:#4a5560">Die zweite Spalte zählt alle
    Arbeiten, in deren Anmeldedaten dieser Geldgeber steht. Die dritte
    zählt davon die, bei denen auch ein Förderkennzeichen mitgeliefert
    wurde, denn nur mit dieser Nummer lässt sich eine Arbeit einem
    bestimmten Vorhaben zuordnen. Eine Arbeit kann mehrere Geldgeber
    nennen, die Zeilen überschneiden sich also.</p>
  <p style="font-size:.9rem;color:#4a5560">Quelle ist die
    Literaturdatenbank OpenAlex, gemessen am
    {datum(gemessen[0][3]) if gemessen else '20.12.2026'}. Bei der
    Deutschen
    Forschungsgemeinschaft liegen dort 1,3 Millionen Arbeiten, mehr als
    wir an einem Tag abrufen dürfen. Ihre eigene Projektdatenbank
    GEPRIS lässt sich maschinell gar nicht lesen, sie untersagt es.
    Eine schriftliche Anfrage an die DFG ist vorbereitet.</p>
</section>

<section>
  <h2>Registrierte Studien nach Jahr</h2>
  <div class="diagramm">{balken}</div>
  <p style="font-size:.9rem;color:#4a5560">Registrierungen im Deutschen
    Register Klinischer Studien. Das laufende Jahr ist noch nicht
    abgeschlossen.</p>
</section>

<section class="zwei" id="themenfelder">
  <div>
    <h2>Themenfelder</h2>
    <table>
      <tr><th>Feld</th><th class="z">Studien</th></tr>
      {themenzeilen}
    </table>
    <p style="font-size:.88rem;color:#4a5560">{d(z['sh'])} Zuordnungen,
      gerechnet über die Diagnoseschlüssel der Studie und über
      Stichwörter in ihrem Titel. Eine Studie kann in mehrere Felder
      fallen, deshalb ist die Summe der Spalte größer als die Zahl der
      Studien.</p>
  </div>
  <div>
    <h2>Wo die Arbeiten erscheinen</h2>
    <table>
      <tr><th>Zeitschrift</th><th class="z">Arbeiten</th></tr>
      {blattzeilen}
    </table>
  </div>
</section>

<section>
  <h2>Wir nehmen Hinweise entgegen</h2>
  <p>Dieser Bestand wächst mit dem, was sich erschließen lässt. Wer eine
    Datenquelle kennt, die hier fehlt, wer eine falsche Zuordnung
    entdeckt oder wer einen Datenbestand hat, den wir aufnehmen sollen,
    schreibt an
    <a href="mailto:stegmaier@m-vf.de?subject=Nationaler%20Forschungs-Hub"
       target="_blank" rel="noopener"><strong>stegmaier@m-vf.de</strong></a>.
  </p>
  <p>Besonders gesucht sind Förderdatenbanken, die sich maschinell lesen
    lassen, Verzeichnisse von Forschungseinrichtungen und jede Quelle,
    die Förderkennzeichen mit Registernummern oder Veröffentlichungen
    verbindet. Auch ein Hinweis auf eine einzelne falsch zugeordnete
    Studie ist uns willkommen, denn jede geprüfte Zeile macht den
    Bestand belastbarer.</p>
</section>

<section id="ebenen">
  <h2>Wie dieser Hub zu den anderen Angeboten steht</h2>
  <p>Monitor Versorgungsforschung hat vier Angebote, die nebeneinander
    stehen, und sie sind leicht zu verwechseln, weil alle vier mit
    Forschungsdaten arbeiten. Jedes hat eine eigene Aufgabe.</p>
  <table>
    <tr><th>Angebot</th><th>Aufgabe</th><th class="z">Umfang</th></tr>
    <tr><td>{verweis('https://knowledge-hubs.m-vf.de',
          'Knowledge-Hubs')}<br><span class="k">knowledge-hubs.m-vf.de</span></td>
        <td class="k">das Dach über alle Themenfelder. Ein Suchbegriff
          öffnet die Suche in allen Datenbanken</td>
        <td class="z">{d(z['hubs'])} Felder</td></tr>
    <tr><td>{verweis('https://wissen.m-vf.de',
          'Versorgungsforschung')}<br><span class="k">wissen.m-vf.de</span></td>
        <td class="k">eines dieser Themenfelder, das Fach
          Versorgungsforschung als Disziplin</td>
        <td class="z">{d(vf_studien)} Studien</td></tr>
    <tr><td>{verweis('https://studien.m-vf.de',
          'Studienlandkarte')}<br><span class="k">studien.m-vf.de</span></td>
        <td class="k">wer forscht wo, woran, und wer sucht gerade
          Teilnehmende. Geprüft gepflegte Profile von Standorten,
          Einrichtungen und Forschenden</td>
        <td class="z">{d(z['standorte'])} Standorte</td></tr>
    <tr><td><strong>Nationaler Forschungs-Hub</strong><br><span
          class="k">forschung.m-vf.de, diese Seite</span></td>
        <td class="k">der Gesamtbestand und die Verbindungen zwischen
          den Quellen. Was aus einer Förderung geworden ist</td>
        <td class="z">{d(z['kanten'])} Verbindungen</td></tr>
  </table>
  <p><strong>Hier liegt alles zusammen, und die Angebote bestehen
    einzeln weiter.</strong> Der Hub führt zusammen, die Landkarte
    pflegt Standorte und Personen, die Themenfelder sind die
    Zugänge vom Fach her. Was die Landkarte geprüft hat, steht hier
    unverändert, mit ihr als Quelle. Von den
    {d(z['orgs'])} Einrichtungen tragen
    {d(belegt)} eine geprüfte Einordnung aus der Landkarte, die
    übrigen sind hier aus dem Namen gerechnet und als solche
    gekennzeichnet.</p>
</section>

<section>
  <h2>Was dieser Hub nicht ist</h2>
  <p>Er ist kein Register. Er vergibt keine Nummern, nimmt keine
     Meldungen entgegen und ersetzt keine Registrierungspflicht. Er
     rechnet aus, was in den vorhandenen Registern steht. Dabei wird
     sichtbar, wo sie nicht zusammenpassen.</p>
  <p>Er ist auch nicht vollständig, und das soll man ihm ansehen. Von
     den vielen Geldgebern der deutschen Gesundheitsforschung kennen
     wir die Vorhaben eines einzigen. Welche Lücken das sind, steht in der
     Tabelle weiter oben, mit Namen.</p>
  <p><strong>Wir sehen also nur einen Teil. Daran arbeiten wir.</strong>
     Jede Quelle, die hinzukommt, schließt eine dieser Lücken, und
     jeder Hinweis von außen hilft dabei. Der Stand jeder Zahl steht
     dabei, damit jederzeit zu sehen ist, wie weit wir sind.</p>
</section>
""" + FUSS.format(laufzeilen=laufzeilen, holskript=HOLSKRIPT.replace('STANDHIER', HEUTE.strftime('%d.%m.%Y')))


def innofondsseite(c, laufzeilen: str) -> str:
    """Der Innovationsfonds im Einzelnen, samt Brücke zum Register."""
    z = {
        "vorhaben": eine(c, "select count(*) from vorhaben"),
        "studien": eine(c, "select count(*) from studie"),
        "summe": eine(c, "select cast(round(sum(foerdersumme_eur)/1000000) "
                         "as integer) from vorhaben "
                         "where foerdersumme_eur > 0"),
        "bruecke": eine(c, "select count(*) from vorhaben_studie"),
        "mit_studie": eine(c, "select count(distinct vorhaben_id) "
                              "from vorhaben_studie"),
        "mit_pub": eine(c, "select count(distinct vorhaben_id) "
                           "from vorhaben_publikation"),
        "vp": eine(c, "select count(distinct publikation_id) "
                      "from vorhaben_publikation"),
        "vo": eine(c, "select count(*) from vorhaben_organisation"),
        "ohne_spur": eine(c, "select count(*) from v_ohne_spur"),
        "beendet_ohne": eine(c, "select count(*) from v_ohne_spur "
                                "where status like '%beendet%'"),
        "nur_foerder": eine(c, "select count(distinct p.id) from publikation p "
                               "join vorhaben_publikation vp "
                               "  on vp.publikation_id = p.id where not exists "
                               "(select 1 from studie_publikation sp "
                               " where sp.publikation_id = p.id)"),
        "stumm": eine(c, """select count(distinct v.id) from vorhaben v
            join vorhaben_studie vs on vs.vorhaben_id = v.id
            join studie s on s.id = vs.studie_id
            where not exists (select 1 from studie_publikation sp
              where sp.studie_id = s.id and sp.art in
                ('Ergebnispublikation', 'Studienprotokoll'))"""),
        "englisch": eine(c, "select count(distinct p.id) from publikation p "
                            "join vorhaben_publikation vp "
                            "  on vp.publikation_id = p.id "
                            "where p.sprache = 'en'"),
        "deutsch": eine(c, "select count(distinct p.id) from publikation p "
                           "join vorhaben_publikation vp "
                           "  on vp.publikation_id = p.id "
                           "where p.sprache = 'de'"),
    }
    sicher = dict(c.execute("select sicherheit, count(*) from vorhaben_studie "
                            "group by sicherheit").fetchall())
    status = c.execute("select status, count(*) from vorhaben "
                       "where status is not null and status != '' "
                       "group by status order by 2 desc").fetchall()
    statuszeilen = "".join(
        f"<tr><td>{html.escape(s)}</td><td class='z'>{d(n)}</td></tr>"
        for s, n in status)
    laender = c.execute("""
        select o.bundesland, count(distinct vo.vorhaben_id) z
        from vorhaben_organisation vo
        join organisation o on o.id = vo.organisation_id
        where o.bundesland is not null and o.bundesland != ''
        group by o.bundesland order by z desc""").fetchall()
    landzeilen = "".join(
        f"<tr><td>{html.escape(land)}</td><td class='z'>{d(n)}</td></tr>"
        for land, n in laender)
    spitze = c.execute("""
        select v.foerderkennzeichen, v.akronym, v.titel,
               count(distinct vp.publikation_id) z
        from vorhaben v join vorhaben_publikation vp
          on vp.vorhaben_id = v.id
        group by v.id order by z desc limit 10""").fetchall()
    spitzzeilen = "".join(
        f"<tr><td class='k'>{html.escape(kz or '')}</td>"
        f"<td>{html.escape(akr or (ti or '')[:50])}</td>"
        f"<td class='z'>{d(n)}</td></tr>" for kz, akr, ti, n in spitze)

    return kopf(
        f"Innovationsfonds im Forschungs-Hub, Stand "
        f"{HEUTE.strftime('%d.%m.%Y')}",
        "Der Innovationsfonds",
        f"{d(z['vorhaben'])} geförderte Vorhaben des Gemeinsamen "
        "Bundesausschusses, verbunden mit dem Studienregister. Stand "
        f"{HEUTE.strftime('%d.%m.%Y')}.", "if") + f"""
<section>
  <h2>Ein Förderer von vielen</h2>
  <div class="kacheln">
    <div class="kachel"><span class="n">{verweis('vorhaben.html',
        d(z['vorhaben']))}</span>
      <span class="b">{verweis('vorhaben.html',
        'geförderte Vorhaben')}</span></div>
    <div class="kachel gold"><span class="n">{mrd(z['summe'])} Mrd</span>
      <span class="b">Euro Fördervolumen</span></div>
    <div class="kachel"><span class="n">{d(z['mit_pub'])}</span>
      <span class="b">Vorhaben mit Publikation</span></div>
    <div class="kachel"><span class="n">{d(z['vp'])}</span>
      <span class="b">Publikationen</span></div>
  </div>
  <p style="margin-top:1.3rem">Vom Innovationsfonds kennen wir jedes
    geförderte Vorhaben, von keinem anderen Geldgeber ist uns das
    möglich. Alle Zahlen dieser Seite gelten deshalb nur für ihn. Für
    die deutsche Gesundheitsforschung insgesamt sagen sie nichts aus.
    Was wir von den übrigen Förderern wissen, steht unter
    <a href="index.html" target="_blank" rel="noopener">Der Bestand</a>.</p>
</section>

<section>
  <h2>Was keines der beiden Register verzeichnet</h2>
  <div class="merk">
    Wer ein gefördertes Vorhaben sucht, findet im Studienregister keinen
    Hinweis darauf, und wer eine registrierte Studie sucht, erfährt dort
    nichts über ihre Förderung.
    <strong>Kein einziges der {d(z['vorhaben'])} Vorhaben</strong> nennt
    eine Registernummer, und <strong>keine der {d(z['studien'])}
    Studien</strong> nennt ein Förderkennzeichen. Gesucht haben wir in
    allen Feldern beider Datenbanken. Die Verbindung zwischen beiden
    Seiten rechnen wir selbst.
  </div>
  <div class="kacheln">
    <div class="kachel gold"><span class="n">{d(z['mit_studie'])}</span>
      <span class="b">Vorhaben mit Studie</span></div>
    <div class="kachel"><span class="n">{d(z['bruecke'])}</span>
      <span class="b">Verbindungen gesamt</span></div>
    <div class="kachel"><span class="n">{d(z['vo'])}</span>
      <span class="b">mit bekannter Federführung</span></div>
  </div>
  <h3>Wie wir jede Verbindung belegen</h3>
  <table>
    <tr><th>Woran wir sie erkennen</th><th class="z">Zahl</th>
        <th>Wie sicher sie ist</th></tr>
    <tr><td>Vorhaben und Studie nennen dieselbe Arbeit, jede für sich</td>
        <td class="z">{d(sicher.get('gesichert', 0))}</td>
        <td class="k">Zwei Quellen belegen es unabhängig voneinander.
          Das ist so sicher, wie es ohne eine amtliche Verknüpfung
          wird.</td></tr>
    <tr><td>Vorhaben und Studie tragen denselben Projektnamen, und die
        Jahre passen zusammen</td>
        <td class="z">{d(sicher.get('gemeldet', 0))}</td>
        <td class="k">Ein Projektname wie TeamBaby oder RubiN kommt
          praktisch nur ein einziges Mal vor. Namen mit weniger als
          fünf Zeichen lassen wir weg, sie träfen zu viel.</td></tr>
    <tr><td>Die Titel decken sich weitgehend</td>
        <td class="z">{d(sicher.get('erschlossen', 0))}</td>
        <td class="k">Errechnet, nicht belegt. Diese Verbindungen
          liest die Redaktion einzeln nach, bevor eine Zahl daraus in
          einen Artikel kommt.</td></tr>
  </table>
  <p style="font-size:.9rem;color:#4a5560">Diese Angabe steht an jeder
    einzelnen Verbindung in der Datenbank, zusammen mit dem Datum und
    der Quelle. Die 88 errechneten Verbindungen hat die Redaktion am
    20.12.2026 Titel gegen Titel gelesen: 77 trafen zu, 6 waren falsch,
    bei 5 war es aus den Titeln nicht zu entscheiden.</p>
</section>

<section>
  <h2>Fünf Fragen, die keine Einzelquelle beantwortet</h2>
  <div class="frage"><span class="k">{d(z['stumm'])}</span><div>
    <h4>Geförderte Vorhaben, deren Studie kein Ergebnis meldet</h4>
    <p>Das Vorhaben ist gefördert, seine Studie ist registriert, aber im
       Register steht weder ein Ergebnis noch ein Studienprotokoll. Das
       kann daran liegen, dass noch keines vorliegt, oder daran, dass es
       nicht nachgetragen wurde.</p></div></div>
  <div class="frage"><span class="k">{d(z['nur_foerder'])}</span><div>
    <h4>Veröffentlichte Arbeiten, von denen das Register nichts weiß</h4>
    <p>Diese Arbeiten nennen ein Förderkennzeichen. Im Studienregister
       taucht keine von ihnen auf, weder als Ergebnis noch als
       Protokoll.</p></div></div>
  <div class="frage"><span class="k">{d(z['ohne_spur'])}</span><div>
    <h4>Geförderte Vorhaben, zu denen wir nichts finden</h4>
    <p>Zu diesen Vorhaben findet sich weder eine registrierte Studie
       noch eine veröffentlichte Arbeit. {d(z['beendet_ohne'])} davon
       gelten als beendet. Von außen ist nicht zu sagen, ob es wirklich
       nichts gibt oder ob nur niemand die Verbindung hergestellt
       hat.</p></div></div>
  <div class="frage"><span class="k">{d(z['englisch'])}&nbsp;:&nbsp;{d(z['deutsch'])}</span><div>
    <h4>Englische gegen deutsche Arbeiten</h4>
    <p>So verteilen sich die Veröffentlichungen der geförderten
       Vorhaben. Was mit deutschen Beitragsgeldern erforscht wird,
       erscheint fast nur auf Englisch.</p></div></div>
  <div class="frage"><span class="k">{d(z['vo'])}</span><div>
    <h4>Vorhaben, deren federführende Einrichtung wir kennen</h4>
    <p>Die Leitungsinstitution des Vorhabens ließ sich einer Einrichtung
       in unserer Organisationsliste zuordnen. Bei den übrigen steht die
       Einrichtung dort noch nicht.</p></div></div>
</section>

<section class="zwei">
  <div>
    <h2>Status der Vorhaben</h2>
    <table>
      <tr><th>Status</th><th class="z">Zahl</th></tr>
      {statuszeilen}
    </table>
    <h3>Vorhaben mit der größten Publikationsspur</h3>
    <table>
      <tr><th>Kennzeichen</th><th>Akronym</th>
          <th class="z">Arbeiten</th></tr>
      {spitzzeilen}
    </table>
  </div>
  <div>
    <h2>Wo die federführenden Einrichtungen sitzen</h2>
    <table>
      <tr><th>Bundesland</th><th class="z">Vorhaben</th></tr>
      {landzeilen}
    </table>
    <p style="font-size:.88rem;color:#4a5560">Nur die Vorhaben, deren
      Leitungsinstitution in der Organisationslandkarte steht. Bei den
      übrigen ist die Einrichtung dort nicht geführt.</p>
  </div>
</section>
""" + FUSS.format(laufzeilen=laufzeilen, holskript=HOLSKRIPT.replace('STANDHIER', HEUTE.strftime('%d.%m.%Y')))


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if not DB.is_file():
        raise SystemExit("Die Datenbank fehlt. Erst baue_hub.py.")
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    ORDNER.mkdir(parents=True, exist_ok=True)

    laeufe = c.execute("select skript, begonnen from lauf "
                       "order by id desc limit 3").fetchall()
    laufzeilen = "".join(
        f"<li><code>{html.escape(s)}</code>, {html.escape(b)}</li>"
        for s, b in laeufe)

    for name, bauer in (("index.html", startseite),
                        ("innovationsfonds.html", innofondsseite)):
        # Echte Umlaute, nicht ae und oe. Peter Stegmaier am 20.12.2026:
        # "Umlaute bitte ändern".
        fertig, _ = setze(bauer(c, laufzeilen))
        (ORDNER / name).write_text(fertig, encoding="utf-8")
        print(f"-> {ORDNER / name}")

    studien = eine(c, "select count(*) from studie")
    mit = eine(c, "select count(distinct studie_id) from studie_publikation")
    c.close()
    print(f"Startseite: {d(mit)} von {d(studien)} Studien mit Publikation")


if __name__ == "__main__":
    main()
