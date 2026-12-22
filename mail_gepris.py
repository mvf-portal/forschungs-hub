"""Legt die Anfrage an die DFG wegen GEPRIS als Outlook-Entwurf ab.

    py -X utf8 mail_gepris.py --nur-text
    py -X utf8 mail_gepris.py

Nichts wird gesendet. Das Skript legt den Entwurf ab und zeigt ihn an.

Der Text steht in ENTWURF-ANFRAGE-GEPRIS.md zwischen der ersten und der
zweiten Trennlinie, nicht hier. Wer den Brief aendert, aendert die
Markdown-Datei.

Die Empfaengeradresse steht in empfaenger-gepris.txt und ist nicht
versioniert. Fehlt die Datei, bricht das Skript ab, statt an eine
geratene Adresse zu schreiben.
"""
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

HIER = Path(__file__).resolve().parent
KONTO = "stegmaier@m-vf.de"

# Welche Briefe das Skript kennt. Ein Name, der hier fehlt, wird
# abgewiesen, statt eine Datei zu suchen, die es nicht gibt.
BRIEFE = {
    "gepris": ("ENTWURF-ANFRAGE-GEPRIS.md", "empfaenger-gepris.txt"),
    "dnvf": ("ENTWURF-ANFRAGE-DNVF.md", "empfaenger-dnvf.txt"),
    "levan": ("ENTWURF-MAIL-LEVAN.md", "empfaenger-levan.txt"),
    "gba": ("ENTWURF-MAIL-GBA-AIS.md", "empfaenger-gba.txt"),
}


def brief_waehlen() -> tuple[Path, Path]:
    """Liest --brief <name> aus der Befehlszeile. Ohne Angabe: gepris."""
    name = "gepris"
    if "--brief" in sys.argv:
        i = sys.argv.index("--brief")
        if i + 1 >= len(sys.argv):
            raise SystemExit("ABBRUCH: --brief ohne Namen. Moeglich: "
                             + ", ".join(sorted(BRIEFE)))
        name = sys.argv[i + 1].lower()
    if name not in BRIEFE:
        raise SystemExit(f"ABBRUCH: Brief '{name}' unbekannt. Moeglich: "
                         + ", ".join(sorted(BRIEFE)))
    b, a = BRIEFE[name]
    return HIER / b, HIER / a


BRIEF, ADRESSDATEI = brief_waehlen()

PFLICHT_ZEILE = re.compile(r"^\*\*Pflicht:\*\*\s*(.+)$", re.M)


def empfaenger_lesen() -> str:
    """Die Adresse, oder eine leere Zeichenkette.

    ⚠ Fehlt die Datei, bricht das Skript nicht ab. Der Entwurf wird
    ohne Empfaenger abgelegt, damit der Text im Entwurfsfenster steht
    und die Adresse dort von Hand hinein kann. Outlook sendet nichts
    ohne Empfaenger, versehentlich hinausgehen kann der Entwurf also
    nicht.
    """
    if not ADRESSDATEI.is_file():
        print(f"ACHTUNG: {ADRESSDATEI.name} fehlt. Der Entwurf wird "
              f"ohne Empfaenger abgelegt. Die Adresse gehoert als eine "
              f"Zeile in diese Datei, oder von Hand ins An-Feld.")
        return ""
    wert = ADRESSDATEI.read_text(encoding="utf-8").strip()
    if "@" not in wert:
        print(f"ACHTUNG: {ADRESSDATEI.name} enthaelt keine Adresse. "
              f"Der Entwurf wird ohne Empfaenger abgelegt.")
        return ""
    return wert


