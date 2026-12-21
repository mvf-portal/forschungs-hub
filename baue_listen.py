# -*- coding: utf-8 -*-
r"""Baut die Bestandslisten, auf die die Zahlen der Startseite zeigen.

Peter Stegmaier am 20.12.2026: „Wenn ich auf 22443 klicke passiert
nichts, Link zum Bestand wäre nett, auch bei allen anderen blauen
Zahlen."

Jede große Zahl der Ansicht bekommt eine eigene Seite mit den
dahinterliegenden Sätzen. Die Listen sind im Browser durchsuchbar und
sortierbar, ohne Server und ohne Nachladen.

## ⚠ Warum die Daten nicht als HTML-Tabelle im Quelltext stehen

Der erste Versuch schrieb jede Zeile als fertiges `<tr>`. Bei 22.443
Studien waren das 539 Bytes je Zeile und 11,6 MB Datei, und der Browser
musste 22.443 Zeilen aufbauen, bevor überhaupt etwas zu sehen war.

Jetzt stehen die Daten als knappe Felderliste in der Seite, und
angezeigt werden immer nur die ersten 200 Treffer. Das Ergebnis ist
ein Viertel so groß und sofort da.

  py -I baue_listen.py

Ausgabe: docs\studien.html, docs\publikationen.html,
         docs\einrichtungen.html, docs\vorhaben.html
"""
from __future__ import annotations

import datetime
import html
import json
import pathlib
import re
import sqlite3
import sys

# ⚠ py -I nimmt den Skriptordner aus sys.path. Ohne diese Zeile findet
# der Import das Nachbarmodul nicht.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from gattung import gattung, sortierschluessel  # noqa: E402
from umlaute import setze  # noqa: E402

HIER = pathlib.Path(__file__).resolve().parent
DB = HIER / "db" / "forschungs-hub.sqlite"
ORDNER = HIER / "docs"
HEUTE = datetime.date.today()

# Die Projektseiten des Innovationsfonds-Radars. Das Radar hat unter
# /projekt/<slug>/ eine Seite je Vorhaben, der Slug ist das
# kleingeschriebene Akronym.
RADAR_ORDNER = HIER.parent / "innofonds-portal" / "projekt"
RADAR = ({p.name for p in RADAR_ORDNER.iterdir() if p.is_dir()}
         if RADAR_ORDNER.is_dir() else set())
RADAR_ADRESSE = "https://innofonds.m-vf.de/projekt/"
# Die Projektseiten des Fonds beim Gemeinsamen Bundesausschuss
GBA = "https://innovationsfonds.g-ba.de/"
ZEIGEN = 200  # so viele Treffer stehen gleichzeitig in der Tabelle


def d(zahl) -> str:
    return f"{zahl:,}".replace(",", ".")


def radar_slug(akronym: str, quelle_url: str) -> str:
    """Gibt den Slug der Projektseite im Innovationsfonds-Radar.

    Gemessen am 20.12.2026: 857 der 861 Akronyme treffen eine
    Projektseite, der Umweg ueber quelle_url trifft 845. Deshalb
    zuerst das Akronym, dann die URL. Was keinen Treffer hat, bekommt
    keinen Verweis, denn ein toter Link ist schlechter als keiner.
    """
    k = (akronym or "").lower()
    for alt, neu in (("ä", "ae"), ("ö", "oe"),
                     ("ü", "ue"), ("ß", "ss")):
        k = k.replace(alt, neu)
    k = re.sub(r"[^a-z0-9]+", "-", k).strip("-")
    if k and k in RADAR:
        return k
    m = re.match(r"/projekte/(.+)\.\d+$", quelle_url or "")
    if m and m.group(1) in RADAR:
        return m.group(1)
    return ""


def t(wert) -> str:
    """Ein Feld als Text, ohne None."""
    return "" if wert is None else str(wert)


