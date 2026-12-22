# Nationale Forschungsdatenbank

Arbeitsordner für den Nationalen Forschungs-Hub. Begriff von Peter
Stegmaier am 20.12.2026.

## Wozu

Der Gemeinsame Bundesausschuss weiß nicht, welche seiner geförderten
Vorhaben im Studienregister stehen. Das BfArM weiß nicht, welche seiner
Studien gefördert werden.

Gemessen am 21.12.2026 in allen Spalten beider Bestände:

- **0 von 861** Innovationsfonds-Vorhaben nennen eine DRKS-Nummer
- **0 von 22.443** DRKS-Studien nennen ein Förderkennzeichen

Diese Datenbank hält beide Seiten unter einer Kennung zusammen, dazu die
Publikationen, die Einrichtungen und die Themenfelder der
Knowledge-Hubs. An jeder Verbindung steht, wie sicher sie ist und woher
sie kommt.

## Der Stand

Gerechnet am 21.12.2026 mit `baue_hub.py` und
`verbinde_vorhaben_studien.py`.

| Knoten | Zahl |
|---|---:|
| geförderte Vorhaben | 861 |
| registrierte Studien | 22.443 |
| Publikationen | 18.079 |
| Einrichtungen | 20.611 |
| Themenfelder | 21 |

| Kante | Zahl |
|---|---:|
| Studie zu Publikation | 18.246 |
| **Vorhaben zu Studie** | **472** |
| Vorhaben zu Publikation | 1.064 |
| Studie zu Themenfeld | 6.186 |
| Vorhaben zu Einrichtung | 219 |

**391 von 861 Vorhaben** haben jetzt mindestens eine Studie, 462 Studien
sind betroffen. Vor diesem Lauf waren es null.

## Die Skripte

| Skript | was es tut | Ausgabe |
|---|---|---|
| `baue_hub.py` | spielt alle vorhandenen Messungen in die Datenbank | `db\forschungs-hub.sqlite` |
| `verbinde_vorhaben_studien.py` | rechnet die Brücke Vorhaben zu Studie auf drei Wegen | Kanten in `vorhaben_studie` |
| `was_nur_hier_sichtbar_ist.py` | zählt, was erst durch die Zusammenführung sichtbar wird | `messungen\WAS-NUR-HIER-SICHTBAR-IST.md` |
| `nachschau_erschlossene.py` | legt die erschlossenen Verbindungen zur Durchsicht vor und liest die Urteile ein | `messungen\nachschau-erschlossene.csv` |
| `baue_ansicht.py` | baut die Portalseiten aus der Datenbank | `docs\index.html`, `docs\innovationsfonds.html` |
| `spiele_landkarte_ein.py` | nimmt Forschende, Standorte und DKVF-Abstracts der Studienlandkarte auf | neue Tabellen `person`, `standort`, `abstract` |
| `standortbezug.py` | schreibt die Brücke zu den Standortprofilen | `messungen\standortbezug.json` |
| `pruefe_hubzuordnung.py` | misst, wie treffsicher die Themenfelder zugeordnet sind | nur Ausgabe |
| `gattung.py` | erschließt die Gattung einer Einrichtung aus dem Namen, räumt den Sortierschlüssel auf | Modul, allein aufgerufen misst es |
| `spiele_mvf_ein.py` | nimmt die MVF-Beiträge auf und verbindet sie | ändert die Datenbank |
| `pruefe_crossref.py` | prüft die Crossref-Zuordnungen nach, `--loeschen` entfernt die unplausiblen | ändert die Datenbank, schreibt `messungen\crossref-verworfen.csv` |
| `mail_gepris.py` | legt einen Brief als Outlook-Entwurf ab, sendet nichts. `--brief gepris` (Standard) die Anfrage an die DFG wegen GEPRIS, `--brief dnvf` den Brief an Mirko Eichner vom DNVF wegen der DKVF-Abstracts, `--brief levan` die Arbeitsanweisung für die zwei Dateien auf dem MVF-Server, `--brief gba` die Antwort an Christian Igel vom G-BA mit der Bitte um den dauerhaft gültigen Link zur maschinenlesbaren Fassung der Beschlüsse nach Paragraf 35a SGB V. Fehlt die Adressdatei, wird der Entwurf ohne Empfänger abgelegt, Outlook sendet dann nichts. Ein Block zwischen drei Rückstrichen wird als `<pre>` gesetzt und von der Prüfung auf Semikolon und Gedankenstrich ausgenommen, weil Quelltext keine Satzzeichen trägt. Steht ein Entwurf mit demselben Betreff schon im Ordner Entwürfe, wird er neu geschrieben statt verdoppelt. Der Text steht in `ENTWURF-ANFRAGE-GEPRIS.md` zwischen den beiden Trennlinien, die Adresse in `empfaenger-gepris.txt` (nicht versioniert, fehlt sie, bricht das Skript ab). `--nur-text` zeigt den Brief, ohne Outlook anzufassen. Prüft vor dem Ablegen auf Semikolon, Gedankenstrich und die Zeichenketten der Zeile `**Pflicht:**` im Brief | Entwurf im Outlook-Ordner Entwürfe |
| `baue_listen.py` | baut die durchsuchbaren Bestandslisten, auf die die Zahlen der Startseite zeigen | vier Seiten in `docs` |
| `umlaute.py` | setzt in den Erzeugnissen echte Umlaute | ändert die Erzeugnisse |

