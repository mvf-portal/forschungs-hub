-- Nationale Forschungsdatenbank: das Schema
--
-- Der Zweck ist eine Bruecke, die es sonst nirgends gibt. Der
-- Gemeinsame Bundesausschuss weiss nicht, welche seiner gefoerderten
-- Vorhaben im Studienregister stehen, und das BfArM weiss nicht, welche
-- seiner Studien gefoerdert werden. Keines der 861
-- Innovationsfonds-Vorhaben nennt eine DRKS-Nummer, und keine der
-- 22.443 DRKS-Studien nennt ein Foerderkennzeichen. Gemessen am
-- 21.12.2026.
--
-- Diese Datenbank haelt beide Seiten unter einer Kennung zusammen und
-- traegt an jeder Verbindung, wie sicher sie ist und woher sie kommt.
-- Eine Verbindung ohne Herkunft ist eine Behauptung.

PRAGMA journal_mode = WAL;
PRAGMA foreign_keys = ON;

-- ---------------------------------------------------------------
-- Die Knoten
-- ---------------------------------------------------------------

-- Ein gefoerdertes Vorhaben. Heute aus dem Innovationsfonds, spaeter
-- auch aus anderen Foerderlinien.
CREATE TABLE IF NOT EXISTS vorhaben (
  id                 INTEGER PRIMARY KEY,
  kennung            TEXT NOT NULL UNIQUE,  -- unsere eigene, NFH-...
  foerderkennzeichen TEXT,
  foerderer          TEXT,
  titel              TEXT NOT NULL,
  akronym            TEXT,
  status             TEXT,
  start_ym           TEXT,
  ende_ym            TEXT,
  foerdersumme_eur   REAL,
  foerderbereich     TEXT,
  bundesland         TEXT,
  leitung_person     TEXT,
  leitung_institution TEXT,
  quelle             TEXT NOT NULL,         -- woher der Satz stammt
  quelle_id          TEXT,                  -- die Kennung dort
  quelle_url         TEXT,
  stand              TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS vorhaben_fkz ON vorhaben(foerderkennzeichen);

-- Eine registrierte Studie. Heute aus dem DRKS.
CREATE TABLE IF NOT EXISTS studie (
  id            INTEGER PRIMARY KEY,
  register      TEXT NOT NULL,              -- DRKS, ClinicalTrials, ...
  register_id   TEXT NOT NULL,
  titel         TEXT NOT NULL,
  akronym       TEXT,
  status        TEXT,
  registriert   TEXT,
  jahr          INTEGER,
  teilnehmende  INTEGER,
  beginn        TEXT,
  quelle_url    TEXT,
  stand         TEXT NOT NULL,
  UNIQUE (register, register_id)
);
CREATE INDEX IF NOT EXISTS studie_jahr ON studie(jahr);

-- Eine Publikation. Die DOI ist der Schluessel, wo es eine gibt.
CREATE TABLE IF NOT EXISTS publikation (
  id           INTEGER PRIMARY KEY,
  doi          TEXT UNIQUE,
  pmid         TEXT,
  openalex     TEXT,
  titel        TEXT,
  zeitschrift  TEXT,
  issn         TEXT,
  jahr         INTEGER,
  sprache      TEXT,
  art          TEXT,
  frei         INTEGER,                     -- 1 = frei zugaenglich
  adresse      TEXT,
  stand        TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS publikation_jahr ON publikation(jahr);
CREATE INDEX IF NOT EXISTS publikation_issn ON publikation(issn);
CREATE INDEX IF NOT EXISTS publikation_sprache ON publikation(sprache);

-- Eine Einrichtung. Aus der schon zusammengefuehrten Landkarte.
CREATE TABLE IF NOT EXISTS organisation (
  id           INTEGER PRIMARY KEY,
  schluessel   TEXT NOT NULL UNIQUE,
  name         TEXT NOT NULL,
  typ          TEXT,
  ror          TEXT,
  ort          TEXT,
  bundesland   TEXT,
  laengengrad  REAL,
  breitengrad  REAL,
  internet     TEXT,
  stand        TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS organisation_ror ON organisation(ror);

-- Ein Themenfeld, wie die Knowledge-Hubs es schneiden.
CREATE TABLE IF NOT EXISTS hub (
  id       INTEGER PRIMARY KEY,
  kuerzel  TEXT NOT NULL UNIQUE,
  name     TEXT NOT NULL,
  adresse  TEXT
);

-- ---------------------------------------------------------------
-- Die Kanten. Jede traegt ihre Herkunft und ihre Sicherheit.
-- ---------------------------------------------------------------
--
-- sicherheit:
--   gesichert   beide Seiten nennen einander, oder eine amtliche Quelle
--   gemeldet    eine Seite nennt die andere
--   erschlossen ueber Titel, Jahr oder Ort gerechnet, nachzusehen
--
-- Eine erschlossene Kante geht nie ohne Nachschau in einen Text.

CREATE TABLE IF NOT EXISTS vorhaben_studie (
  vorhaben_id  INTEGER NOT NULL REFERENCES vorhaben(id),
  studie_id    INTEGER NOT NULL REFERENCES studie(id),
  sicherheit   TEXT NOT NULL,
  mass         REAL,
  herkunft     TEXT NOT NULL,
  stand        TEXT NOT NULL,
  PRIMARY KEY (vorhaben_id, studie_id)
);

CREATE TABLE IF NOT EXISTS vorhaben_publikation (
  vorhaben_id    INTEGER NOT NULL REFERENCES vorhaben(id),
  publikation_id INTEGER NOT NULL REFERENCES publikation(id),
  sicherheit     TEXT NOT NULL,
  herkunft       TEXT NOT NULL,
  stand          TEXT NOT NULL,
  PRIMARY KEY (vorhaben_id, publikation_id)
);

CREATE TABLE IF NOT EXISTS studie_publikation (
  studie_id      INTEGER NOT NULL REFERENCES studie(id),
  publikation_id INTEGER NOT NULL REFERENCES publikation(id),
  art            TEXT,          -- Ergebnispublikation, Protokoll, ...
  sicherheit     TEXT NOT NULL,
  mass           REAL,
  herkunft       TEXT NOT NULL,
  stand          TEXT NOT NULL,
  PRIMARY KEY (studie_id, publikation_id)
);

CREATE TABLE IF NOT EXISTS vorhaben_organisation (
  vorhaben_id     INTEGER NOT NULL REFERENCES vorhaben(id),
  organisation_id INTEGER NOT NULL REFERENCES organisation(id),
  rolle           TEXT,
  sicherheit      TEXT NOT NULL,
  herkunft        TEXT NOT NULL,
  stand           TEXT NOT NULL,
  PRIMARY KEY (vorhaben_id, organisation_id, rolle)
);

CREATE TABLE IF NOT EXISTS studie_organisation (
  studie_id       INTEGER NOT NULL REFERENCES studie(id),
  organisation_id INTEGER NOT NULL REFERENCES organisation(id),
  rolle           TEXT,
  sicherheit      TEXT NOT NULL,
  herkunft        TEXT NOT NULL,
  stand           TEXT NOT NULL,
  PRIMARY KEY (studie_id, organisation_id, rolle)
);

CREATE TABLE IF NOT EXISTS studie_hub (
  studie_id   INTEGER NOT NULL REFERENCES studie(id),
  hub_id      INTEGER NOT NULL REFERENCES hub(id),
  weg         TEXT,            -- ICD oder Stichwort
  sicherheit  TEXT NOT NULL,
  herkunft    TEXT NOT NULL,
  stand       TEXT NOT NULL,
  PRIMARY KEY (studie_id, hub_id)
);

CREATE TABLE IF NOT EXISTS vorhaben_hub (
  vorhaben_id INTEGER NOT NULL REFERENCES vorhaben(id),
  hub_id      INTEGER NOT NULL REFERENCES hub(id),
  weg         TEXT,
  sicherheit  TEXT NOT NULL,
  herkunft    TEXT NOT NULL,
  stand       TEXT NOT NULL,
  PRIMARY KEY (vorhaben_id, hub_id)
);

-- ---------------------------------------------------------------
-- Woher jeder Lauf kam
-- ---------------------------------------------------------------

CREATE TABLE IF NOT EXISTS lauf (
  id         INTEGER PRIMARY KEY,
  skript     TEXT NOT NULL,
  begonnen   TEXT NOT NULL,
  beendet    TEXT,
  bemerkung  TEXT
);

-- ---------------------------------------------------------------
-- Sichten fuer die taegliche Frage
-- ---------------------------------------------------------------

-- Was zu einem Vorhaben bekannt ist, auf einen Blick.
CREATE VIEW IF NOT EXISTS v_vorhaben_ueberblick AS
SELECT
  v.kennung,
  v.foerderkennzeichen,
  v.titel,
  v.akronym,
  v.status,
  v.foerdersumme_eur,
  (SELECT count(*) FROM vorhaben_studie vs
     WHERE vs.vorhaben_id = v.id)            AS studien,
  (SELECT count(*) FROM vorhaben_publikation vp
     WHERE vp.vorhaben_id = v.id)            AS publikationen,
  (SELECT count(*) FROM vorhaben_publikation vp
     JOIN publikation p ON p.id = vp.publikation_id
     WHERE vp.vorhaben_id = v.id AND p.sprache = 'de') AS deutsch,
  (SELECT count(*) FROM vorhaben_publikation vp
     JOIN publikation p ON p.id = vp.publikation_id
     WHERE vp.vorhaben_id = v.id AND p.frei = 1)       AS frei,
  (SELECT group_concat(h.kuerzel, ', ') FROM vorhaben_hub vh
     JOIN hub h ON h.id = vh.hub_id
     WHERE vh.vorhaben_id = v.id)            AS hubs
FROM vorhaben v;

-- Die Luecke: gefoerdert, aber nichts gefunden.
CREATE VIEW IF NOT EXISTS v_ohne_spur AS
SELECT v.kennung, v.foerderkennzeichen, v.titel, v.status, v.ende_ym
FROM vorhaben v
WHERE NOT EXISTS (SELECT 1 FROM vorhaben_publikation vp
                    WHERE vp.vorhaben_id = v.id)
  AND NOT EXISTS (SELECT 1 FROM vorhaben_studie vs
                    WHERE vs.vorhaben_id = v.id);

-- Was eine Studie an Publikationen hat.
CREATE VIEW IF NOT EXISTS v_studie_ueberblick AS
SELECT
  s.register, s.register_id, s.titel, s.jahr, s.status,
  (SELECT count(*) FROM studie_publikation sp
     WHERE sp.studie_id = s.id)              AS publikationen,
  (SELECT count(*) FROM studie_publikation sp
     WHERE sp.studie_id = s.id
       AND sp.art IN ('Ergebnispublikation', 'Studienprotokoll'))
                                             AS ergebnis_oder_protokoll,
  (SELECT group_concat(h.kuerzel, ', ') FROM studie_hub sh
     JOIN hub h ON h.id = sh.hub_id
     WHERE sh.studie_id = s.id)              AS hubs
FROM studie s;

-- ---------------------------------------------------------------
-- Die Bestaende der Studienlandkarte
--
-- Peter Stegmaier am 20.12.2026: "Eigentlich muessten wir doch alles
-- im nationalen Forschungs-Hub zusammenfuehren, aber auch einzeln
-- bestehen lassen."
--
-- Also liegt hier alles zusammen, und die einzelnen Angebote bleiben
-- als eigene Auftritte bestehen und holen ihre Daten von hier.
-- ---------------------------------------------------------------

-- Eine forschende Person. Quelle ist heute die Studienlandkarte, die
-- sie aus vier Bestaenden zusammengetragen hat.
CREATE TABLE IF NOT EXISTS person (
  id            INTEGER PRIMARY KEY,
  schluessel    TEXT NOT NULL UNIQUE,   -- "nachname, vorname"
  name          TEXT NOT NULL,
  nachname      TEXT,
  vorname       TEXT,
  orcid         TEXT,
  einrichtung   TEXT,
  profil        TEXT,                   -- Autorenseite auf m-vf.de
  mvf_beitraege INTEGER DEFAULT 0,
  quelle        TEXT NOT NULL,
  stand         TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS person_name ON person(nachname);
CREATE INDEX IF NOT EXISTS person_orcid ON person(orcid);

-- Ein Forschungsstandort mit Profilseite und Koordinaten.
CREATE TABLE IF NOT EXISTS standort (
  id          INTEGER PRIMARY KEY,
  datei       TEXT NOT NULL UNIQUE,
  name        TEXT NOT NULL,
  ort         TEXT,
  bundesland  TEXT,
  ror         TEXT,
  lat         REAL,
  lon         REAL,
  studien     INTEGER DEFAULT 0,
  adresse     TEXT NOT NULL,            -- die Profilseite im Netz
  quelle      TEXT NOT NULL,
  stand       TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS standort_ror ON standort(ror);

-- Ein Kongressbeitrag, heute die Abstracts des DKVF.
CREATE TABLE IF NOT EXISTS abstract (
  id        INTEGER PRIMARY KEY,
  quelle_id TEXT NOT NULL UNIQUE,
  doi       TEXT,
  titel     TEXT NOT NULL,
  jahr      TEXT,
  quelle    TEXT NOT NULL,
  stand     TEXT NOT NULL
);

-- Welche Einrichtung hat eine Standortseite
CREATE TABLE IF NOT EXISTS organisation_standort (
  organisation_id INTEGER NOT NULL REFERENCES organisation(id),
  standort_id     INTEGER NOT NULL REFERENCES standort(id),
  weg             TEXT NOT NULL,
  sicherheit      TEXT NOT NULL,
  herkunft        TEXT NOT NULL,
  stand           TEXT NOT NULL,
  PRIMARY KEY (organisation_id, standort_id)
);

-- Wer an einem Kongressbeitrag beteiligt war
CREATE TABLE IF NOT EXISTS abstract_person (
  abstract_id INTEGER NOT NULL REFERENCES abstract(id),
  person_id   INTEGER NOT NULL REFERENCES person(id),
  sicherheit  TEXT NOT NULL,
  herkunft    TEXT NOT NULL,
  stand       TEXT NOT NULL,
  PRIMARY KEY (abstract_id, person_id)
);

-- Wo eine Person arbeitet
CREATE TABLE IF NOT EXISTS person_standort (
  person_id   INTEGER NOT NULL REFERENCES person(id),
  standort_id INTEGER NOT NULL REFERENCES standort(id),
  sicherheit  TEXT NOT NULL,
  herkunft    TEXT NOT NULL,
  stand       TEXT NOT NULL,
  PRIMARY KEY (person_id, standort_id)
);