RAHMEN = """<!DOCTYPE html>
<html lang="de">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{titel}</title>
<link href="https://fonts.googleapis.com/css2?family=Lato:wght@300;400;700;900&display=swap" rel="stylesheet">
<style>
  :root {{ --blau: #0051A1; --gold: #BE9E53; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: Lato, system-ui, sans-serif; margin: 0;
         color: #1a1a1a; background: #fff; line-height: 1.55; }}
  header {{ background: var(--blau); color: #fff;
            padding: 2rem 1.5rem 1.6rem; }}
  .mitte {{ max-width: 1240px; margin: 0 auto; }}
  header h1 {{ font-size: 1.8rem; font-weight: 900; margin: 0 0 .3rem; }}
  header p {{ margin: 0; opacity: .92; font-weight: 300; }}
  nav {{ background: #003d7a; padding: .7rem 1.5rem; }}
  nav a {{ color: #fff; text-decoration: none; font-weight: 700;
           font-size: .88rem; margin-right: 1.4rem;
           display: inline-block; }}
  nav a:hover {{ text-decoration: underline; }}
  nav a.hier {{ color: var(--gold); }}
  main {{ padding: 1.6rem 1.5rem 4rem; }}
  .leiste {{ display: flex; gap: 1rem; flex-wrap: wrap;
             align-items: center; margin-bottom: 1.1rem; }}
  input[type=search] {{ font-family: inherit; font-size: 1rem;
    padding: .6rem .9rem; border: 2px solid #dde3ea; min-width: 300px;
    flex: 1 1 300px; }}
  input[type=search]:focus {{ outline: none; border-color: var(--blau); }}
  .zaehler {{ color: #4a5560; font-size: .9rem; font-weight: 700; }}
  table {{ border-collapse: collapse; width: 100%; font-size: .9rem; }}
  th, td {{ text-align: left; padding: .45rem .7rem;
            border-bottom: 1px solid #e4e9ef; vertical-align: top; }}
  th {{ background: #f2f5f8; color: var(--blau); font-weight: 700;
        font-size: .78rem; text-transform: uppercase; position: sticky;
        top: 0; cursor: pointer; user-select: none; }}
  th:hover {{ background: #e6edf4; }}
  th.z, td.z {{ text-align: right; font-variant-numeric: tabular-nums;
                white-space: nowrap; }}
  td.k {{ color: #6a7580; font-size: .86rem; }}
  td.n {{ white-space: nowrap; }}
  tr:hover td {{ background: #fafbfc; }}
  a {{ color: var(--blau); }}
  .leer {{ padding: 2rem; text-align: center; color: #6a7580; }}
  .marke {{ display: inline-block; background: #e8eff7;
    color: var(--blau); font-size: .74rem; font-weight: 700;
    padding: .12rem .45rem; margin: 0 .25rem .2rem 0;
    white-space: nowrap; }}
  .felder {{ display: flex; gap: .3rem; flex-wrap: wrap;
             margin: 0 0 1.1rem; }}
  .felder button {{ font-family: inherit; font-size: .76rem;
    font-weight: 700; padding: .3rem .6rem; border: 1px solid #d5dde6;
    background: #fff; color: #4a5560; cursor: pointer; }}
  .felder button:hover {{ border-color: var(--blau);
                          color: var(--blau); }}
  .felder button.an {{ background: var(--blau); border-color: var(--blau);
                       color: #fff; }}
  .winke {{ color: #6a7580; font-size: .82rem; margin: 0 0 1rem; }}
  td {{ cursor: default; }}
  tbody td:not(:has(a)) {{ cursor: pointer; }}
  tbody td:not(:has(a)):hover {{ background: #eef3f8;
    box-shadow: inset 0 -2px 0 var(--gold); }}
  .marke {{ cursor: pointer; }}
  .marke:hover {{ background: var(--blau); color: #fff; }}
  .holen {{ display: flex; gap: .5rem; align-items: center;
            margin: 0 0 1rem; flex-wrap: wrap; }}
  .holen button {{ font-family: inherit; font-size: .82rem;
    font-weight: 700; padding: .42rem .9rem; border: none;
    background: var(--gold); color: #fff; cursor: pointer; }}
  .holen button:hover {{ background: #a88843; }}
  .holen span {{ color: #6a7580; font-size: .82rem; }}
  th::after {{ content: ' \2195'; opacity: .35; font-weight: 400; }}
  footer {{ background: #f2f5f8; padding: 1.6rem 1.5rem;
            font-size: .86rem; color: #4a5560;
            border-top: 3px solid var(--gold); }}
</style>
</head>
<body>
<header><div class="mitte">
  <h1>{h1}</h1>
  <p>{unter}</p>
</div></header>
<nav><div class="mitte">
  <a href="index.html" target="_blank" rel="noopener">Der Bestand</a>
  <a href="studien.html"{n1} target="_blank" rel="noopener">Studien</a>
  <a href="publikationen.html"{n2} target="_blank" rel="noopener">Arbeiten</a>
  <a href="einrichtungen.html"{n3} target="_blank" rel="noopener">Einrichtungen</a>
  <a href="forschende.html"{n5} target="_blank" rel="noopener">Forschende</a>
  <a href="innovationsfonds.html"{n4} target="_blank" rel="noopener">Innovationsfonds</a>
  <a href="https://wissen.m-vf.de" target="_blank"
     rel="noopener">Versorgungsforschung</a>
  <a href="https://studien.m-vf.de" target="_blank"
     rel="noopener">Studienlandkarte</a>
</div></nav>
<main class="mitte">
  <div class="leiste">
    <input type="search" id="suche" placeholder="{suchhinweis}"
           autocomplete="off">
    <span class="zaehler" id="zaehler"></span>
  </div>
  {felderleiste}
  <p class="winke">Jede Spalte lässt sich durch einen Klick auf ihre
    Überschrift sortieren, ein zweiter Klick dreht die Richtung um.
    Ein Klick in eine Zelle sucht nach ihrem Inhalt, ein Klick auf ein
    Themenfeld filtert danach.</p>
  <div class="holen">
    <button id="holencsv">Als Excel-Tabelle laden</button>
    <button id="holenword">Als Word-Datei laden</button>
    <span id="holenhinweis"></span>
  </div>
  <table id="liste">
    <thead><tr>{kopfzeilen}</tr></thead>
    <tbody></tbody>
  </table>
  <div class="leer" id="leer" style="display:none">Kein Treffer.</div>
</main>
<footer><div class="mitte">
  <p>{fussnote}</p>
  <p>Monitor Versorgungsforschung, eRelation AG, Bonn. Stand {stand}.
     Die Liste wird aus der Datenbank gebaut, jede Zeile trägt dort
     ihre Quelle. Anregungen, Berichtigungen und Daten, die zu
     erschließen sind, an
     <a href="mailto:stegmaier@m-vf.de?subject=Nationaler%20Forschungs-Hub"
        target="_blank" rel="noopener">stegmaier@m-vf.de</a>.</p>
</div></footer>
<script id="daten" type="application/json">{daten}</script>
<script>
(function () {{
  var DATEN = JSON.parse(document.getElementById('daten').textContent);
  var BAU = {bau};
  var ZEIGEN = {zeigen};
  var tb = document.querySelector('#liste tbody');
  var feld = document.getElementById('suche');
  var zaehler = document.getElementById('zaehler');
  var leer = document.getElementById('leer');
  var reihen = DATEN.slice();
  var letzte = reihen;
  var hinweis = document.getElementById('holenhinweis');
  var KOPF = {kopf};
  var SPALTEN = {spalten};
  var DATEI = '{datei}';
  var UEBER = '{ueber}';
  var STAND = '{stand}';

  function sicher(s) {{
    return String(s == null ? '' : s)
      .replace(/&/g, '&amp;').replace(/</g, '&lt;')
      .replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }}

  function zeige(treffer) {{
    var teile = [];
    for (var i = 0; i < Math.min(treffer.length, ZEIGEN); i++) {{
      teile.push('<tr>' + BAU(treffer[i], sicher) + '</tr>');
    }}
    tb.innerHTML = teile.join('');
    leer.style.display = treffer.length ? 'none' : 'block';
    var txt = treffer.length.toLocaleString('de-DE') + ' von ' +
              DATEN.length.toLocaleString('de-DE');
    if (treffer.length > ZEIGEN) {{
      txt += ', angezeigt die ersten ' + ZEIGEN.toLocaleString('de-DE');
    }}
    zaehler.textContent = txt;
    letzte = treffer;
    hinweis.textContent = 'Geladen wird die Auswahl, '
      + treffer.length.toLocaleString('de-DE') + ' Zeilen.';
  }}

  function filtern() {{
    var q = feld.value.trim().toLowerCase();
    var woerter = q ? q.split(/\\s+/) : [];
    if (!woerter.length && !wieviele) {{ zeige(reihen); return; }}
    zeige(reihen.filter(function (r) {{
      var text = r.join(' ').toLowerCase();
      // Innerhalb einer Leiste gilt oder, zwischen zwei Leisten und.
      // Gattung Universität plus Bundesland Hessen heißt also: die
      // hessischen Universitäten.
      for (var sp in gewaehlt) {{
        if (!gewaehlt[sp].length) {{ continue; }}
        var wert = String(r[sp] == null ? '' : r[sp]);
        var hat = gewaehlt[sp].some(function (k) {{
          return wert === k || wert.split(' ').indexOf(k) > -1;
        }});
        if (!hat) {{ return false; }}
      }}
      return woerter.every(function (w) {{ return text.indexOf(w) > -1; }});
    }}));
  }}

  // Jeder Knopf bringt seine Spalte selbst mit, deshalb kann eine
  // Seite mehrere Leisten tragen.
  var gewaehlt = {{}};
  var wieviele = 0;
  Array.prototype.forEach.call(
    document.querySelectorAll('.felder button'), function (b) {{
      b.addEventListener('click', function () {{
        var k = b.getAttribute('data-feld');
        var sp = b.getAttribute('data-spalte');
        if (!gewaehlt[sp]) {{ gewaehlt[sp] = []; }}
        var i = gewaehlt[sp].indexOf(k);
        if (i > -1) {{
          gewaehlt[sp].splice(i, 1); b.classList.remove('an'); wieviele--;
        }} else {{
          gewaehlt[sp].push(k); b.classList.add('an'); wieviele++;
        }}
        filtern();
      }});
    }});

  var warte;
  feld.addEventListener('input', function () {{
    clearTimeout(warte);
    warte = setTimeout(filtern, 140);
  }});

  // Sortieren per Klick auf die Spaltenüberschrift
  var kopf = document.querySelectorAll('#liste thead th');
  Array.prototype.forEach.call(kopf, function (th, spalte) {{
    var ab = th.classList.contains('z');
    th.addEventListener('click', function () {{
      ab = !ab;
      reihen.sort(function (a, b) {{
        var x = a[spalte], y = b[spalte];
        if (typeof x === 'number' || typeof y === 'number') {{
          return ab ? (y || 0) - (x || 0) : (x || 0) - (y || 0);
        }}
        x = String(x == null ? '' : x);
        y = String(y == null ? '' : y);
        return ab ? y.localeCompare(x, 'de') : x.localeCompare(y, 'de');
      }});
      filtern();
    }});
  }});

  // Geladen wird immer das, was gerade in der Liste steht, nicht
  // der ganze Bestand. Deshalb merkt sich zeige() die Auswahl.
  // Zwei Wege, denn im Artifact-Betrachter von Claude greift ein
  // gewoehnlicher Download-Verweis nicht. Dort uebernimmt
  // claude.use('downloads'), auf dem eigenen Portal der normale Weg.
  var claudeLader = null;
  if (window.claude && window.claude.use) {{
    window.claude.use('downloads').then(function (d) {{
      claudeLader = d;
    }}, function () {{}});
  }}
  function lade(inhalt, name, art) {{
    if (claudeLader && claudeLader.save) {{
      claudeLader.save({{filename: name, data: inhalt}});
      return;
    }}
    var b = new Blob([inhalt], {{type: art}});
    var a = document.createElement('a');
    a.href = URL.createObjectURL(b);
    a.download = name;
    document.body.appendChild(a);
    a.click();
    setTimeout(function () {{
      document.body.removeChild(a); URL.revokeObjectURL(a.href);
    }}, 200);
  }}

  function rein(w) {{
    // Macht aus einer Zelle reinen Text, auch wenn sie Marken enthält
    var d = document.createElement('div');
    d.innerHTML = String(w == null ? '' : w);
    return (d.textContent || '').replace(/\\s+/g, ' ').trim();
  }}

  function alsCsv() {{
    var zeilen = [KOPF.join(';')];
    letzte.forEach(function (r) {{
      zeilen.push(SPALTEN.map(function (i) {{
        var w = rein(r[i]);
        return /[;"\\n]/.test(w) ? '"' + w.replace(/"/g, '""') + '"' : w;
      }}).join(';'));
    }});
    lade('\\ufeff' + zeilen.join('\\r\\n'),
         DATEI + '-' + STAND + '.csv', 'text/csv;charset=utf-8');
  }}

  function alsWord() {{
    var t = ['<html xmlns:o="urn:schemas-microsoft-com:office:office" '
      + 'xmlns:w="urn:schemas-microsoft-com:office:word" '
      + 'xmlns="http://www.w3.org/TR/REC-html40"><head>'
      + '<meta charset="utf-8"><title>' + UEBER + '</title></head><body>'
      + '<h1>' + UEBER + '</h1><p>Auswahl vom ' + STAND + ', '
      + letzte.length.toLocaleString('de-DE') + ' von '
      + DATEN.length.toLocaleString('de-DE')
      + '. Nationaler Forschungs-Hub, Monitor Versorgungsforschung.</p>'
      + '<table border="1" cellspacing="0" cellpadding="4"><tr>'];
    KOPF.forEach(function (k) {{ t.push('<th>' + k + '</th>'); }});
    t.push('</tr>');
    letzte.forEach(function (r) {{
      t.push('<tr>');
      SPALTEN.forEach(function (i) {{
        t.push('<td>' + rein(r[i]).replace(/&/g, '&amp;')
          .replace(/</g, '&lt;').replace(/>/g, '&gt;') + '</td>');
      }});
      t.push('</tr>');
    }});
    t.push('</table></body></html>');
    lade(t.join(''), DATEI + '-' + STAND + '.doc', 'application/msword');
  }}

  document.getElementById('holencsv')
    .addEventListener('click', alsCsv);
  document.getElementById('holenword')
    .addEventListener('click', alsWord);

  // Peter Stegmaier am 20.12.2026: "Es sollte alles anklickbar sein."
  // Eine Zelle ohne eigenen Verweis sucht nach ihrem Inhalt, eine
  // Themenfeld-Marke schaltet den Knopf ihres Feldes ein.
  document.querySelector('#liste tbody')
    .addEventListener('click', function (e) {{
      var marke = e.target.closest('.marke');
      if (marke) {{
        var name = (marke.textContent || '').trim();
        var knopf = Array.prototype.filter.call(
          document.querySelectorAll('.felder button'), function (b) {{
            return (b.textContent || '').trim() === name;
          }})[0];
        if (knopf) {{ knopf.click(); window.scrollTo(0, 0); return; }}
      }}
      if (e.target.closest('a')) {{ return; }}
      var zelle = e.target.closest('td');
      if (!zelle) {{ return; }}
      var wert = (zelle.textContent || '').trim();
      if (!wert || wert.length > 80) {{ return; }}
      feld.value = wert;
      filtern();
      window.scrollTo(0, 0);
    }});

  // Ein q in der Adresse füllt die Suche vor. So führt die
  // Themenfeldtabelle der Startseite direkt in die gefilterte Liste.
  var frage = new URLSearchParams(location.search).get('q');
  if (frage) {{ feld.value = frage; }}

  filtern();
}})();
</script>
</body>
</html>
"""