Die Reihenfolge ist zwingend. `baue_hub.py` legt die Datenbank neu an und
schiebt die vorige Fassung auf `.sqlite.vor-<datum>` beiseite.

```
py -I baue_hub.py
py -I verbinde_vorhaben_studien.py
py -I nachschau_erschlossene.py --einlesen
py -I was_nur_hier_sichtbar_ist.py
py -I pruefe_crossref.py --loeschen
py -I spiele_mvf_ein.py
py -I spiele_landkarte_ein.py
py -I baue_ansicht.py
py -I baue_listen.py
```

⚠ `nachschau_erschlossene.py --einlesen` gehört in die Kette, weil
`baue_hub.py` die Datenbank neu anlegt. Ohne diesen Schritt sind die
bestätigten und verworfenen Urteile nach jedem Neubau weg. Die Urteile
selbst liegen in `messungen\nachschau-erschlossene.csv` und überleben
den Neubau.

**Kein Skript hier ruft etwas ab.** Jede Zeile kommt aus einer Datei, die
schon gemessen ist. Das hält den Bau kostenlos und wiederholbar. Wer
neue Daten braucht, lässt erst die Messskripte in
`..\dienstleister-gesundheit` laufen.

## Die drei Sicherheitsstufen

Jede Kante trägt eine davon:

| Stufe | heißt | Beispiel |
|---|---|---|
| `gesichert` | beide Seiten nennen einander, oder eine amtliche Quelle | dieselbe DOI steht im Register und in den Fördermetadaten |
| `gemeldet` | eine Seite nennt die andere | das DRKS-Feld `trialResults.publications` |
| `erschlossen` | über Titel, Jahr oder Ort gerechnet | Titeldeckung über beiden Schranken |

**Eine erschlossene Kante geht ohne Nachschau in keinen Text.** Die
Abfrage dafür:

```sql
select * from vorhaben_studie where sicherheit = 'erschlossen'
order by mass desc;
```

## Die drei Wege zur Brücke

`verbinde_vorhaben_studien.py` rechnet nacheinander, eine stärkere
Verbindung überschreibt eine schwächere.

**Erstens, über die gemeinsame Publikation.** Das Vorhaben nennt eine
DOI in den Fördermetadaten, die Studie nennt dieselbe DOI im Register.
Beide Seiten sind unabhaengig voneinander gesichert, die Verbindung ist
es damit auch. Ergebnis: 126.

**Zweitens, über das Akronym.** Beide Seiten führen Akronyme, und eines
wie TeamBaby oder RubiN ist in der Praxis eindeutig. Verlangt werden
mindestens fünf Zeichen, denn AOK oder DMP träfe zu viel. Dazu muss das
Jahresfenster passen. Ein Akronym, das auf mehr als drei Studien passt,
wird verworfen. Ergebnis: 258, drei Akronyme verworfen.

**Drittens, über den Titel.** Dasselbe Verfahren wie in
`..\dienstleister-gesundheit\gleiche_arbeiten_ab.py`, mit Jaccard und
Deckung und beiden Schranken. Ergebnis: 88.

## Die vier Ebenen, und warum sie zu verwechseln waren

Peter Stegmaier am 20.12.2026: „Die Abgrenzung Studienlandkarte zu
nationaler Forschungs-Hub muss geschärft werden", „Die Inhalte
überschneiden sich, bei Standorten, Instituten etc." und „man weiß
nicht, was die Metaebene ist und was nicht".

Gemessen am 20.12.2026:

| Angebot | Was es ist | Umfang |
|---|---|---|
| knowledge-hubs.m-vf.de | das Dach über alle Themenfelder | 21 Felder |
| wissen.m-vf.de | **ein Themenfeld unter 21**, Platz 15 | 130 Studien |
| studien.m-vf.de | Standorte, Einrichtungen, Forschende | 63 Profile |
| forschung.m-vf.de | der Gesamtbestand und die Verbindungen | 27.943 Kanten |

