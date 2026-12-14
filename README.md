# GradeView – Persönliche Notenübersicht für Studierende

GradeView ist eine Flask-Webapplikation, mit der Studierende ihre Module und Leistungsnachweise erfassen. Die App berechnet automatisch Modulnoten, Semester- und Gesamtschnitte, zeigt die gesammelten ECTS und rechnet aus, welche Note in den offenen Prüfungen noch nötig ist.

Semesterprojekt im Modul Programmieren 2 (FHGR, Herbstsemester 2026).

---

## Inhalt
1. [Ausgangslage](#ausgangslage)
2. [Projektidee](#projektidee)
3. [Entstehung und Überlegungen](#entstehung-und-überlegungen)
4. [Funktionen](#funktionen)
5. [Ansichten](#ansichten)
6. [Daten und Datenmodell](#daten-und-datenmodell)
7. [Aufbau der App](#aufbau-der-app)
8. [Installation](#installation)
9. [Walkthrough](#walkthrough)
10. [Berechnungen](#berechnungen)
11. [Bekannte Einschränkungen](#bekannte-einschränkungen)
12. [Technologien und Quellen](#technologien-und-quellen)

---

## Ausgangslage
Als Student belege ich pro Semester mehrere Module an der FHGR, die jeweils aus verschiedenen Leistungsnachweisen mit unterschiedlicher Gewichtung bestehen (Prüfungen, Projekte, Präsentationen). Manchmal sind es 4 Leistungsnachweise und teilweise nur 1. Die Noten sind auf verschiedene Plattformen verteilt, und ich habe keine Übersicht darüber, wie mein aktueller Notenschnitt ist, wie viele ECTS ich bereits gesammelt habe oder welche Note ich in der nächsten Prüfung noch brauche, um ein Modul zu bestehen oder eine bestimmte Wunschnote zu erreichen.

## Projektidee
Die Webapp heisst GradeView. Studierende erfassen darin pro Modul ihre Leistungsnachweise mit Gewichtung und Note. Die App berechnet daraus automatisch die gewichteten Modulnoten, den ECTS-gewichteten Schnitt pro Semester und über das ganze Studium und zeigt die Entwicklung in Diagrammen. Ein Zielnoten-Rechner zeigt, welche Note in den noch offenen Leistungsnachweisen nötig ist, um eine gewünschte Modulnote zu erreichen.

## Entstehung und Überlegungen
**Von StudiSurface zu GradeView:** Meine erste Idee war «StudiSurface», eine allgemeine Studierendenverwaltung. Ich habe mich dann für GradeView entschieden, weil die App ein Problem löst, das ich selbst habe: Mir fehlt die Übersicht über meinen Notenschnitt und darüber, was ich in den nächsten Prüfungen noch erreichen muss.

**Schrittweises Vorgehen:** Die App ist parallel zum Unterricht entstanden:
1. Flask-Grundgerüst mit Basis-Template (Folien 03 und 04)
2. Testdaten zuerst als Listen von Dicts direkt im Code, damit die Ansichten schon vor dem Thema Datenbanken funktionieren
3. Umstellung auf SQLAlchemy mit SQLite, sobald das Thema behandelt war (Folie 05)
4. Berechnungen in ein eigenes Modul `berechnung.py` ausgelagert, damit Logik und Darstellung getrennt sind (Folie 02)
5. Formulare zum Erfassen, Bearbeiten und Löschen mit Prüfung der Eingaben (Folie 03, Sanitizing)
6. Zielnoten-Rechner, Diagramme mit Plotly (Folie 06) und zum Schluss das Design mit eigenem CSS

**Entscheidungen und Abweichungen vom Projektvorschlag:**
- **Eigenes CSS statt Bootstrap:** Das Design ist ein eigenes Stylesheet im Ordner `static`, so wie in Folie 03 gezeigt. Dadurch bleibt das HTML schlicht, und jede Regel ist nachvollziehbar.
- **Plotly statt Matplotlib:** Plotly erzeugt HTML-Snippets mit interaktiven Diagrammen (Werte beim Darüberfahren), die sich direkt ins Template einfügen lassen.
- **Kein Datum bei Semestern und Leistungsnachweisen:** Für keine Berechnung nötig, darum weggelassen.
- **Semester fest vorgegeben:** Die acht Semester und Pflichtmodule entsprechen dem Studienplan und werden beim ersten Start als Beispieldaten angelegt. Module und Leistungsnachweise lassen sich in der App frei erfassen, bearbeiten und löschen.
- **Gewichtung höchstens 100 %:** Leistungsnachweise werden einzeln nacheinander erfasst. Darum prüft die App beim Speichern, dass die Gewichtungen zusammen nicht über 100 % kommen. Eine Modulnote wird erst angezeigt, wenn genau 100 % erreicht und alle Noten eingetragen sind.
- **Login ohne Zusatzbibliothek:** Die Anmeldung nutzt die `session` von Flask (Session-Cookie) und `werkzeug.security` zum Hashen der Passwörter. Beides gehört bereits zu Flask, darum braucht es keine zusätzliche Bibliothek wie Flask-Login. Passwörter werden mit PBKDF2 gehasht, wie in Folie 06 empfohlen.
- **CSV-Export:** war als optional geplant und wurde nicht umgesetzt.

## Funktionen
- Konto erstellen, anmelden und abmelden; ohne Anmeldung ist nur die Login-Seite erreichbar
- Passwörter werden nur als Hash gespeichert, nie im Klartext
- Rückmeldungen nach dem Anmelden, Speichern und Löschen (Flash-Messages)
- Module erfassen, bearbeiten und löschen (beim Löschen werden die zugehörigen Leistungsnachweise mitgelöscht)
- Leistungsnachweise mit Gewichtung und Note erfassen, bearbeiten und löschen; die Note kann leer bleiben, solange sie noch offen ist
- Automatische Berechnung der gewichteten Modulnote
- ECTS-gewichteter Schnitt pro Semester und über das ganze Studium
- Status pro Modul: bestanden (ab 4.0), nicht bestanden oder offen, farbig markiert
- Gesammelte ECTS (nur bestandene Module)
- Zielnoten-Rechner: benötigter Schnitt in den offenen Leistungsnachweisen, bei unerreichbarer Wunschnote die maximal mögliche Modulnote
- Diagramme zur Notenentwicklung, zum Modulvergleich und zur Anzahl Module pro Status
- Prüfung aller Eingaben mit verständlichen Fehlermeldungen
- Eigene Fehlerseite für nicht vorhandene Adressen, Semester, Module und Leistungsnachweise

## Ansichten
Die App hat sieben dynamische Ansichten:

| Ansicht | Adresse | Inhalt |
|---|---|---|
| Dashboard | `/` | Semester als Kacheln mit Schnitt, Kennzahlen (Gesamtschnitt, ECTS, Anzahl bestanden/nicht bestanden/offen), Diagramm der Notenentwicklung |
| Semesterübersicht | `/semester/<id>` | Alle Module eines Semesters mit ECTS, Note, Status und Semesterschnitt |
| Moduldetail | `/modul/<id>` | Leistungsnachweise mit Gewichtung und Note, Modulnote und Status, Aktionen |
| Formular Modul | `/semester/<id>/modul/neu`, `/modul/<id>/bearbeiten` | Name und ECTS erfassen oder ändern |
| Formular Leistungsnachweis | `/modul/<id>/nachweis/neu`, `/nachweis/<id>/bearbeiten` | Bezeichnung, Gewichtung und Note erfassen oder ändern |
| Zielnoten-Rechner | `/modul/<id>/zielnote` | Wunschnote eingeben, benötigte Note wird berechnet |
| Auswertungen | `/auswertung` | Diagramme «Modulnoten im Vergleich» und «Module nach Status» |

Dazu kommen die Seiten **Login** (`/login`) und **Registrieren** (`/registrieren`) sowie `/logout` zum Abmelden.

Gelöscht wird über `/modul/<id>/loeschen` und `/nachweis/<id>/loeschen` (nur per POST-Formular).

## Daten und Datenmodell
Die Daten werden mit SQLAlchemy in der SQLite-Datenbank `gradeview.db` gespeichert. Die Datei wird beim ersten Start automatisch erstellt und mit Beispieldaten gefüllt (Studienplan Digital Business Management, Semester 1–8, einige Beispielnoten).

```mermaid
erDiagram
    SEMESTER ||--o{ MODUL : "enthält"
    MODUL ||--o{ LEISTUNGSNACHWEIS : "besteht aus"
    SEMESTER {
        int id PK
        string name
    }
    MODUL {
        int id PK
        string name
        int ects
        int semester_id
    }
    LEISTUNGSNACHWEIS {
        int id PK
        string name
        int gewicht "in Prozent"
        float note "leer = offen"
        int modul_id
    }
    BENUTZER {
        int id PK
        string name
        string passwort_hash
    }
```

Die Verknüpfung läuft über die Spalten `semester_id` und `modul_id`, die die `id` des Semesters bzw. Moduls enthalten. Die Tabelle `BENUTZER` speichert die Konten für das Login, vom Passwort nur den Hash.

Eingelesen werden die Daten über Formulare, ausgegeben als HTML-Tabellen, Kacheln mit Kennzahlen und Diagramme.

## Aufbau der App

### Projektstruktur
```
SemesterprojektJoshua/
├── main.py             # Flask-App mit allen Routen
├── berechnung.py       # Berechnungen: Modulnote, Status, Schnitte, Kennzahlen, Zielnote
├── diagramme.py        # Erstellt Plotly-Diagramme als HTML-Snippets
├── models.py           # Datenbankverbindung und SQLAlchemy-Datenklassen
├── config.py           # Konfiguration: Datenbankpfad und geheimer Schlüssel für die Session
├── daten.py            # Beispieldaten und Testkonto für die leere Datenbank
├── pyproject.toml      # Abhängigkeiten für uv
├── uv.lock
├── static/
│   └── style.css       # Eigenes Stylesheet
└── templates/
    ├── base.html               # Basis-Template mit Navigation, Flash-Messages und Fusszeile
    ├── login.html              # Login
    ├── registrieren.html       # Konto erstellen
    ├── index.html              # Dashboard
    ├── semester.html           # Semesterübersicht
    ├── modul.html              # Moduldetail
    ├── modul_formular.html     # Formular Modul (neu und bearbeiten)
    ├── nachweis_formular.html  # Formular Leistungsnachweis (neu und bearbeiten)
    ├── zielnote.html           # Zielnoten-Rechner
    ├── auswertung.html         # Auswertungen mit Diagrammen
    └── fehler.html             # Fehlerseite
```

### Navigation zwischen den Ansichten
```mermaid
flowchart LR
    L[Login] -- Anmelden --> D[Dashboard]
    R[Registrieren] --> L
    D --> S[Semesterübersicht]
    D --> A[Auswertungen]
    S --> M[Moduldetail]
    S --> FM1[Formular: neues Modul]
    M --> FM2[Formular: Modul bearbeiten]
    M --> FL[Formular: Leistungsnachweis]
    M --> Z[Zielnoten-Rechner]
    FM1 -- Speichern --> S
    FM2 -- Speichern --> M
    FL -- Speichern --> M
```

### Ablauf einer Anfrage
```mermaid
sequenceDiagram
    participant B as Browser
    participant F as Flask (main.py)
    participant DB as SQLite (models.py)
    participant R as berechnung.py
    participant T as Template
    B->>F: GET /semester/4
    F->>DB: Semester und Module abfragen
    DB-->>F: Daten
    F->>R: Modulnoten und Semesterschnitt berechnen
    R-->>F: Ergebnisse
    F->>T: render_template("semester.html", ...)
    T-->>B: fertige HTML-Seite
```

Vor jeder Anfrage prüft `anmeldung_pruefen()` (mit `@app.before_request`), ob in der Session ein angemeldeter Benutzer steht. Wenn nicht, leitet die App zur Login-Seite um.

Formulare werden per POST abgeschickt. Nach dem Speichern zeigt die App eine Rückmeldung (Flash-Message) und leitet mit `redirect` auf eine Ansicht um, damit das Formular beim Neuladen der Seite nicht nochmals abgeschickt wird.

## Installation

**Voraussetzungen:** [uv](https://docs.astral.sh/uv/) und Git. Python muss nicht separat installiert werden, uv lädt bei Bedarf die passende Version (Python 3.14).

1. Repository klonen und in den Ordner wechseln:
   ```bash
   git clone https://github.com/JoshuaTheBaum/SemesterprojektJoshua.git
   cd SemesterprojektJoshua
   ```
2. Abhängigkeiten installieren (Flask, SQLAlchemy, Plotly, pandas):
   ```bash
   uv sync
   ```
3. App starten:
   ```bash
   uv run main.py
   ```
4. Im Browser öffnen: <http://127.0.0.1:5000>
5. Mit dem **Testkonto** anmelden (Benutzername `demo`, Passwort `demo1234`) oder über «Jetzt registrieren» ein eigenes Konto erstellen.

Beim ersten Start wird die Datenbank `gradeview.db` mit den Beispieldaten und dem Testkonto erstellt. Um wieder mit den ursprünglichen Beispieldaten zu starten, den Server mit `Ctrl + C` stoppen, `gradeview.db` löschen und die App neu starten.

Für die Diagramme braucht der Browser eine Internetverbindung, weil Plotly sein JavaScript aus dem Internet lädt.

## Walkthrough

### Anmelden
Beim Öffnen der App erscheint die Login-Seite. Mit `demo` / `demo1234` anmelden oder über «Jetzt registrieren» ein Konto erstellen (Passwort mindestens 8 Zeichen, zweimal eingeben). Oben rechts steht danach, wer angemeldet ist, daneben der Link «Logout».

### 1. Dashboard
Nach dem Anmelden erscheint das Dashboard mit einer Begrüssung. Oben stehen die acht Semester als Kacheln, jeweils mit dem Semesterschnitt (oder «–», wenn es noch keine Noten gibt). Darunter folgen die Kennzahlen: Gesamtschnitt, gesammelte ECTS und die Anzahl bestandener, nicht bestandener und offener Module. Das Diagramm «Notenentwicklung» zeigt den Schnitt jedes Semesters mit Noten.

### 2. Semester öffnen
Ein Klick auf eine Semester-Kachel öffnet die Semesterübersicht. Die Tabelle zeigt alle Module mit ECTS, Note und Status. Ungenügende Noten sind rot markiert, der Status ist farbig: grün «bestanden», rot «nicht bestanden», grau «offen». Unter der Tabelle steht der Semesterschnitt.

*Beispiel:* Im 2. Semester ist Statistik mit 3.5 rot markiert und «nicht bestanden».

### 3. Modul hinzufügen
In der Semesterübersicht auf «Modul hinzufügen» klicken, Name und ECTS eingeben und speichern. Das Modul erscheint danach in der Tabelle, und oben bestätigt eine grüne Meldung das Speichern. «Abbrechen» führt ohne Speichern zurück.

### 4. Leistungsnachweise erfassen
Ein Klick auf einen Modulnamen öffnet die Moduldetailseite. Über «Leistungsnachweis hinzufügen» werden Bezeichnung, Gewichtung in Prozent und optional die Note erfasst. Bleibt die Note leer, gilt der Nachweis als offen.

Sobald alle Leistungsnachweise eines Moduls zusammen 100 % ergeben und alle eine Note haben, berechnet die App die Modulnote und den Status.

*Beispiel:* Im 3. Semester bei «Recht» eine Prüfung mit 100 % und Note 5 erfassen. Die Modulnote ist danach 5.0 (bestanden), und auf dem Dashboard steigen die gesammelten ECTS.

### 5. Bearbeiten und löschen
In der Tabelle der Moduldetailseite lässt sich jeder Leistungsnachweis über «Bearbeiten» ändern oder über «Löschen» entfernen. Unter der Tabelle gibt es «Modul bearbeiten» und «Modul löschen». Beim Löschen eines Moduls werden auch seine Leistungsnachweise gelöscht.

### 6. Zielnoten-Rechner
Auf der Moduldetailseite «Zielnoten-Rechner» öffnen und eine Wunschnote eingeben. Die App zeigt, welchen Schnitt es in den offenen Leistungsnachweisen noch braucht. Ist die Wunschnote nicht mehr erreichbar, zeigt sie die maximal mögliche Modulnote.

*Beispiel:* Bei «Programmierung 2» (Prüfung 1 mit 10 % und Note 2.0, Rest offen) braucht es für eine 4 im Schnitt eine 4.22. Eine 6 ist nicht mehr erreichbar, maximal möglich ist eine 5.6.

### 7. Auswertungen
Über «Auswertungen» in der Navigation erscheinen zwei Diagramme: alle benoteten Module im Vergleich und die Anzahl Module pro Status. Fährt man mit der Maus über einen Balken, zeigt Plotly den genauen Wert.

### Eingabeprüfung
Falsche Eingaben werden nicht gespeichert, sondern das Formular erscheint mit einer roten Fehlermeldung erneut, zum Beispiel bei:
- leerem Namen oder leerer Bezeichnung
- ECTS von 0 oder weniger
- einer Note ausserhalb von 1 bis 6
- Gewichtungen, die zusammen mehr als 100 % ergeben würden

## Berechnungen
Alle Berechnungen stehen in `berechnung.py`.

| Berechnung | Formel |
|---|---|
| Modulnote | Σ (Note × Gewicht) / 100, nur wenn alle Noten eingetragen sind und die Gewichte zusammen 100 % ergeben |
| Status | bestanden ab 4.0, sonst nicht bestanden; ohne Modulnote offen |
| Semester- und Gesamtschnitt | Σ (Modulnote × ECTS) / Σ ECTS, nur Module mit Note |
| Gesammelte ECTS | Summe der ECTS aller bestandenen Module |
| Zielnote | (Wunschnote × 100 − Σ erreichte Note × Gewicht) / offenes Gewicht |
| Maximal erreichbar | (Σ erreichte Note × Gewicht + 6 × offenes Gewicht) / 100 |

## Bekannte Einschränkungen
- Alle angemeldeten Benutzer sehen und bearbeiten dieselben Daten. Eine Trennung der Noten pro Benutzer gibt es nicht.
- Der geheime Schlüssel für die Session steht in `config.py`. In einer echten Anwendung gehört er in eine Umgebungsvariable, und die App müsste über HTTPS laufen (Folie 06).
- Semester lassen sich nicht in der App anlegen, sie kommen aus den Beispieldaten.
- Gelöscht wird ohne Rückfrage. Eine Bestätigung bräuchte JavaScript, das nicht Teil des Moduls war.
- Die Zahlenfelder lassen im Browser nur Zahlen zu. Wird diese Prüfung umgangen und Text geschickt, bricht die App mit einem Fehler ab.
- Die Diagramme brauchen eine Internetverbindung (Plotly wird von einem CDN geladen).

## Technologien und Quellen
**Technologien:** Python 3.14, Flask, Jinja2, SQLAlchemy mit SQLite, Plotly Express (mit pandas), Werkzeug (Passwort-Hashing, Teil von Flask), HTML und eigenes CSS, uv

**Quellen:**
- Unterrichtsunterlagen Programmieren 2, FHGR (Folien 01–06)
- Beispiel für Diagramme mit Plotly: <https://github.com/fhgr-stud/pro2-flask-plots>
- Dokumentationen: [Flask](https://flask.palletsprojects.com/), [Jinja](https://jinja.palletsprojects.com/), [SQLAlchemy](https://docs.sqlalchemy.org/), [Plotly](https://plotly.com/python/)

Es werden keine externen Datenquellen genutzt. Die Daten gibt der Nutzer selbst ein, zum Testen gibt es eigene Beispieldaten.

**Hilfsmittel:** Bei der Umsetzung habe ich Claude (KI-Assistent von Anthropic) zur Unterstützung beim Programmieren und Erklären genutzt.