def feldnamen(c) -> dict:
    """Gibt zu jedem Hub-Kuerzel den Namen des Themenfeldes."""
    return {k: n for k, n in c.execute("select kuerzel, name from hub")}


def felderleiste(namen: dict, spalte: int) -> str:
    """Baut die Knopfleiste, mit der sich nach Feld filtern laesst.

    Peter Stegmaier am 20.12.2026: "Man soll auf den ersten Blick
    erkennen koennen, was zur Versorgungsforschung und Public Health
    gehoert", und dann: "auch Pflege kennzeichnen, eigentlich alle
    unsere Hubs."
    """
    knoepfe = "".join(
        f'<button data-feld="{k}" data-spalte="{spalte}">'
        f'{html.escape(n)}</button>'
        for k, n in sorted(namen.items(), key=lambda p: p[1]))
    return f'<div class="felder">{knoepfe}</div>'


# Die Bundeslaender stehen in der Quelle mal als Kuerzel, mal
# ausgeschrieben. "BA" ist Bayern, nicht Baden-Wuerttemberg, das ist "BW".
LAENDER = {
    "BW": "Baden-Württemberg", "BA": "Bayern", "BY": "Bayern",
    "BE": "Berlin", "BB": "Brandenburg", "HB": "Bremen",
    "HH": "Hamburg", "HE": "Hessen", "MV": "Mecklenburg-Vorpommern",
    "NI": "Niedersachsen", "NW": "Nordrhein-Westfalen",
    "RP": "Rheinland-Pfalz", "SL": "Saarland", "SN": "Sachsen",
    "ST": "Sachsen-Anhalt", "SH": "Schleswig-Holstein",
    "TH": "Thüringen",
}