**Der Kern der Verwechslung:** `wissen.m-vf.de` verspricht „Ein Zugang
zu allen wichtigen Datenbanken", also fast wortgleich das, was
`knowledge-hubs.m-vf.de` als Dach sagt. Im Bestand ist es aber ein Fach
wie Onkologie oder Schlaf, mit 130 Studien auf Platz 15 von 21.

Peters Entscheidung: **beides, aber sichtbar getrennt.** Die Seite
bleibt, sagt aber oben, was sie ist, und verweist für das Ganze auf das
Dach und auf den Forschungs-Hub. **Diese Änderung steht noch aus**, sie
betrifft `versorgungsforschung-portal`, ein eigenes Repo mit eigener
Baukette.

### Die Überschneidung war keine Doppelarbeit

Die 2.564 geprüft eingeordneten Einrichtungen der Landkarte sind genau
die 2.563 Einträge, deren Gattung im Hub belegt ist. Der Hub holt sie
schon von dort und rechnet 18.047 weitere aus dem Namen. Es ist also
eine Lieferkette, keine zweite Erfassung.

### ⚠ Die Namen der Forschenden, und was daran von Hand steht

Peter Stegmaier am 21.12.2026, nachdem er die hinten sortierten Namen
sehen wollte:

| Seine Anweisung | Was daraus wurde |
|---|---|
| „Die Zahlen in Klammern hinter den Namen kannst du löschen, das sind sicher nur Hinweise auf Affiliationen" | zwei Namen bereinigt |
| „(angefragt) auch" | ein Name bereinigt, der Satz fiel auf einen vorhandenen |
| „Prof. Dr. Klaus H. Nagels (verstorben: 6.1.24)" | von Hand gesetzt, siehe `VON_HAND` |
| „das sind zwei verschiedene Personen" | gleicher Nachname heißt nicht gleiche Person, nie zusammenführen |

**Nicht jede Klammer darf weg.** Gemessen am 21.12.2026 tragen 33
weitere Namen eine Klammer, die zum Titel gehört, etwa
„Dipl.-Kfm. (FH) Florian Rott" oder „MdEP Dr. med. Friedrich Pürner
(MPH)". Deshalb entfernt `WEG` genau zwei Muster, nicht alle Klammern.

**Das Muster für den Nachnamen hieß erst `[A-Za-zÄÖÜäöüß]`.** Damit
standen John Øvretveit, Makbule Şenel und Artiomas Širvys hinten, weil
Ø, Ş und Š keine deutschen Umlaute sind. Jetzt entscheidet
`isalpha()`, das jeden Buchstaben kennt.

**`nachname` muss in die UPDATE-Liste.** Ohne das blieb „6.1.24)" als
Nachname stehen, obwohl `nachname_aus()` „Nagels" lieferte. Ein zweiter
Lauf hat dann keine Wirkung, und das fällt nicht auf.

### Die sieben doppelten Forschenden sind zusammengelegt

Peter Stegmaier am 21.12.2026: „zusammenlegen, aber drauf achten, dass
die Namenspartikel erhalten bleiben".

Die Studienlandkarte führte sieben Personen zweimal, je einmal mit und
einmal ohne Namenspartikel im Schlüssel. `zusammenlegen()` legt sie
zusammen, `nachname_mit_partikel()` hält den Namen vollständig.
Gemessen am 21.12.2026:

| Name | war | ist |
|---|---|---|
| Katharina van Baal | Baal | **van Baal** |
| Werner de Cruppé | Cruppé | **de Cruppé** |
| Jürgen in der Schmitten | Schmitten | **in der Schmitten** |
| Marjan van den Akker | Akker | **van den Akker** |
| Christoph de Millas | Millas | **de Millas** |
| Heike van de Sand | Sand | **van de Sand** |
| Philipp von Gallwitz | Gallwitz | **von Gallwitz** |

Beim Zusammenlegen gewinnt je Feld der gefüllte Wert, bei den
MVF-Beiträgen das Höchste, denn beide Sätze zählen dieselben Beiträge,
nur unvollständig. Dadurch stehen Einrichtung, Profil und Beitragszahl
jetzt gemeinsam an einem Satz, was vorher auf zwei verteilt war.

**Die Partikelliste wirkt auf alle Namen.** 71 Nachnamen tragen jetzt
ihr Partikel, von „De Bock" bis „vom Dahl". Geprüft auf Fehlgriffe bei
den mehrdeutigen Partikeln „in", „am", „op", „te", „la", „le", „do",
„af" und „da": nur „in der Schmitten", „da Silva" und „Da Silva", alle
drei richtig.

