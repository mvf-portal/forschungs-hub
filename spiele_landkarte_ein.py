"""Nimmt die Bestaende der Studienlandkarte in den Hub auf.

Peter Stegmaier am 20.12.2026: "Eigentlich muessten wir doch alles im
nationalen Forschungs-Hub zusammenfuehren, aber auch einzeln bestehen
lassen."

Die Studienlandkarte (studien.m-vf.de) haelt vier Bestaende, die es
sonst nirgends gibt:

  5.355 Forschende, aus vier Quellen zusammengetragen
     63 Standortprofile mit Koordinaten
    600 DKVF-Abstracts mit 2.104 beteiligten Personen
  2.564 geprueft eingeordnete Einrichtungen

Die letzten liest der Hub schon, sie sind genau die Eintraege, deren
Gattung belegt ist. Die anderen drei kommen hier dazu.

Die Landkarte bleibt als eigener Auftritt bestehen. Sie ist die
geprueft gepflegte Quelle, der Hub fuehrt zusammen.

Aufruf:
  py -I spiele_landkarte_ein.py

Laeuft nach baue_hub.py und vor baue_ansicht.py.
"""
import json
import pathlib
import re
import sqlite3
import sys

HIER = pathlib.Path(__file__).resolve().parent
DB = HIER / "db" / "forschungs-hub.sqlite"
DATEN = HIER.parent / "vf-landkarte" / "daten"
ADRESSE = "https://studien.m-vf.de/standort/"
QUELLE = "Studienlandkarte, studien.m-vf.de"


# ⚠ Welche Klammer weg darf und welche nicht.
#
# Peter Stegmaier am 21.12.2026: "Die Zahlen in Klammern hinter den
# Namen kannst du löschen, das sind sicher nur Hinweise auf
# Affiliationen" und "(angefragt) auch."
#
# Gemessen am 21.12.2026: 2 Namen tragen eine Klammerziffer, 1 trägt
# "(angefragt)". Weitere 33 tragen eine Klammer, die zum Titel gehört,
# etwa "Dipl.-Kfm. (FH) Florian Rott" oder "MdEP Dr. med. Friedrich
# Pürner (MPH)". Die bleiben, deshalb wird nicht jede Klammer
# entfernt, sondern genau diese beiden Muster.
WEG = re.compile(r"\s*\((?:\d+|angefragt)\)")

# ⚠ Namen, die sich nicht rechnen lassen, sondern von Hand gesetzt
# sind. Sie stehen hier und nirgends sonst.
#
# Peter Stegmaier am 21.12.2026 zum Eintrag "Univ-Prof. Dr. rer. pol.
# Dr. sc. nat. (ETH) Klaus H. Nagels (verstorben: 6.1.24)": "Prof. Dr.
# Klaus H. Nagels (verstorben: 6.1.24)". Er hat dazu festgestellt, dass
# dieser und "Prof. Dr. Dr. rer. pol. Klaus Nagels" zwei verschiedene
# Personen sind, deshalb bekommt jeder einen eigenen Schlüssel.
#
# Ein Ziel von None heißt: diesen Satz weglassen, weil die Person
# schon unter einem anderen Schlüssel steht.
VON_HAND = {
    "6.1.24), klaus": ("nagels, klaus h.",
                       "Prof. Dr. Klaus H. Nagels (verstorben: 6.1.24)",
                       "Nagels"),
    # Ohne "(angefragt)" fällt dieser Satz auf "greiner, wolfgang",
    # der ORCID und drei MVF-Beiträge trägt. Derselbe Mensch.
    "(angefragt), wolfgang": None,
}


def saubermachen(name: str) -> str:
    """Entfernt die freigegebenen Klammerzusätze."""
    return re.sub(r"\s{2,}", " ", WEG.sub("", name or "")).strip()