def land(wert: str) -> str:
    """Schreibt ein Laenderkuerzel aus, laesst alles andere stehen."""
    w = (wert or "").strip()
    return LAENDER.get(w.upper(), w)


def werteleiste(daten: list, spalte: int, name: str = "",
                hoechstens: int = 20) -> str:
    """Baut eine Knopfleiste aus den haeufigsten Werten einer Spalte.

    Peter Stegmaier am 20.12.2026: "Einrichtungen muss man sortieren
    und filtern koennen."
    """
    zahl: dict[str, int] = {}
    for r in daten:
        wert = (r[spalte] or "").strip()
        if wert:
            zahl[wert] = zahl.get(wert, 0) + 1
    beste = sorted(zahl.items(), key=lambda p: -p[1])[:hoechstens]
    knoepfe = "".join(
        f'<button data-feld="{html.escape(w, quote=True)}" '
        f'data-spalte="{spalte}">'
        f'{html.escape(w)} <span style="opacity:.6">{n}</span></button>'
        for w, n in sorted(beste, key=lambda p: p[0]))
    if not knoepfe:
        return ""
    kopf = (f'<p class="winke" style="margin:.2rem 0 .3rem">'
            f'{html.escape(name)}</p>') if name else ""
    return f'{kopf}<div class="felder">{knoepfe}</div>'


