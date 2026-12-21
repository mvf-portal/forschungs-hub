# Entwurf: Mail an Levan, zwei Dateien auf den MVF-Server

**Versendet am 21.12.2026** durch Peter Stegmaier. Was hier steht,
ist damit der versendete Stand. Ändert sich eine Gruppe in
Mailchimp, erreicht eine Änderung an diesem Text Levan nicht mehr,
dann braucht es eine neue Mail.

Anlass: Peter am 21.12.2026, „mach ein mail an levan fertig dazu, keine
prosa".

Empfänger: Levan. Die Adresse steht in `empfaenger-levan.txt` und ist
nicht versioniert. **Sie fehlt noch.** Ohne sie wird der Entwurf ohne
Empfänger abgelegt.

Der Block unten ist der Stand vom 21.12.2026, erzeugt mit
`knowledge-hubs\scripts\anmeldung_gruppen.py`. Ändert sich eine Gruppe
in Mailchimp, muss er neu erzeugt werden.

**Pflicht:** anmeldung.php, anmeldung-zugang.php, INTERESSEN, HERKUNFT_ERLAUBT, 403, unbekannter-hub

---

<!-- Briefanfang. Peter hat „keine prosa" verlangt: Schritte, Dateien,
Prüfbefehle, nichts sonst. Die KI-Spurenprüfung ist auf diesen Teil
nicht sinnvoll anzuwenden, er ist eine Arbeitsanweisung. -->

**Betreff:** MVF-Server, zwei Dateien unter /anmeldung/ austauschen

Hallo Levan,

zwei Änderungen unter /anmeldung/ im Web-Verzeichnis von
monitor-versorgungsforschung.de. Zehn Hubs sind seit dem 01.09.2026
dazugekommen und in beiden Dateien nicht eingetragen.

**1. anmeldung.php ersetzen.** Fertig im Repo, nichts darin anzupassen:

https://github.com/mvf-portal/knowledge-hubs/blob/main/mvf-server/anmeldung/anmeldung.php

Geändert ist nur HERKUNFT_ERLAUBT, 21 Einträge vorher, 23 jetzt. Neu
sind https://schlaf.m-vf.de und https://landmark.m-vf.de. Ohne sie
antwortet der Endpunkt auf jede Anmeldung von diesen beiden Seiten mit
403.

**2. anmeldung-zugang.php NICHT ersetzen.** Die Datei auf dem Server
trägt den API-Schlüssel und das Berichtskennwort, die Fassung im Repo
nicht. Wer sie überschreibt, schaltet die Anmeldung für alle Hubs ab.

Nur den Block const INTERESSEN in der laufenden Datei durch diesen
ersetzen, 13 Einträge vorher, 25 jetzt:

```php
const INTERESSEN = [
    'wissen'           => '8cb31ce0ef',   // Studien Newsletter VF
    'klima'            => '401f8a686e',   // Studien Newsletter Klima
    'ki'               => 'b1f1b80f23',   // Studien Newsletter KI
    'pflege'           => 'e5860dc351',   // Studien Newsletter Pflege
    'longevity'        => 'b68ccf358b',   // Studien Newsletter Longevity
    'healthliteracy'   => '44eda2dbac',   // Studien Newsletter HealthLiteracy
    'impfen'           => '771a8ede2a',   // Studien Newsletter Impfen
    'ncd'              => '7465643def',   // Studien Newsletter NCD
    'gender'           => '4c2d1464e8',   // Studien Newsletter Gender
    'adipositas'       => '469cb7b600',   // Studien Newsletter Adipositas
    'safety'           => '5d3b807f19',   // Studien Newsletter Safety
    'mental'           => '7791f837a9',   // Studien Newsletter MentalHealth
    'kardio'           => '5cee7f5ca0',   // Studien Newsletter Kardiologie
    'diabetes'         => '7fccb13bd3',   // Studien Newsletter Diabetes
    'onkologie'        => '4679a168c6',   // Studien Newsletter Onkologie
    'auge'             => '8a75d9b260',   // Studien Newsletter Augenheilkunde
    'muskel'           => '86073cea97',   // Studien Newsletter Muskuloskelettal
    'kinder'           => 'a7c4a60720',   // Studien Newsletter Kinder- und Jugendmedizin
    'neuro'            => '3dacf8db4b',   // Studien Newsletter Neurologie
    'genom'            => 'f8e498a00e',   // Studien Newsletter Genommedizin
    'landmark'         => 'd16b7eadfd',   // Studien Newsletter Landmark
    'schlaf'           => 'cf12349540',   // Studien Newsletter Schlafmedizin
    'mvf'              => 'e77b605c5e',   // Monitor Versorgungsforschung Newsletter
    'sonderaussendungen' => '7327dd903d',   // Sonderaussendungen unserer Verlagspartner
    'datenschutz'      => 'c19f3e28e4',   // Ich habe die Datenschutzerklärung und Widerrufhinweise gelesen und akzeptiere diese
];
```

**3. Prüfen.** Erst den Bericht:

https://www.monitor-versorgungsforschung.de/anmeldung/anmeldung.php?bericht=1&schluessel=KENNWORT

Erwartet: die Kennung der Zielgruppe und darunter alle Gruppen. Kommt
nicht-eingerichtet, ist die Zugangsdatei nicht lesbar.

Dann eine Anmeldung auf https://schlaf.m-vf.de/newsletter.html.
Erwartet: ok true, Zustand bestaetigung-noetig. Kommt ok false mit
Grund unbekannter-hub, fehlt der Schlüssel aus Schritt 2.

Danke und Gruß
Peter Stegmaier

---

## Vor dem Versand zu klären

- Levans Adresse fehlt. Sie gehört in `empfaenger-levan.txt`, eine
  Zeile, nicht versioniert
- Das Kennwort für den Bericht steht in der laufenden Zugangsdatei und
  gehört nicht in die Mail. Im Text steht deshalb KENNWORT
- Betroffen sind nicht nur Schlaf und Landmark, sondern alle zehn Hubs
  nach dem 01.09.2026