def bauen() -> tuple[str, str]:
    if not BRIEF.is_file():
        raise SystemExit(f"ABBRUCH: {BRIEF.name} fehlt.")
    md = BRIEF.read_text(encoding="utf-8")
    m = PFLICHT_ZEILE.search(md)
    pflichten = ([x.strip() for x in m.group(1).split(",") if x.strip()]
                 if m else [])
    if not pflichten:
        raise SystemExit(f"ABBRUCH: keine Zeile **Pflicht:** in "
                         f"{BRIEF.name}. Ohne sie geht nichts hinaus.")
    teile = md.split("\n---\n")
    if len(teile) < 3:
        raise SystemExit("ABBRUCH: der Brief hat nicht genau zwei "
                         "Trennlinien. Erst nachsehen, dann weiter.")
    roh = teile[1].strip()
    # Der Redaktionsapparat steht als HTML-Kommentar im Briefteil und
    # geht nicht hinaus.
    roh = re.sub(r"<!--.*?-->", "", roh, flags=re.S).strip()

    # Der Betreff darf in der Markdown-Datei umbrechen. Er reicht
    # bis zur naechsten Leerzeile, sonst landet seine zweite Zeile
    # im Brieftext.
    m = re.search(r"^\*\*Betreff:\*\*\s*(.+?)(?=\n\s*\n)",
                  roh, re.M | re.S)
    if not m:
        raise SystemExit("ABBRUCH: keine Betreffzeile im Brief.")
    betreff = " ".join(m.group(1).split())
    roh = roh[m.end():].strip()

    # ⚠ Quelltextbloecke zuerst herausnehmen, sonst zerlegt die
    # Absatztrennung sie an jeder Leerzeile. Sie kehren am Ende an
    # ihren Platz zurueck.
    bloecke: list[str] = []

    def _merken(m: re.Match) -> str:
        bloecke.append(m.group(1))
        return f"\n\nBLOCK{len(bloecke) - 1}ENDE\n\n"

    roh = re.sub(r"```[a-z]*\n(.*?)```", _merken, roh, flags=re.S)

    absaetze, html = re.split(r"\n\s*\n", roh), []
    grusz = False
    for a in absaetze:
        mb = re.fullmatch(r"BLOCK(\d+)ENDE", a.strip())
        if mb:
            inhalt = (bloecke[int(mb.group(1))]
                      .replace("&", "&amp;").replace("<", "&lt;")
                      .replace(">", "&gt;"))
            html.append('<pre style="font-family:Consolas,monospace;'
                        'font-size:9pt;background:#f5f5f5;padding:8px;'
                        'white-space:pre">' + inhalt + "</pre>")
            continue
        zeilen = [z.strip() for z in a.strip().split("\n")]
        nummern = [z for z in zeilen if re.match(r"^\d+\.\s", z)]
        if nummern:
            punkte = []
            for z in zeilen:
                if re.match(r"^\d+\.\s", z):
                    punkte.append(re.sub(r"^\d+\.\s*", "", z))
                elif punkte:
                    punkte[-1] += " " + z
            html.append("<ol>" + "".join(f"<li>{p}</li>" for p in punkte)
                        + "</ol>")
        elif zeilen and zeilen[0].startswith("- "):
            punkte = []
            for z in zeilen:
                if z.startswith("- "):
                    punkte.append(z[2:])
                elif punkte:
                    punkte[-1] += " " + z
            html.append("<ul>" + "".join(f"<li>{p}</li>" for p in punkte)
                        + "</ul>")
        # ⚠ Jedes Gruszwort, nicht nur eines. Der Brief an Levan
        # endet mit „Danke und Gruß", und ohne diese Liste wurde
        # daraus eine Zeile mit dem Namen dahinter.
        elif grusz or (zeilen[:1] and any(
                zeilen[0].startswith(g) for g in (
                    "Mit freundlichen Grüßen", "Herzliche Grüße",
                    "Viele Grüße", "Beste Grüße", "Danke und Gruß",
                    "Mit besten Grüßen"))):
            # Ab dem Gruszwort bleiben harte Umbrueche erhalten. Name,
            # Funktion und Haus stehen im Markdown als ein Absatz mit
            # Umbruechen, und genau so gehoeren sie in die Mail.
            grusz = True
            html.append("<p>" + "<br>".join(zeilen) + "</p>")
        else:
            html.append("<p>" + " ".join(zeilen) + "</p>")
    text = "\n\n".join(html)
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text)
    text = re.sub(r"`([^`]+)`", r"<code>\1</code>", text)
    # Der Gruszblock ist im Markdown in mehrere Absaetze geteilt.
    # Er gehoert in einen Absatz mit harten Umbruechen, sonst steht
    # in der Mail zwischen jeder Zeile ein Absatzabstand oder alles
    # in einer Zeile. Einzelne Ersetzungen taugen dafuer nicht, weil
    # jede die Zeichenkette aendert, auf die die naechste zielt.

    # Hausregel: kein Semikolon, kein Gedankenstrich. Eine HTML-Entitaet
    # wuerde die Probe aushebeln, deshalb stehen Umlaute als Zeichen da.
    # ⚠ Quelltext ist von der Zeichenregel ausgenommen. Ein PHP-Block
    # endet auf "];", und dieses Semikolon ist kein Satzzeichen. Geprueft
    # wird der Text ohne die <pre>-Bloecke, ausserhalb gilt die Regel
    # unveraendert.
    prosa = re.sub(r"<pre[^>]*>.*?</pre>", "", text, flags=re.S)
    for zeichen, name in ((";", "Semikolon"), ("—", "Gedankenstrich"),
                          ("–", "Halbgeviertstrich")):
        if zeichen in prosa:
            raise SystemExit(f"ABBRUCH: {name} im Mailtext, "
                             f"{prosa.count(zeichen)} mal.")
    for pflicht in pflichten:
        if pflicht not in text:
            raise SystemExit(f"ABBRUCH: {pflicht!r} fehlt im Mailtext.")
    for verboten in ("Vor dem Versand zu klären", "Nicht versendet",
                     "Empfänger zu klären"):
        if verboten in text:
            raise SystemExit(f"ABBRUCH: {verboten!r} steht im Mailtext. "
                             f"Der Redaktionsapparat geht nicht hinaus.")
    return betreff, text