def marken(kuerzel: str, namen: dict) -> str:
    """Macht aus den Kuerzeln einer Zeile lesbare Marken."""
    raus = []
    for k in (kuerzel or "").split():
        raus.append(f'<span class="marke">'
                    f'{html.escape(namen.get(k, k))}</span>')
    return "".join(raus)


def seite(name: str, titel: str, h1: str, unter: str, suchhinweis: str,
          kopfzeilen: str, daten: list, bau: str, fussnote: str,
          welche: str, felderleiste: str = "",
          kopf: list[str] | None = None,
          spalten: list[int] | None = None,
          datei: str = "forschungs-hub") -> None:
    text = RAHMEN.format(
        felderleiste=felderleiste,
        titel=titel, h1=h1, unter=unter, suchhinweis=suchhinweis,
        kopfzeilen=kopfzeilen, fussnote=fussnote, bau=bau,
        daten=json.dumps(daten, ensure_ascii=False,
                         separators=(",", ":")).replace("</", "<\\/"),
        stand=HEUTE.strftime("%d.%m.%Y"), zeigen=ZEIGEN,
        kopf=json.dumps(kopf or [], ensure_ascii=False),
        spalten=json.dumps(spalten or []),
        datei=datei, ueber=html.escape(h1, quote=False),
        n1=' class="hier"' if welche == "studien" else "",
        n2=' class="hier"' if welche == "pub" else "",
        n3=' class="hier"' if welche == "orgs" else "",
        n4=' class="hier"' if welche == "vorhaben" else "",
        n5=' class="hier"' if welche == "personen" else "")
    fertig, _ = setze(text)
    (ORDNER / name).write_text(fertig, encoding="utf-8")


def studienliste(c) -> None:
    namen = feldnamen(c)
    daten = [
        [t(nr), t(titel), jahr or 0, t(status), pub or 0, t(hubs),
         vorh or 0, marken(hubs, namen)]
        for nr, titel, jahr, status, pub, hubs, vorh in c.execute("""
            select s.register_id, s.titel, s.jahr, s.status,
                   (select count(*) from studie_publikation sp
                      where sp.studie_id = s.id),
                   (select group_concat(h.kuerzel, ' ') from studie_hub sh
                      join hub h on h.id = sh.hub_id
                      where sh.studie_id = s.id),
                   (select count(*) from vorhaben_studie vs
                      where vs.studie_id = s.id)
            from studie s order by s.jahr desc, s.register_id desc""")]
    bau = ("function (r, s) { return "
           "'<td class=\"k n\"><a href=\"https://drks.de/search/de/trial/' "
           "+ s(r[0]) + '\" target=\"_blank\" rel=\"noopener\">' + s(r[0]) "
           "+ '</a></td><td><a href=\"https://drks.de/search/de/trial/' "
           "+ s(r[0]) + '\" target=\"_blank\" rel=\"noopener\">' "
           "+ s(r[1]) + '</a></td><td class=\"z\">' "
           "+ (r[2] || '') + '</td><td class=\"k\">' + s(r[3]) "
           "+ '</td><td class=\"z\">' + (r[4] || '') "
           "+ '</td><td>' + (r[7] || '') + '</td><td class=\"z\">' "
           "+ (r[6] || '') + '</td>'; }")
    seite("studien.html",
          f"Registrierte Studien, Stand {HEUTE.strftime('%d.%m.%Y')}",
          f"{d(len(daten))} registrierte Studien",
          "Alle Studien des Deutschen Registers Klinischer Studien in "
          "unserem Bestand. Die Registernummer führt ins Register.",
          "Suchen in Nummer, Titel, Status und Themenfeld",
          '<th>Nummer</th><th>Titel</th><th class="z">Jahr</th>'
          '<th>Status</th><th class="z">Arbeiten</th>'
          '<th>Themenfeld</th><th class="z">Vorhaben</th>',
          daten, bau,
          "Spalte Arbeiten: wie viele Veröffentlichungen wir dieser Studie "
          "zuordnen konnten. Spalte Vorhaben: ob ein gefördertes Vorhaben "
          "dazu bekannt ist. Quelle: BfArM, Deutsches Register Klinischer "
          "Studien, Gesamtexport.", "studien",
          felderleiste(namen, 5),
          ["Registernummer", "Titel", "Jahr", "Status", "Arbeiten",
           "Themenfeld", "Vorhaben"], [0, 1, 2, 3, 4, 5, 6],
          "studien")