def nachname_aus(name: str, gemeldet: str) -> str:
    """Der Nachname zum Sortieren.

    ⚠ Dies ändert nur die Sortierung, nie den angezeigten Namen, und es
    führt nie zwei Sätze zusammen. Peter Stegmaier am 21.12.2026 zu
    "Klaus H. Nagels (verstorben: 6.1.24)" und "Klaus Nagels": "das sind
    zwei verschiedene Personen". Gleicher Nachname heißt nicht gleiche
    Person.

    ⚠ Zwei Autorenboxen trugen den Nachnamen "(2)", einer
    "(angefragt)", einer "6.1.24)". Eine Klammer sortiert vor jedem
    Buchstaben, deshalb standen sie auf Platz eins der 5.355.
    """
    g = (gemeldet or "").strip()
    if g[:1].isalpha():
        return g
    # Aus dem gesäuberten Namen das letzte Wort nehmen, das wie ein
    # Nachname aussieht: Großbuchstabe am Anfang, kein Titelkürzel.
    teile = [w for w in re.split(r"[\s,]+", saubermachen(name))
             if w and w[:1].isupper() and "." not in w]
    return teile[-1] if teile else g


# Namenspartikel, die zum Nachnamen gehoeren.
#
# Peter Stegmaier am 21.12.2026: "zusammenlegen, aber drauf achten,
# dass die Namenspartikel erhalten bleiben".
#
# Ohne sie heisst Katharina van Baal nur "Baal" und Juergen in der
# Schmitten nur "Schmitten". Das ist nicht ihr Name.
PARTIKEL = {"von", "van", "de", "der", "den", "das", "dem", "zu", "zum",
            "zur", "ten", "ter", "te", "do", "dos", "da", "di", "del",
            "le", "la", "af", "av", "vom", "am", "op", "in"}


def nachname_mit_partikel(name: str) -> str:
    """Der Nachname samt aller Partikel, die ihm vorangehen."""
    woerter = [w for w in re.split(r"[\s,]+", saubermachen(name)) if w]
    # Vom Ende her: das letzte Wort mit grossem Anfangsbuchstaben und
    # ohne Punkt ist der Kern des Nachnamens.
    kern = None
    for i in range(len(woerter) - 1, -1, -1):
        w = woerter[i]
        if w[:1].isupper() and "." not in w:
            kern = i
            break
    if kern is None:
        return ""
    # Von dort rueckwaerts jedes Partikel einsammeln
    erst = kern
    while erst > 0 and woerter[erst - 1].lower() in PARTIKEL:
        erst -= 1
    return " ".join(woerter[erst:kern + 1])


def zusammenlegen(c, stand: str) -> int:
    """Legt Saetze derselben Person zusammen.

    Dieselbe Person heisst hier: gleicher Name nach dem Saeubern. Je
    Feld gewinnt der gefuellte Wert, bei den MVF-Beitraegen das
    Hoechste, denn beide Saetze zaehlen dieselben Beitraege, nur
    unvollstaendig. Der Schluessel mit Partikel bleibt, weil er den
    vollen Namen traegt.
    """
    doppelt = c.execute("""
        SELECT name FROM person GROUP BY name HAVING count(*) > 1
    """).fetchall()
    weg = 0
    for (name,) in doppelt:
        saetze = c.execute(
            "SELECT id, schluessel, nachname, orcid, einrichtung, profil, "
            "mvf_beitraege FROM person WHERE name = ? ORDER BY id",
            (name,)).fetchall()
        # Der Satz, dessen Schluessel ein Partikel traegt, bleibt
        bleibt = max(saetze, key=lambda r: (
            len(r[1].split(",")[0].split()), -r[0]))
        vereint = {
            "nachname": nachname_mit_partikel(name) or bleibt[2],
            "orcid": next((r[3] for r in saetze if r[3]), ""),
            "einrichtung": next((r[4] for r in saetze if r[4]), ""),
            "profil": next((r[5] for r in saetze if r[5]), ""),
            "mvf": max(r[6] or 0 for r in saetze),
        }
        c.execute("""UPDATE person SET nachname=?, orcid=?, einrichtung=?,
                     profil=?, mvf_beitraege=? WHERE id=?""",
                  (vereint["nachname"], vereint["orcid"],
                   vereint["einrichtung"], vereint["profil"],
                   vereint["mvf"], bleibt[0]))
        for r in saetze:
            if r[0] == bleibt[0]:
                continue
            # Die Verbindungen des wegfallenden Satzes uebernehmen
            c.execute("UPDATE OR IGNORE abstract_person SET person_id=? "
                      "WHERE person_id=?", (bleibt[0], r[0]))
            c.execute("UPDATE OR IGNORE person_standort SET person_id=? "
                      "WHERE person_id=?", (bleibt[0], r[0]))
            c.execute("DELETE FROM abstract_person WHERE person_id=?",
                      (r[0],))
            c.execute("DELETE FROM person_standort WHERE person_id=?",
                      (r[0],))
            c.execute("DELETE FROM person WHERE id=?", (r[0],))
            weg += 1
    return weg