def main() -> None:
    betreff, text = bauen()
    if "--nur-text" in sys.argv:
        print(f"Betreff: {betreff}\n")
        vor = re.sub(r"<br\s*/?>", "\n", text)
        vor = re.sub(r"</li>", "\n", vor)
        import html as _html
        # Entitaeten zuruecknehmen, sonst steht in der Vorschau
        # "=&gt;" statt "=>" und jemand meldet einen Fehler, der
        # keiner ist. In der Mail selbst gehoeren sie hinein.
        vor = _html.unescape(re.sub(r"<[^>]+>", "", vor))
        print(re.sub(r"\n{3,}", "\n\n", vor))
        return

    empfaenger = empfaenger_lesen()
    import win32com.client as win32
    o = win32.Dispatch("Outlook.Application")

    # ⚠ Erst nachsehen, ob der Entwurf schon dasteht. Zwei Entwuerfe mit
    # demselben Betreff sind eine Falle: Wer den aelteren erwischt,
    # sendet eine ueberholte Fassung hinaus. Geloescht wird nichts, der
    # vorhandene wird neu geschrieben.
    entwuerfe = o.Session.GetDefaultFolder(16)
    m = None
    for x in entwuerfe.Items:
        try:
            if str(x.Subject).strip() == betreff:
                m = x
                print("Vorhandener Entwurf gefunden, wird neu geschrieben.")
                break
        except Exception:
            continue
    if m is None:
        m = o.CreateItem(0)

    for konto in o.Session.Accounts:
        if str(konto.SmtpAddress).lower() == KONTO:
            m.SendUsingAccount = konto
            break
    m.To = empfaenger
    m.Subject = betreff
    m.HTMLBody = text
    m.Save()
    m.Display()
    if empfaenger:
        print("Entwurf abgelegt, nicht gesendet.")
    else:
        print("Entwurf abgelegt, OHNE EMPFAENGER und nicht gesendet.")
    print(f"An: {empfaenger}")
    print(f"Betreff: {betreff}")


if __name__ == "__main__":
    main()