def publikationsliste(c) -> None:
    namen = feldnamen(c)
    daten = [
        [t(titel), t(blatt), jahr or 0, t(sprache),
         "frei" if frei else "", st or 0, vorh or 0, t(doi),
         t(akr), radar_slug(akr, qurl), marken(hubs, namen), t(hubs)]
        for doi, titel, blatt, jahr, sprache, frei, st, vorh, akr, qurl,             hubs in c.execute("""
            select p.doi, p.titel, p.zeitschrift, p.jahr, p.sprache, p.frei,
                   (select count(*) from studie_publikation sp
                      where sp.publikation_id = p.id),
                   (select count(*) from vorhaben_publikation vp
                      where vp.publikation_id = p.id),
                   (select v.akronym from vorhaben_publikation vp
                      join vorhaben v on v.id = vp.vorhaben_id
                      where vp.publikation_id = p.id limit 1),
                   (select v.quelle_url from vorhaben_publikation vp
                      join vorhaben v on v.id = vp.vorhaben_id
                      where vp.publikation_id = p.id limit 1),
                   (select replace(group_concat(distinct h.kuerzel),
                                   ',', ' ')
                      from studie_publikation sp
                      join studie_hub sh on sh.studie_id = sp.studie_id
                      join hub h on h.id = sh.hub_id
                      where sp.publikation_id = p.id)
            from publikation p order by p.jahr desc, p.id desc""")]
    # Die Spalte Vorhaben zeigt das Akronym und führt ins
    # Innovationsfonds-Radar, wo das Vorhaben seine eigene Seite hat.
    bau = ("function (r, s) { return '<td>' "
           "+ (r[7] ? '<a href=\"https://doi.org/' + s(r[7]) "
           "+ '\" target=\"_blank\" rel=\"noopener\">' + s(r[0]) "
           "+ '</a>' : s(r[0])) "
           "+ '</td><td class=\"k\">' + s(r[1]) + '</td><td class=\"z\">' "
           "+ (r[2] || '') + '</td><td class=\"k\">' + s(r[3]) "
           "+ '</td><td class=\"k\">' + s(r[4]) + '</td><td>' "
           "+ (r[10] || '') + '</td><td class=\"z\">' "
           "+ (r[5] || '') + '</td><td class=\"k n\">' "
           "+ (r[9] ? '<a href=\"" + RADAR_ADRESSE + "' + s(r[9]) "
           "+ '/\" target=\"_blank\" rel=\"noopener\">' + s(r[8]) + '</a>' "
           ": s(r[8])) "
           "+ '</td><td class=\"k n\">' + (r[7] ? '<a href=\"https://doi.org/' "
           "+ s(r[7]) + '\" target=\"_blank\" rel=\"noopener\">' + s(r[7]) "
           "+ '</a>' : '') + '</td>'; }")
    # Wie viele Arbeiten ein Jahr tragen, das noch nicht begonnen hat
    voraus = sum(1 for r in daten if r[2] and int(r[2]) > HEUTE.year)
    seite("publikationen.html",
          f"Veröffentlichte Arbeiten, Stand {HEUTE.strftime('%d.%m.%Y')}",
          f"{d(len(daten))} veröffentlichte Arbeiten",
          "Alle Arbeiten, die wir einer registrierten Studie oder einem "
          "geförderten Vorhaben zuordnen konnten.",
          "Suchen in Titel, Zeitschrift, DOI und Sprache",
          '<th>Titel</th><th>Zeitschrift</th><th class="z">Jahr</th>'
          '<th>Sprache</th><th>Themenfeld</th>'
          '<th class="z">Studien</th><th>Vorhaben</th><th>DOI</th>',
          daten, bau,
          "Spalte Zugang: frei heißt, die Arbeit ist ohne Bezahlschranke "
          "zu lesen. Spalte Vorhaben: das Akronym des "
          "Innovationsfonds-Vorhabens, aus dem die Arbeit hervorgegangen "
          "ist, mit Verweis auf seine Seite im Innovationsfonds-Radar. "
          f"Spalte Jahr: der Jahrgang der Ausgabe, in der die Arbeit "
          f"steht, nicht der Tag der Veröffentlichung. Verlage datieren "
          f"eine Ausgabe oft voraus, deshalb tragen {d(voraus)} Arbeiten "
          f"ein Jahr, das noch nicht begonnen hat. "
          "Quellen: Deutsches Register Klinischer Studien, "
          "PubMed, Europe PMC, Crossref und OpenAlex.", "pub",
          felderleiste(namen, 11),
          ["Titel", "Verlag", "Jahr", "Sprache", "Zugang",
           "Themenfeld", "Studien", "Vorhaben", "DOI"],
          [0, 1, 2, 3, 4, 11, 5, 8, 7], "arbeiten")