**Inge van den Akker-Scheek bleibt getrennt** von Marjan van den Akker.
Gleicher Namensanfang heißt nicht gleiche Person, so wie bei den
beiden Nagels.

Der Bestand steht damit bei **5.347 Forschenden**.

### Alles zusammenführen, einzeln bestehen lassen

Peter am 20.12.2026: „Eigentlich müssten wir doch alles im nationalen
Forschungs-Hub zusammenführen, aber auch einzeln bestehen lassen."

`spiele_landkarte_ein.py` nimmt deshalb auf, was bisher nur die
Landkarte hatte. Gemessen am 20.12.2026:

| | |
|---|---|
| Forschende | 5.355, davon 342 mit ORCID und 762 mit MVF-Beitrag |
| Standortprofile | 63, davon 52 an einer Einrichtung des Hubs, 41 über ROR gesichert |
| Kongressbeiträge | 600 aus dem DKVF, mit 2.521 Beteiligungen |

Die Forschenden stehen als fünfte Liste unter `forschende.html`. Die
Einrichtungsliste trägt in der Spalte Verweise ein **Profil**, wo ein
Standort hinterlegt ist.

**Die Landkarte bleibt die pflegende Quelle.** Der Hub führt zusammen.

## Wo der Hub hingehört

Entschieden am 20.12.2026 von Peter Stegmaier:

| Frage | Entscheidung |
|---|---|
| Adresse | **forschung.m-vf.de** |
| Verhältnis zur Landkarte | **Hub als Unterbau, Landkarte als Sicht darauf** |

Vorbereitet ist alles bis auf DNS und Repo, die Schritte stehen in
`MONTAG-21-12-2026.md`. Die Seiten liegen deshalb jetzt in `docs`, dem
Ordner, den GitHub Pages ohne Umbau lesen kann, und `docs\CNAME` nennt
die Adresse. Die Navigationsleiste verweist schon auf
`wissen.m-vf.de` und `studien.m-vf.de`.

Der zweite Teil, die Landkarte aus dem Hub zu speisen statt aus einem
eigenen DRKS-Export, ist ein eigener Arbeitsschritt.

## ⚠ Sechs Themenfelder sind zu weit geschnitten

`pruefe_hubzuordnung.py` misst je Feld, wie viele der zugeordneten
Studien das Thema auch im Titel nennen. Das ist eine untere Schranke,
denn ein Titel nennt nicht alles. Unter 25 Prozent ist eine Regel aber
zu weit. Gemessen am 20.12.2026:

| Feld | Studien | im Titel | Anteil |
|---|---|---|---|
| Impfen | 326 | 26 | 8 % |
| Genom und Präzision | 271 | 29 | 11 % |
| Geschlecht und Gesundheit | 122 | 16 | 13 % |
| Klima und Gesundheit | 73 | 14 | 19 % |
| Nichtübertragbare Krankheiten | 108 | 23 | 21 % |
| Patientensicherheit | 96 | 22 | 23 % |

Am besten stehen Kinder und Jugendliche mit 71 Prozent und Onkologie
mit 63.

**Die Ursache bei Impfen** steht in
`..\dienstleister-gesundheit\hub-zuordnung.json`: die Regel zieht den
ICD-Bereich `A00-B99`, also sämtliche Infektionskrankheiten, und dazu
die Begriffe „Praevention", „Screening" und „Frueherkennung". Damit
fällt jede HIV-Kohorte und jede Koloskopie-Beratung ins Impffeld.

**Die Regeln liegen in einem anderen Projektordner.** Sie zu ändern
betrifft auch die Hub-Portale, deshalb steht die Berichtigung aus und
gehört Peter Stegmaier vorgelegt.

## Monitor Versorgungsforschung im eigenen Bestand

Eine Arbeit kommt in den Hub, wenn sie an einer registrierten Studie
oder einem geförderten Vorhaben hängt. Ein MVF-Beitrag nennt weder eine
DRKS-Nummer noch ein Förderkennzeichen, deshalb standen von 1.550
Beiträgen nur zwei im Hub.

`spiele_mvf_ein.py` nimmt alle Beiträge mit DOI aus
`..\mvf-sichtbarkeit\cms-beitraege.csv` auf und sucht drei
Verbindungen: das Akronym eines Vorhabens im Titel, das Akronym einer
Studie im Titel, und die Titeldeckung.

Gemessen am 20.12.2026: 853 Beiträge im Bestand, 17 Verbindungen zu
Vorhaben, 60 zu Studien, 783 ohne Verbindung. Die 783 stehen als
eigener Bestand da, auffindbar über den Blattnamen in der Suche.