def lies(name: str) -> dict:
    p = DATEN / f"{name}.json"
    if not p.is_file():
        print(f"Nicht da: {p}")
        return {}
    return json.loads(p.read_text(encoding="utf-8"))


def standorte_einspielen(c, stand: str) -> dict:
    """Legt die Standorte an und verknuepft sie mit den Einrichtungen."""
    d = lies("standorte")
    if not d:
        return {}
    nach_datei = {}
    for s in d["standorte"]:
        c.execute("""INSERT INTO standort
            (datei, name, ort, bundesland, ror, lat, lon, studien,
             adresse, quelle, stand)
            VALUES (?,?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(datei) DO UPDATE SET
              name=excluded.name, studien=excluded.studien,
              stand=excluded.stand""",
                  (s["datei"], s["name"], s.get("ort", ""),
                   s.get("land", ""), s.get("ror", ""), s.get("lat"),
                   s.get("lon"), s.get("studien", 0),
                   ADRESSE + s["datei"], QUELLE, d["stand"]))
        sid = c.execute("SELECT id FROM standort WHERE datei=?",
                        (s["datei"],)).fetchone()[0]
        nach_datei[s["datei"]] = sid

        # Die Bruecke zur Einrichtung: erst ueber ROR, dann ueber den
        # Namen. ROR ist eine Kennung, der Name eine Schreibweise.
        treffer = None
        if s.get("ror"):
            treffer = c.execute(
                "SELECT id FROM organisation WHERE ror=?",
                (s["ror"],)).fetchone()
        weg = "ror"
        if not treffer:
            treffer = c.execute(
                "SELECT id FROM organisation WHERE lower(trim(name))=?",
                (s["name"].strip().lower(),)).fetchone()
            weg = "name"
        if treffer:
            c.execute("""INSERT OR REPLACE INTO organisation_standort
                (organisation_id, standort_id, weg, sicherheit, herkunft,
                 stand) VALUES (?,?,?,?,?,?)""",
                      (treffer[0], sid, weg,
                       "gesichert" if weg == "ror" else "erschlossen",
                       QUELLE, d["stand"]))
    return nach_datei