def einrichtungsliste(c) -> None:
    # ⚠ Nach o.name zu sortieren setzt jeden Namen mit Satzzeichen nach
    # vorn, so stand die "Carol Davila" University auf Platz eins.
    # sortierschluessel() raeumt den Namen dafuer auf.
    roh = sorted(c.execute("""
            select o.name, o.typ, o.ort, o.bundesland, o.ror, o.internet,
                   (select count(*) from vorhaben_organisation vo
                      where vo.organisation_id = o.id),
                   (select st.adresse from organisation_standort os
                      join standort st on st.id = os.standort_id
                      where os.organisation_id = o.id limit 1)
            from organisation o"""),
                 key=lambda r: sortierschluessel(r[0]))
    daten = [
        [t(name), art, t(ort), land(bl), vorh or 0, t(ror), t(netz),
         "" if belegt else "gerechnet", t(profil)]
        for name, typ, ort, bl, ror, netz, vorh, profil in roh
        for art, belegt in [gattung(name, typ)]
    ]
    bau = ("function (r, s) { return '<td>' + s(r[0]) "
           "+ '</td><td class=\"k\">' + s(r[1]) + '</td><td class=\"k\">' "
           "+ s(r[2]) + '</td><td class=\"k\">' + s(r[3]) "
           "+ '</td><td class=\"z\">' + (r[4] || '') "
           "+ '</td><td class=\"k n\">' "
           "+ (r[5] ? '<a href=\"https://ror.org/' + s(r[5]) "
           "+ '\" target=\"_blank\" rel=\"noopener\">ROR</a> ' : '') "
           "+ (r[6] ? '<a href=\"' + s(r[6]) "
           "+ '\" target=\"_blank\" rel=\"noopener\">Internet</a> ' : '') "
           "+ (r[8] ? '<a href=\"' + s(r[8]) "
           "+ '\" target=\"_blank\" rel=\"noopener\">Profil</a>' : '') "
           "+ '</td>'; }")
    seite("einrichtungen.html",
          f"Einrichtungen, Stand {HEUTE.strftime('%d.%m.%Y')}",
          f"{d(len(daten))} Einrichtungen",
          "Die zusammengeführte Organisationsliste der deutschen "
          "Gesundheitsforschung. Mehrfachschreibweisen sind zu einem Satz "
          "vereinigt.",
          "Suchen in Name, Art, Ort und Bundesland",
          '<th>Name</th><th>Art</th><th>Ort</th><th>Bundesland</th>'
          '<th class="z">Vorhaben</th><th>Verweise</th>',
          daten, bau,
          "Spalte Vorhaben: wie viele Innovationsfonds-Vorhaben diese "
          "Einrichtung federführend verantwortet. ROR ist die "
          "internationale Kennung einer Forschungseinrichtung. Quelle: "
          "Organisationslandkarte, zusammengeführt aus Register, "
          "Förderdatenbank und Qualitätsberichten. Profil führt auf die "
          "Seite dieses Standorts in der Studienlandkarte, mit Karte, "
          "Forschenden und laufenden Studien.", "orgs",
          werteleiste(daten, 1, "Nach Gattung filtern")
          + werteleiste(daten, 3, "Nach Bundesland filtern"),
          ["Name", "Gattung", "Gattung belegt oder gerechnet", "Ort",
           "Bundesland", "Innofonds-Vorhaben", "ROR",
           "Profil in der Studienlandkarte"],
          [0, 1, 7, 2, 3, 4, 5, 8], "einrichtungen")


def vorhabenliste(c) -> None:
    # ⚠ quelle_url ist eine Adresse ohne Rechnernamen, etwa
    # /projekte/integral.2. Ohne GBA davor führt sie ins Leere.
    daten = [
        [t(kz), t(akr), t(titel), t(status), t(start),
         round(summe / 1000) if summe else 0, st or 0, pub or 0,
         GBA + t(url).lstrip("/") if url else "", radar_slug(akr, url)]
        for kz, akr, titel, status, start, summe, url, st, pub in c.execute("""
            select v.foerderkennzeichen, v.akronym, v.titel, v.status,
                   v.start_ym, v.foerdersumme_eur, v.quelle_url,
                   (select count(*) from vorhaben_studie vs
                      where vs.vorhaben_id = v.id),
                   (select count(*) from vorhaben_publikation vp
                      where vp.vorhaben_id = v.id)
            from vorhaben v order by v.foerderkennzeichen""")]
    # Das Akronym führt ins Innovationsfonds-Radar, der Titel auf die
    # Projektseite des Fonds beim Gemeinsamen Bundesausschuss.
    bau = ("function (r, s) { return '<td class=\"k n\">' + s(r[0]) "
           "+ '</td><td class=\"k\">' "
           "+ (r[9] ? '<a href=\"" + RADAR_ADRESSE + "' + s(r[9]) "
           "+ '/\" target=\"_blank\" rel=\"noopener\">' + s(r[1]) + '</a>' "
           ": s(r[1])) + '</td><td>' "
           "+ (r[8] ? '<a href=\"' + s(r[8]) "
           "+ '\" target=\"_blank\" rel=\"noopener\">' + s(r[2]) + '</a>' "
           ": s(r[2])) + '</td><td class=\"k\">' + s(r[3]) "
           "+ '</td><td class=\"k n\">' + s(r[4]) + '</td><td class=\"z\">' "
           "+ (r[5] ? r[5].toLocaleString('de-DE') : '') "
           "+ '</td><td class=\"z\">' + (r[6] || '') "
           "+ '</td><td class=\"z\">' + (r[7] || '') + '</td>'; }")
    seite("vorhaben.html",
          f"Geförderte Vorhaben, Stand {HEUTE.strftime('%d.%m.%Y')}",
          f"{d(len(daten))} geförderte Vorhaben",
          "Alle Vorhaben des Innovationsfonds beim Gemeinsamen "
          "Bundesausschuss, also der Bestand hinter dem Reiter "
          "Innovationsfonds. Das Akronym führt in unser "
          "Innovationsfonds-Radar, der Titel auf die Projektseite "
          "des Fonds.",
          "Suchen in Kennzeichen, Projektname, Titel und Status",
          '<th>Kennzeichen</th><th>Projektname</th><th>Titel</th>'
          '<th>Status</th><th>Beginn</th>'
          '<th class="z">Fördersumme in Tausend Euro</th>'
          '<th class="z">Studien</th><th class="z">Arbeiten</th>',
          daten, bau,
          "Spalte Studien: wie viele registrierte Studien wir diesem "
          "Vorhaben zuordnen konnten. Spalte Arbeiten: wie viele "
          "Veröffentlichungen sein Förderkennzeichen nennen. Quelle: "
          "Gemeinsamer Bundesausschuss, Innovationsausschuss.",
          "vorhaben", werteleiste(daten, 3, "Nach Stand filtern"),
          ["Förderkennzeichen", "Akronym", "Titel", "Status",
           "Beginn", "Fördersumme in Tausend Euro", "Studien",
           "Arbeiten", "Projektseite"],
          [0, 1, 2, 3, 4, 5, 6, 7, 8], "vorhaben")


