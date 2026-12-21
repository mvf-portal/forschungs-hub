"""Prueft, wie treffsicher die Themenfelder zugeordnet sind.

Peter Stegmaier am 20.12.2026: "Mein Treffer zu Impfen?" und "Keiner
zu Schlaf oder Langlebigkeit."

## Der Befund

Im Feld Impfen standen 326 Studien, von denen nur 26 das Thema im
Titel tragen. Die Regel in `..\\dienstleister-gesundheit\\
hub-zuordnung.json` zieht den ICD-Bereich A00-B99, also saemtliche
Infektionskrankheiten, und dazu die Begriffe "Praevention",
"Screening" und "Frueherkennung". Damit faellt jede HIV-Kohorte und
jede Koloskopie-Beratung ins Impffeld.

## Was dieses Skript rechnet

Fuer jedes Feld die Treffsicherheit: der Anteil der zugeordneten
Studien, die das Thema auch im Titel nennen. Das ist eine untere
Schranke, denn ein Titel nennt nicht alles. Aber ein Feld, bei dem nur
8 von 100 Studien das Thema im Titel haben, ist falsch geschnitten.

Nichts wird abgerufen, nichts kostet, nichts geaendert.

Aufruf:
    py -I pruefe_hubzuordnung.py
"""
from __future__ import annotations

import pathlib
import re
import sqlite3

HIER = pathlib.Path(__file__).resolve().parent
DB = HIER / "db" / "forschungs-hub.sqlite"

# Woerter, an denen das Thema im Titel zu erkennen ist. Grosszuegig
# gefasst, damit die Zahl nicht kuenstlich klein wird.
PROBE: dict[str, str] = {
    "adipositas": r"adipos|uebergewicht|übergewicht|obesit|bariatr|bmi\b",
    "auge": r"\bauge|augen|ophthalm|retina|netzhaut|katarakt|glaukom|"
            r"makula|sehkraft|sehsch|visus",
    "diabetes": r"diabet|blutzucker|insulin|glyk|hba1c",
    "gender": r"geschlecht|gender|frauen|maenner|männer|sex-|sexspez",
    "genom": r"genom|gen-|gene\b|genetisch|dna\b|sequenz|mutation|"
             r"molekular|biomarker|praezision|präzision",
    "healthliteracy": r"gesundheitskompetenz|health literacy|"
                      r"patienteninformation|aufklaerung|aufklärung|"
                      r"schulung|wissen ueber|verstaendlich|verständlich",
    "impfen": r"impf|vakzin|vaccin|immunisier",
    "kardio": r"kardi|herz|koronar|infarkt|hypertonie|blutdruck|"
              r"vorhofflimmern|herzinsuffiz",
    "ki": r"kuenstliche intelligenz|künstliche intelligenz|\bki\b|"
          r"machine learning|algorithm|digital|\bapp\b|telemed|"
          r"\bki-|deep learning",
    "kinder": r"kind|kinder|jugend|paediatr|pädiatr|neugeboren|"
              r"saeugling|säugling|fruehgeboren|frühgeboren|adoles",
    "klima": r"klima|hitze|umwelt|luftqual|feinstaub|nachhalt",
    "longevity": r"alter|aelter|älter|geriatr|hochaltrig|frailty|"
                 r"gebrechlich|sarkopenie|lebenserwartung|senior|"
                 r"demenz|pflegeheim",
    "mental": r"depress|psychisch|psychotherap|angst|burnout|"
              r"schizophren|bipolar|sucht|psychiatr|mental|stress",
    "muskel": r"muskel|skelett|ruecken|rücken|gelenk|arthros|arthrit|"
              r"orthop|knie|hueft|hüft|wirbel|osteo|rheuma",
    "ncd": r"chronisch|volkskrank|nichtuebertragbar|praevention|"
           r"prävention|risikofaktor|lebensstil|rauchen|tabak|alkohol",
    "neuro": r"neuro|schlaganfall|parkinson|epilep|multiple sklerose|"
             r"\bms\b|demenz|alzheimer|migraene|migräne|nerven",
    "onkologie": r"krebs|karzinom|tumor|onkolog|chemotherap|leukaem|"
                 r"leukäm|lymphom|metasta|mamma|melanom",
    "pflege": r"pflege|pflegend|angehoerig|angehörig|heimbewohner|"
              r"pflegeheim|versorgung zu hause|nursing",
    "safety": r"patientensicherheit|sicherheit|fehler|unerwuenscht|"
              r"unerwünscht|nebenwirkung|sturz|infektionsschutz|"
              r"hygiene|arzneimittelsicher",
    "schlaf": r"schlaf|insomn|apnoe|apnea|schlafstoer|schlafstör|"
              r"narkolep|muedigkeit|müdigkeit",
    "versorgungsforschung": r"versorgung|versorgungsforsch|"
                            r"sektorenueber|sektorenüber|"
                            r"gesundheitssystem|regelversorg|"
                            r"inanspruchnahme|leitlinie",
}


def main() -> None:
    c = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    zeilen = []
    for kuerzel, name in c.execute(
            "select kuerzel, name from hub order by kuerzel"):
        titel = [r[0] or "" for r in c.execute(
            "select s.titel from studie s "
            "join studie_hub sh on sh.studie_id = s.id "
            "join hub h on h.id = sh.hub_id where h.kuerzel = ?",
            (kuerzel,))]
        if not titel:
            zeilen.append((kuerzel, name, 0, 0, 0.0))
            continue
        muster = PROBE.get(kuerzel)
        if not muster:
            zeilen.append((kuerzel, name, len(titel), -1, -1.0))
            continue
        p = re.compile(muster, re.I)
        treffer = sum(1 for t in titel if p.search(t))
        zeilen.append((kuerzel, name, len(titel), treffer,
                       treffer / len(titel)))

    zeilen.sort(key=lambda r: r[4])
    print(f"{'Feld':<26}{'Studien':>8}{'im Titel':>10}{'Anteil':>9}")
    print("-" * 53)
    for kuerzel, name, n, tr, anteil in zeilen:
        if tr < 0:
            print(f"{name[:26]:<26}{n:>8}{'keine Probe':>21}")
        else:
            warnung = "  ACHTUNG" if anteil < 0.25 else ""
            print(f"{name[:26]:<26}{n:>8}{tr:>10}"
                  f"{100 * anteil:>8.0f}%{warnung}")
    print()
    print("Der Anteil ist eine untere Schranke, denn ein Titel nennt")
    print("nicht alles. Unter 25 Prozent ist eine Regel aber zu weit.")


if __name__ == "__main__":
    main()