def personen_einspielen(c, standorte: dict) -> int:
    """Legt die Forschenden an."""
    d = lies("personen")
    if not d:
        return 0
    # ⚠ Ein von Hand gesetzter Name bekommt einen neuen Schlüssel. Der
    # alte Satz muss weg, sonst steht die Person zweimal da.
    for alt in VON_HAND:
        c.execute("DELETE FROM person WHERE schluessel = ?", (alt,))
        c.execute("DELETE FROM abstract_person WHERE person_id NOT IN "
                  "(SELECT id FROM person)")
    n = 0
    for schluessel, p in d["personen"].items():
        name = saubermachen(p.get("name", ""))
        nach = (nachname_mit_partikel(p.get("name", ""))
                or nachname_aus(p.get("name", ""), p.get("nachname", "")))
        if schluessel in VON_HAND:
            if VON_HAND[schluessel] is None:
                continue
            schluessel, name, nach = VON_HAND[schluessel]
        c.execute("""INSERT INTO person
            (schluessel, name, nachname, vorname, orcid, einrichtung,
             profil, mvf_beitraege, quelle, stand)
            VALUES (?,?,?,?,?,?,?,?,?,?)
            ON CONFLICT(schluessel) DO UPDATE SET
              name=excluded.name, nachname=excluded.nachname,
              orcid=excluded.orcid,
              mvf_beitraege=excluded.mvf_beitraege,
              stand=excluded.stand""",
                  (schluessel, name, nach,
                   p.get("vorname", ""), p.get("orcid", ""),
                   p.get("einrichtung", ""), p.get("profil", ""),
                   p.get("mvf", 0), QUELLE, d["stand"]))
        n += 1
        datei = p.get("standort_datei", "")
        if datei and datei in standorte:
            pid = c.execute("SELECT id FROM person WHERE schluessel=?",
                            (schluessel,)).fetchone()[0]
            c.execute("""INSERT OR REPLACE INTO person_standort
                (person_id, standort_id, sicherheit, herkunft, stand)
                VALUES (?,?,?,?,?)""",
                      (pid, standorte[datei], "gemeldet", QUELLE,
                       d["stand"]))
    return n


def abstracts_einspielen(c) -> tuple[int, int]:
    """Legt die Kongressbeitraege an und verknuepft die Personen."""
    d = lies("dkvf")
    if not d:
        return 0, 0
    stand = d.get("stand", "")
    na, nv = 0, 0
    for a in d["abstracts"]:
        c.execute("""INSERT INTO abstract
            (quelle_id, doi, titel, jahr, quelle, stand)
            VALUES (?,?,?,?,?,?)
            ON CONFLICT(quelle_id) DO UPDATE SET
              titel=excluded.titel, stand=excluded.stand""",
                  (str(a["id"]), a.get("doi", ""), a.get("titel", ""),
                   a.get("jahr", ""), a.get("quelle", "dkvf"), stand))
        aid = c.execute("SELECT id FROM abstract WHERE quelle_id=?",
                        (str(a["id"]),)).fetchone()[0]
        na += 1
        for teil in a.get("personen", []):
            name = (teil.get("name") or "").strip()
            if not name:
                continue
            # "Suhlrie, Laura" ist schon der Schluessel der Landkarte
            treffer = c.execute(
                "SELECT id FROM person WHERE schluessel=?",
                (name.lower(),)).fetchone()
            if not treffer:
                continue
            c.execute("""INSERT OR REPLACE INTO abstract_person
                (abstract_id, person_id, sicherheit, herkunft, stand)
                VALUES (?,?,?,?,?)""",
                      (aid, treffer[0], "gemeldet",
                       "DKVF-Abstractband", stand))
            nv += 1
    return na, nv


def main() -> None:
    if not DB.is_file():
        print(f"Keine Datenbank. Erst py -I baue_hub.py laufen lassen.")
        sys.exit(1)
    v = sqlite3.connect(DB)
    c = v.cursor()
    c.executescript((HIER / "schema.sql").read_text(encoding="utf-8"))

    standorte = standorte_einspielen(c, "")
    personen = personen_einspielen(c, standorte)
    abstracts, beteiligt = abstracts_einspielen(c)
    vereint = zusammenlegen(c, "")
    v.commit()

    verknuepft = c.execute(
        "SELECT count(*) FROM organisation_standort").fetchone()[0]
    ror = c.execute("SELECT count(*) FROM organisation_standort "
                    "WHERE weg='ror'").fetchone()[0]
    arbeitsort = c.execute(
        "SELECT count(*) FROM person_standort").fetchone()[0]

    print(f"{len(standorte)} Standorte, davon {verknuepft} an einer "
          f"Einrichtung ({ror} über ROR gesichert)")
    print(f"{personen} Forschende, {arbeitsort} mit Arbeitsort, "
          f"{vereint} Doppelsätze zusammengelegt")
    print(f"{abstracts} Kongressbeiträge, {beteiligt} Beteiligungen")
    v.close()


if __name__ == "__main__":
    main()