def personenliste(c) -> None:
    """Die Forschenden, die der Hub von der Studienlandkarte hat.

    Peter Stegmaier am 20.12.2026: alles im Hub zusammenfuehren, die
    Angebote aber einzeln bestehen lassen. Die Landkarte pflegt diese
    Personen, hier sind sie mit dem uebrigen Bestand verbunden.
    """
    roh = sorted(c.execute("""
            select p.name, p.nachname, p.einrichtung, p.orcid, p.profil,
                   p.mvf_beitraege,
                   (select count(*) from abstract_person ap
                      where ap.person_id = p.id),
                   (select st.adresse from person_standort ps
                      join standort st on st.id = ps.standort_id
                      where ps.person_id = p.id limit 1),
                   (select st.name from person_standort ps
                      join standort st on st.id = ps.standort_id
                      where ps.person_id = p.id limit 1)
            from person p"""),
                 # ⚠ Wessen Nachname nicht mit einem Buchstaben
                 # beginnt, kommt nach hinten. Zwei Autorenboxen tragen
                 # den Nachnamen "(2)", und eine Klammer sortiert vor
                 # jedem Buchstaben. So stand "Prof. Dr. Bertram
                 # Häussler (1) und Prof. Dr. Gerd Antes (2)" auf Platz
                 # eins der 5.355.
                 #
                 # ⚠ Das Muster dafuer hiess erst [A-Za-zÄÖÜäöüß] und
                 # kannte damit Ø, Ş und Š nicht. John Øvretveit,
                 # Makbule Şenel und Artiomas Širvys standen deshalb
                 # mit den Autorenboxen hinten. isalpha() kennt jeden
                 # Buchstaben, nicht nur die deutschen.
                 key=lambda r: (not (r[1] or "").strip()[:1].isalpha(),
                                sortierschluessel(r[1] or r[0])))
    daten = [
        [t(name), t(einr or stname), mvf or 0, abs_ or 0, t(orcid),
         t(profil), t(stadr)]
        for (name, nachname, einr, orcid, profil, mvf, abs_, stadr,
             stname) in roh
    ]
    bau = ("function (r, s) { return '<td>' + s(r[0]) "
           "+ '</td><td class=\"k\">' + s(r[1]) "
           "+ '</td><td class=\"z\">' + (r[2] || '') "
           "+ '</td><td class=\"z\">' + (r[3] || '') "
           "+ '</td><td class=\"k n\">' "
           "+ (r[4] ? '<a href=\"https://orcid.org/' + s(r[4]) "
           "+ '\" target=\"_blank\" rel=\"noopener\">ORCID</a> ' : '') "
           "+ (r[5] ? '<a href=\"' + s(r[5]) "
           "+ '\" target=\"_blank\" rel=\"noopener\">Profil</a> ' : '') "
           "+ (r[6] ? '<a href=\"' + s(r[6]) "
           "+ '\" target=\"_blank\" rel=\"noopener\">Standort</a>' : '') "
           "+ '</td>'; }")
    seite("forschende.html",
          f"Forschende, Stand {HEUTE.strftime('%d.%m.%Y')}",
          f"{d(len(daten))} Forschende",
          "Wer in der deutschen Versorgungsforschung publiziert, "
          "vorträgt und forscht. Gepflegt in der Studienlandkarte, hier "
          "mit dem übrigen Bestand verbunden.",
          "Suchen in Name und Einrichtung",
          '<th>Name</th><th>Einrichtung</th>'
          '<th class="z">MVF-Beiträge</th><th class="z">DKVF</th>'
          '<th>Verweise</th>',
          daten, bau,
          "Spalte MVF-Beiträge: Beiträge in Monitor Versorgungsforschung. "
          "Spalte DKVF: Beiträge im Abstractband des Deutschen Kongresses "
          "für Versorgungsforschung. ORCID ist die internationale Kennung "
          "einer forschenden Person. Quelle: Studienlandkarte, "
          "zusammengetragen aus Autorenseiten, Autorenboxen, Studien und "
          "dem DKVF.", "personen", "",
          ["Name", "Einrichtung", "MVF-Beiträge", "DKVF-Beiträge",
           "ORCID", "Autorenseite", "Standortprofil"],
          [0, 1, 2, 3, 4, 5, 6], "forschende")


def main() -> None:
    sys.stdout.reconfigure(encoding="utf-8")
    if not DB.is_file():
        raise SystemExit("Die Datenbank fehlt. Erst baue_hub.py.")
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    ORDNER.mkdir(parents=True, exist_ok=True)
    for bauer in (studienliste, publikationsliste, einrichtungsliste,
                  vorhabenliste, personenliste):
        bauer(c)
    c.close()
    for name in ("studien.html", "publikationen.html",
                 "einrichtungen.html", "vorhaben.html",
                 "forschende.html"):
        groesse = (ORDNER / name).stat().st_size / 1024 / 1024
        print(f"-> {name:<22} {groesse:.1f} MB")


if __name__ == "__main__":
    main()