**Das Skript gehört in die Laufkette vor `baue_ansicht.py`**, sonst
fehlen die Beiträge nach jedem Neubau der Datenbank.

## ⚠ Der Weg über Crossref hat Unsinn geliefert

Das DRKS hat ein Freitextfeld, in das Forschende ihre
Veröffentlichungen als Satz eintragen, etwa „deutscher Abschlussbericht
zur Klinischen Prüfung SKADI". Dieser Satz wurde bei Crossref gesucht.
**Crossref gibt auf eine unscharfe Suche immer das Nächstbeste zurück**,
dazu einen Score, den wir nicht mitgeschrieben haben. So standen im
Bestand ein Kant-Vergleich von 2008, Stichworte aus einem
Polnisch-Wörterbuch, eine Brandschutznorm und das
Finanzmarktintegritätsstärkungsgesetz.

`pruefe_crossref.py` rechnet drei Prüfungen, eine reicht zum Verwerfen:

| Prüfung | Treffer | |
|---|---|---|
| Art taugt nicht | 288 | Wörterbucheintrag, Heft, Norm, Gutachten. Ein Cochrane-Review steht in Crossref als `reference-entry`, deshalb holt `medizinisch()` ihn zurück |
| Fach taugt nicht | 74 | Theologie, Buchwesen, Interne Revision. `DOCH` holt zurück, was Gesundheit im Blattnamen trägt |
| zu früh und zu fern | 545 | erschienen vor der Registrierung **und** Wortdeckung unter 0,25. Zwei unabhängige Anzeichen, eines allein genügt nicht |

Gemessen am 20.12.2026: 907 von 3.916 entfernt, 23,2 Prozent. Dazu 753
Arbeiten, die danach an nichts mehr hingen. Was ging, steht mit Grund in
`messungen\crossref-verworfen.csv`.

**Die Wortdeckung allein taugt nicht.** Eine Freitextangabe wie
„Zierden K, Kurzrock L. Int J Prosthodont" ist eine Literaturangabe mit
Autorennamen, nicht der Titel, und deckt sich deshalb nicht mit dem
gefundenen Titel, obwohl der Treffer stimmt.

## ⚠ Die Vorhabenslinks führten ins Leere

Die Spalte `quelle_url` der Vorhaben enthält eine Adresse ohne
Rechnernamen, etwa `/projekte/integral.2`. Als `href` geschrieben
führte sie im Browser auf den eigenen Rechner statt zum Gemeinsamen
Bundesausschuss. Seit dem 20.12.2026 steht `GBA` davor, also
`https://innovationsfonds.g-ba.de/`.

Dieselbe Prüfung gilt für jede Adresse aus einer Quelle: wenn sie
nicht mit `http` beginnt, ist sie unvollständig.

## ⚠ Die Portaladressen standen falsch im Quelltext

Bis zum 20.12.2026 enthielt die HUBS-Tabelle in `baue_hub.py` erfundene
Adressen der Form `onkologie-wissen.de`. Die Portale liegen aber unter
`onkologie.m-vf.de`, und die Versorgungsforschung unter `wissen.m-vf.de`.
Keine dieser Adressen hätte funktioniert.

Jetzt liest `adresse_aus_cname()` die Adresse aus der Datei `CNAME` des
jeweiligen Portalordners, also der Datei, die GitHub Pages ohnehin
auswertet. Drei Hub-Kürzel heißen dort anders als der Ordner:

| Kürzel | Ordner | Adresse |
|---|---|---|
| ki | `ki-gesundheit-portal` | ki.m-vf.de |
| klima | `klima-gesundheit-portal` | klima.m-vf.de |
| versorgungsforschung | `versorgungsforschung-portal` | wissen.m-vf.de |

**Eine Adresse wird nie geraten, sie wird nachgesehen.** Hausregel 1.

## ⚠ Drei Fallen, die Zeit gekostet haben

**Die Spalte „Innofonds-Vorhaben" der Organisationslandkarte ist eine
ANZAHL, kein Verweis.** Sie enthält Werte wie 23 und 104. Wer sie als
Förderkennzeichen liest, bekommt null Kanten. Der tragfähige Weg ist
die Leitungsinstitution des Vorhabens gegen die Namen und
Namensvarianten der Landkarte, normiert um Rechtsformen und
Ortszusätze. Das traf 219 von 857, die uebrigen 638
Leitungsinstitutionen stehen nicht in der Landkarte.

**Zwei Hub-Dateien heißen anders als die Portale.** Es gibt
`longevity-drks.csv` und `versorgungsforschung-drks.csv`, nicht
`seltene-drks.csv` und `zahn-drks.csv`. Die HUBS-Tabelle in
`baue_hub.py` muss zu den Dateien in
`..\dienstleister-gesundheit\messungen\hubs\` passen, sonst fehlen
stillschweigend Zuordnungen.

**Ein Docstring mit einem Windows-Pfad braucht `r"""`.** Der Pfad
`..\dienstleister-gesundheit\...` enthält `\d`, und das ist in einem
gewöhnlichen String eine ungültige Escape-Sequenz. Python warnt nur,
läuft aber weiter. Siehe `[[heredoc-frisst-backslash]]`.

## Die Sichten

Drei Sichten beantworten die häufigen Fragen ohne Join von Hand:

```sql
select * from v_vorhaben_ueberblick where publikationen > 0
order by publikationen desc;

select * from v_ohne_spur where status like '%bgeschlossen%';

select * from v_studie_ueberblick where ergebnis_oder_protokoll = 0;
```

## Was erst durch die Zusammenführung sichtbar wird

Steht in `messungen\WAS-NUR-HIER-SICHTBAR-IST.md`, gerechnet am
21.12.2026. Die fünf Zahlen, die keine Einzelquelle hergibt:

| Frage | Befund |
|---|---:|
| geförderte Studien ohne gemeldetes Ergebnis | 256 Vorhaben |
| Publikationen, die das Register nicht kennt | 874 |
| Arbeiten an registrierten Studien ohne Förderangabe | 17.024 |
| Förderung ohne jede Spur | 375 Vorhaben, 172 davon beendet |
| Sprache der Förderpublikationen | 849 englisch, 25 deutsch |

Die Kennzahl der KI-Spurenprüfung liegt bei 2,4 je 1.000 Wörter. Zum
Einordnen: ein von Roski selbst geschriebener Text liegt bei 3,2.

## ⚠ Wie die Seiten geschrieben werden

Peter Stegmaier am 20.12.2026, in dieser Reihenfolge:

1. **„Umlaute bitte ändern."** In allem, was gelesen wird, stehen echte
   Umlaute. Dafür sorgt `umlaute.py`, und die Bauskripte rufen es selbst
   auf. Eine blinde Ersetzung geht nicht, denn Adresse, Anlass, Quelle
   und Sequenz tragen dieselben Buchstabenfolgen. Deshalb eine
   Wortliste.
2. **„Textarbeit. So formulieren, dass man das versteht."** Gemeint war
   der Satz „Eine erschlossene Verbindung geht ohne Nachschau in keinen
   Text." Niemand versteht ihn, der nicht weiß, wie wir rechnen.
   Gestrichen sind auch Kante, Deposit, Spur, Konsortialführung,
   Jahresfenster und Titeldeckung. Die drei Sicherheitsstufen heißen auf
   den Seiten jetzt in ganzen Sätzen, was sie bedeuten.
3. **„Das Blatt: das publizierende Medium oder Verlagshaus."** Nicht die
   Zeitschrift liefert die Förderangabe mit, sondern der Verlag, der die
   DOI anmeldet.
4. **„Die Darstellung der 862 verengt auf den Innofonds."** Die
   Startseite zeigt den Studien- und Arbeitsbestand als Ganzes. Die 861
   Vorhaben und die 2,06 Milliarden Euro stehen auf
   `innovationsfonds.html`, weil sie nur für diesen einen Förderer
   gelten.
5. **„Was sind das für Publikationen? Warum steht da ein nein?"** Die
   Förderertabelle zählte den G-BA doppelt, denn der Innovationsfonds
   ist eine seiner Förderlinien. Jetzt hat sie vier Spalten und sagt an
   jeder Zeile, was die Zahl bedeutet.
6. **„Link zum Bestand wäre nett, auch bei allen anderen blauen
   Zahlen."** Dafür `baue_listen.py`.
7. **„Was fehlt ist der USP: die Zusammenführung und Sichtbarkeit der
   deutschen Forschungslandschaft."** Der erste Abschnitt der
   Startseite sagt das jetzt, mit der Zahl der gerechneten
   Verbindungen.
8. **„Die deutsche Forschung zu gesundheitlichen Themen, unter ihnen
   die Versorgungsforschung."** Der Bestand umfasst die
   Gesundheitsforschung insgesamt. Versorgungsforschung ist ein Teil
   davon und steht nur dort, wo genau das gemeint ist.
9. **„Themenfelder und Hubs auch verlinken, immer so, dass ein neues
   Fenster aufgeht."** Der Name eines Feldes führt auf das Portal des
   Hubs, die Studienzahl in die gefilterte Liste. Jeder Verweis auf
   allen Seiten trägt `target="_blank"`, auch die zwischen den Seiten
   des Hubs.
10. **„Irgendwo Angebot zur Kontaktaufnahme an mvf."** Ein eigener
    Abschnitt auf der Startseite und eine Zeile im Fuß jeder Seite,
    beide an `stegmaier@m-vf.de`.
11. **„Vorhaben ist Teil des Reiters Innovationsfonds."** Alle 861
    Vorhaben stammen aus diesem einen Förderprogramm. Die Liste hat
    deshalb keinen eigenen Punkt in der Hauptleiste mehr, sondern
    hängt an der Kachel der Innovationsfonds-Seite.
12. **„Bei Arbeiten Link zum Innofonds-Radar möglich?"** Ja. Das Radar
    hat unter `/projekt/<slug>/` eine Seite je Vorhaben, 861 Stück.
    `radar_slug()` rechnet den Slug aus dem Akronym, 857 Treffer, mit
    `quelle_url` als Rückfall. 1.050 der 18.079 Arbeiten führen jetzt
    ins Radar.
13. **„Bei Arbeiten steht Jahr 2027, warum Zukunft?"** Das sind 14
    Arbeiten mit einem vorausdatierten Heftjahrgang. Verlage setzen
    das Jahr der Ausgabe, nicht den Tag der Veröffentlichung. Die
    Fußnote der Liste sagt das und rechnet die Zahl beim Bauen.
14. **„Da ist eine Studie zur Philosophie. Wie kommt die da rein?"**
    Dazu `pruefe_crossref.py`, siehe unten.
15. **„Man soll auf den ersten Blick erkennen können, was zur
    Versorgungsforschung und Public Health gehört", und: „auch Pflege
    kennzeichnen, eigentlich alle unsere Hubs."** Studien- und
    Arbeitenliste tragen eine Spalte Themenfeld mit farbigen Marken,
    darüber 21 Filterknöpfe, einer je Hub. Mehrere lassen sich
    zugleich einschalten.
17. **„Wie kommt Carol Davila auf Platz 1?"** Nach `o.name` zu
    sortieren setzt jeden Namen mit einem Satzzeichen nach vorn.
    `sortierschluessel()` in `gattung.py` räumt den Namen auf.
18. **„Filtern nach Gattung, Uni, Arztnetz, Klinik."** Die Landkarte
    nennt bei 2.563 von 20.611 Einrichtungen eine Art, bei 18.048
    steht nichts. `gattung.py` rechnet sie aus dem Namen, 14.251
    zusätzlich, 3.797 bleiben offen. Was die Landkarte sagt, wird nie
    überschrieben.
19. **„Themenfelder im Bestand auch zu den Hubs verlinken."** Die
    Zeile Themenfelder der Feldertabelle springt in die
    Themenfeldtabelle, von dort führt jeder Name auf sein Portal.
20. **„Wo kann MVF und all die in MVF veröffentlichten Artikel
    auftauchen?"** Dazu `spiele_mvf_ein.py`, siehe unten.
21. **„Wenn ich auf eine Arbeit klicke, sollte sie verlinkt sein."**
    Der Titel in der Arbeitenliste führt jetzt auf die DOI.
22. **„Mein Treffer zu Impfen?"** Im Feld Impfen standen 326 Studien,
    von denen nur 26 das Thema im Titel tragen. Dazu
    `pruefe_hubzuordnung.py`, siehe unten.
23. **„Bitte alle Ergebnisse wie in den Hubs downloadbar machen."**
    Jede Liste und jede Tabelle hat zwei Knöpfe, Excel und Word.
    Geladen wird immer die Auswahl, nie der Bestand, und die Zahl
    steht daneben.
24. **„Es sollte alles anklickbar sein."** Ein Klick in eine Zelle
    ohne eigenen Verweis sucht nach ihrem Inhalt, ein Klick auf eine
    Themenfeld-Marke schaltet den Filter. Auf der Startseite führt
    ein Klick in eine Tabellenzelle in die passende Liste.

16. **„Einrichtungen muss man sortieren und filtern können, sortiert
    sind sie nach Innofonds, dann gehört das auch zu Innofonds."**
    Die Einrichtungsliste steht jetzt alphabetisch und hat die 16
    Bundesländer als Filter. Die Spalte Vorhaben bleibt, sie ist eine
    Zusatzangabe und nicht mehr die Ordnung der Liste. Verlage setzen
    das Jahr der Ausgabe, nicht den Tag der Veröffentlichung. Die
    Fußnote der Liste sagt das und rechnet die Zahl beim Bauen.

Vor jeder Abgabe läuft die Prüfung auf KI-Spuren:

```
py -I ..\mvf-werkzeuge\ki_spuren.py messungen\WAS-NUR-HIER-SICHTBAR-IST.md
```

## ⚠ Was noch nicht steht

- **Die GEPRIS-Anfrage.** Peter am 20.12.2026: „Wenn alles steht fragen
  wir zusaetzlich per Mail bei gepris an." Die DFG-Projektdatenbank
  verbietet den Abruf (`robots.txt`: `Disallow: /`), eine Anfrage per
  Mail ist der vorgesehene Weg. **Noch nicht geschrieben.** Mails an
  Dritte gehen immer erst als Entwurf.
- **Die Nachschau der 88 erschlossenen Titelverbindungen.** Keine davon
  gehört ohne Durchsicht in einen Text.
- **Die 638 Leitungsinstitutionen**, die nicht in der
  Organisationslandkarte stehen.
- **Weitere Förderlinien.** Heute steckt nur der Innovationsfonds als
  Vorhabensquelle darin. BMG und Deutsche Rentenversicherung liegen als
  Publikationsbestand in `..\dienstleister-gesundheit\messungen\förder\`
  vor, ihre Vorhaben nicht.
- **Die Unterrichtung von G-BA und DNVF.** Peter am 20.12.2026: erst
  bauen, dann informieren.

## Quellen und Stand

| Bestand | Quelle | Stand |
|---|---|---|
| Studien | BfArM, DRKS-Gesamtexport `DRKS_all_20261219.json` | 19.12.2026 |
| Vorhaben | G-BA, Innovationsausschuss, Projektdatenbank | 19.12.2026 |
| Förderpublikationen | OpenAlex, Felder `funders` und `awards` | 20.12.2026 |
| Publikationsspuren | DRKS, PubMed, Europe PMC, Crossref | 19. bis 21.12.2026 |
| Einrichtungen | Organisationslandkarte `..\dienstleister-gesundheit` | 19.12.2026 |

Jede Kante in der Datenbank trägt ihre Herkunft und ihr Abrufdatum in
den Spalten `herkunft` und `stand`. Die Tabelle `lauf` hält fest, wann
welches Skript gelaufen ist.

## Maschinenlesbare Beschlüsse des G-BA, Stand 22.12.2026

Der G-BA stellt die Beschlüsse zur frühen Nutzenbewertung zusätzlich
maschinenlesbar bereit, als XML-Datei `G-BA_Beschluss_Info` mit XSD und
technischer Anlage. Gemessen am 22.12.2026 auf `ais.g-ba.de`: Stand der
Datei 15.12.2026, 26,20 MB, entgeltfrei, Aktualisierung am 1. und 15.
jedes Monats. Sie ist eine Komplettlieferung aller zu implementierenden
Beschlüsse, aufgehobene Beschlüsse fehlen. Die erste Datei erschien am
15.06.2020, die bis 2011 zurückreichenden Beschlüsse werden nach und nach
ergänzt.

Zwei Bezugswege. Der direkte Download über ein Formular verlangt nur die
Zustimmung zu den Nutzungsbestimmungen. Für den automatisierten Bezug gibt
es einen dauerhaft gültigen Link, zu beantragen mit Name, Organisation,
Organisations-Kategorie und E-Mail.

**Die Kategorie ist das Hindernis.** Zur Wahl stehen nur pharmazeutische
Industrie, Softwareanbieter, Behörde oder Körperschaft, wissenschaftliches
Institut oder Academia und Privatperson, ein Freitextfeld gibt es nicht.
Peter Stegmaier am 22.12.2026: „Fachmedium". Deshalb geht die Bitte als
Antwortmail an Christian Igel hinaus, nicht über das Formular, siehe
`ENTWURF-MAIL-GBA-AIS.md` und `mail_gepris.py --brief gba`.

Die Nutzungsbestimmungen (PDF vom 30.03.2020) erheben kein Entgelt und
verlangen eine nicht missbräuchliche, nicht wettbewerbsverzerrende und
manipulationsfreie Weiterverwendung. Eine Namensnennung ist dort nicht
gefordert, wir weisen den G-BA trotzdem als Quelle aus.

## Warum die DFG-Zeile „nicht abholbar" trägt

Die DFG hat am 22.12.2026 geantwortet: GEPRIS bietet keine technische
Schnittstelle zum Bezug strukturierter Daten, ein Auslesen ist unerwünscht
und wird nicht unterstützt, und jede Nutzung der Projektabstract-Texte
bedarf der Zustimmung der jeweiligen Autor:innen. Die Spalte in
`baue_ansicht.py` trägt den Stand seitdem je Förderer: „nicht abholbar"
dort, wo die Quelle abweist, „nicht geholt" dort, wo es an uns liegt.
