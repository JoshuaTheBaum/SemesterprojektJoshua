"""GradeView – Flask-Webapplikation zur persönlichen Notenübersicht.

Enthält alle Routen der App: Dashboard, Semester- und Modulansicht,
Formulare zum Erfassen/Bearbeiten/Löschen, Zielnoten-Rechner und Auswertungen.
"""

# Funktionen aus Flask und die eigenen Module der App importieren
from flask import Flask, render_template, request, redirect, url_for, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
from models import Session, Semester, Modul, Leistungsnachweis, Benutzer
import config
import daten
import berechnung
import diagramme

# Flask-App erstellen; der geheime Schlüssel wird für Session und Flash-Messages gebraucht
app = Flask(__name__)
app.secret_key = config.SECRET_KEY

# Beim Start Beispieldaten und Testkonto einfügen (nur wenn noch keine vorhanden sind)
daten.beispieldaten_einfuegen()
daten.testbenutzer_einfuegen()


# ----------------------------------------------------------------------
# Hilfsfunktionen
# ----------------------------------------------------------------------
def zeilen_erstellen(session, module_liste):
    """Berechnet für jedes Modul die Note und den Status.

    Gibt eine Liste von Dicts mit den Schlüsseln 'modul', 'note' und 'status' zurück.
    """
    zeilen = []

    # Pro Modul die Leistungsnachweise laden und daraus Note und Status berechnen
    for m in module_liste:
        nachweise = session.query(Leistungsnachweis).filter(
            Leistungsnachweis.modul_id == m.id).all()
        note = berechnung.modulnote(nachweise)
        zeilen.append({"modul": m, "note": note, "status": berechnung.status(note)})
    return zeilen


def modul_pruefen(name, ects_text):
    """Prüft die Eingaben des Modul-Formulars (Sanitizing).

    Gibt eine Fehlermeldung zurück oder None, wenn alles in Ordnung ist.
    """
    # Leere Felder abfangen (strip() hat Leerzeichen bereits entfernt)
    if name == "":
        return "Bitte einen Namen eingeben."
    if ects_text == "":
        return "Bitte die ECTS eingeben."

    # ECTS müssen eine positive Zahl sein
    if int(ects_text) <= 0:
        return "Die ECTS müssen grösser als 0 sein."
    return None


def semester_existiert(id):
    """Prüft, ob es ein Semester mit dieser id gibt."""
    with Session() as session:
        return session.query(Semester).filter(Semester.id == id).first() is not None


def modul_existiert(id):
    """Prüft, ob es ein Modul mit dieser id gibt."""
    with Session() as session:
        return session.query(Modul).filter(Modul.id == id).first() is not None


# ----------------------------------------------------------------------
# Anmeldung: Login, Registrieren und Logout
# ----------------------------------------------------------------------
# In diesem Abschnitt heisst die Datenbank-Session "db", damit sie nicht mit
# "session" von Flask verwechselt wird (Login-Daten im Session-Cookie).

# Seiten, die ohne Anmeldung erreichbar sind ("static" für das Stylesheet)
OFFENE_SEITEN = ["login", "login_senden", "registrieren", "registrieren_senden", "static"]


@app.before_request
def anmeldung_pruefen():
    """Leitet zur Login-Seite um, solange niemand angemeldet ist.

    Flask ruft diese Funktion vor jeder Anfrage auf. Nur die Seiten in
    OFFENE_SEITEN sind ohne Anmeldung erreichbar.
    """
    if "benutzer_id" not in session and request.endpoint not in OFFENE_SEITEN:
        return redirect(url_for("login"))


def registrierung_pruefen(db, name, passwort, passwort2):
    """Prüft die Eingaben der Registrierung (Sanitizing).

    Gibt eine Fehlermeldung zurück oder None, wenn alles in Ordnung ist.
    """
    # Pflichtfelder und Länge des Passworts prüfen
    if name == "" or passwort == "":
        return "Bitte Benutzername und Passwort eingeben."
    if len(passwort) < 8:
        return "Das Passwort muss mindestens 8 Zeichen lang sein."
    if passwort != passwort2:
        return "Die beiden Passwörter stimmen nicht überein."

    # Jeder Benutzername darf nur einmal vorkommen
    if db.query(Benutzer).filter(Benutzer.name == name).first() is not None:
        return "Dieser Benutzername ist bereits vergeben."
    return None


@app.route("/login")
def login():
    """Zeigt das Login-Formular."""
    return render_template("login.html", name="", fehler=None)


@app.route("/login", methods=["POST"])
def login_senden():
    """Prüft Benutzername und Passwort und meldet den Benutzer an."""
    # Formulardaten lesen (beim Passwort zählen auch Leerzeichen, darum kein strip())
    name = request.form["name"].strip()
    passwort = request.form["passwort"]

    with Session() as db:
        # Benutzer suchen und das Passwort mit dem gespeicherten Hash vergleichen
        benutzer = db.query(Benutzer).filter(Benutzer.name == name).first()
        if benutzer is None or not check_password_hash(benutzer.passwort_hash, passwort):
            # Bewusst dieselbe Meldung, damit man nicht erfährt, ob es den Namen gibt
            return render_template("login.html", name=name,
                                   fehler="Benutzername oder Passwort ist falsch.")

        # Anmeldung im Session-Cookie merken (Folie 06: authenticated session)
        session["benutzer_id"] = benutzer.id
        session["benutzer_name"] = benutzer.name

    # Begrüssung anzeigen und weiter zum Dashboard
    flash(f"Willkommen, {name}!")
    return redirect(url_for("index"))


@app.route("/registrieren")
def registrieren():
    """Zeigt das Formular zum Erstellen eines Kontos."""
    return render_template("registrieren.html", name="", fehler=None)


@app.route("/registrieren", methods=["POST"])
def registrieren_senden():
    """Erstellt ein neues Benutzerkonto mit gehashtem Passwort."""
    # Formulardaten lesen
    name = request.form["name"].strip()
    passwort = request.form["passwort"]
    passwort2 = request.form["passwort2"]

    with Session() as db:
        # Eingaben prüfen; bei einem Fehler das Formular mit Meldung erneut zeigen
        fehler = registrierung_pruefen(db, name, passwort, passwort2)
        if fehler is not None:
            return render_template("registrieren.html", name=name, fehler=fehler)

        # Passwort nie im Klartext speichern, sondern nur den Hash (Folie 06)
        passwort_hash = generate_password_hash(passwort, method="pbkdf2:sha256")
        db.add_all([Benutzer(name=name, passwort_hash=passwort_hash)])
        db.commit()

    # Rückmeldung anzeigen und weiter zum Login
    flash("Konto erstellt. Du kannst dich jetzt anmelden.")
    return redirect(url_for("login"))


@app.route("/logout")
def logout():
    """Meldet den Benutzer ab, indem die Session gelöscht wird."""
    session.clear()
    flash("Du wurdest abgemeldet.")
    return redirect(url_for("login"))


# ----------------------------------------------------------------------
# Ansichten: Dashboard, Semester und Modul
# ----------------------------------------------------------------------
@app.route("/")
def index():
    """Dashboard mit Semester-Kacheln, Kennzahlen und Diagramm der Semesterschnitte."""
    with Session() as session:
        # Alle Semester und Module aus der Datenbank laden
        alle_semester = session.query(Semester).order_by(Semester.id).all()
        alle_module = session.query(Modul).all()

        # Note und Status aller Module berechnen und daraus die Kennzahlen bilden
        zeilen = zeilen_erstellen(session, alle_module)
        k = berechnung.kennzahlen(zeilen)

        # Pro Semester den Schnitt berechnen (für die Kacheln und das Diagramm)
        semester_liste = []
        namen = []
        schnitte = []
        for s in alle_semester:
            module_liste = session.query(Modul).filter(Modul.semester_id == s.id).all()
            schnitt = berechnung.semesterschnitt(zeilen_erstellen(session, module_liste))
            semester_liste.append({"semester": s, "schnitt": schnitt})
            if schnitt is not None:
                namen.append(s.name)
                schnitte.append(schnitt)

        # Diagramm nur erstellen, wenn mindestens ein Semester eine Note hat
        plot = None
        if len(namen) > 0:
            plot = diagramme.balkendiagramm(namen, schnitte, "Notenentwicklung",
                                            "Semester", "Semesterschnitt")

        return render_template("index.html", semester_liste=semester_liste, k=k, plot=plot)


@app.route("/semester/<int:id>")
def semester_ansicht(id):
    """Zeigt alle Module eines Semesters mit Note, Status und Semesterschnitt."""
    with Session() as session:
        # Semester suchen; gibt es die id nicht, Fehlerseite mit Statuscode 404
        gefunden = session.query(Semester).filter(Semester.id == id).first()
        if gefunden is None:
            return render_template("fehler.html", meldung="Semester nicht gefunden"), 404

        # Module laden, Note und Status pro Modul sowie den Semesterschnitt berechnen
        module_liste = session.query(Modul).filter(Modul.semester_id == id).all()
        zeilen = zeilen_erstellen(session, module_liste)
        schnitt = berechnung.semesterschnitt(zeilen)
        return render_template("semester.html", semester=gefunden,
                               zeilen=zeilen, schnitt=schnitt)


@app.route("/modul/<int:id>")
def modul_ansicht(id):
    """Zeigt ein Modul mit allen Leistungsnachweisen und der Modulnote."""
    with Session() as session:
        # Modul suchen; gibt es die id nicht, Fehlerseite mit Statuscode 404
        modul = session.query(Modul).filter(Modul.id == id).first()
        if modul is None:
            return render_template("fehler.html", meldung="Modul nicht gefunden"), 404

        # Leistungsnachweise des Moduls laden und daraus die Modulnote berechnen
        nachweise = session.query(Leistungsnachweis).filter(
            Leistungsnachweis.modul_id == id).all()
        note = berechnung.modulnote(nachweise)
        return render_template("modul.html", modul=modul, nachweise=nachweise,
                               note=note, status=berechnung.status(note))


# ----------------------------------------------------------------------
# Module erfassen, bearbeiten und löschen
# ----------------------------------------------------------------------
@app.route("/semester/<int:id>/modul/neu")
def modul_neu(id):
    """Zeigt das leere Formular für ein neues Modul."""
    # Nur für ein existierendes Semester ein Modul anlegen
    if not semester_existiert(id):
        return render_template("fehler.html", meldung="Semester nicht gefunden"), 404

    # Leeres Formular anzeigen: aktion = wohin gespeichert wird,
    # zurueck = Ziel des Links 'Abbrechen'
    return render_template("modul_formular.html", titel="Neues Modul",
                           aktion=url_for("modul_neu_speichern", id=id),
                           zurueck=url_for("semester_ansicht", id=id),
                           name="", ects=4, fehler=None)


@app.route("/semester/<int:id>/modul/neu", methods=["POST"])
def modul_neu_speichern(id):
    """Speichert ein neues Modul im Semester."""
    # Nur in ein existierendes Semester speichern
    if not semester_existiert(id):
        return render_template("fehler.html", meldung="Semester nicht gefunden"), 404

    # Formulardaten lesen; strip() entfernt Leerzeichen am Anfang und Ende
    name = request.form["name"].strip()
    ects_text = request.form["ects"].strip()

    # Eingaben prüfen (Sanitizing); bei einem Fehler das Formular mit Meldung erneut zeigen
    fehler = modul_pruefen(name, ects_text)
    if fehler is not None:
        return render_template("modul_formular.html", titel="Neues Modul",
                               aktion=url_for("modul_neu_speichern", id=id),
                               zurueck=url_for("semester_ansicht", id=id),
                               name=name, ects=ects_text, fehler=fehler)

    # Neues Modul in der Datenbank speichern
    with Session() as session:
        session.add_all([Modul(name=name, ects=int(ects_text), semester_id=id)])
        session.commit()

    # Rückmeldung anzeigen (Flash-Message) und umleiten, damit das Formular
    # beim Neuladen der Seite nicht nochmals abgeschickt wird
    flash(f"Modul «{name}» wurde gespeichert.")
    return redirect(url_for("semester_ansicht", id=id))


@app.route("/modul/<int:id>/bearbeiten")
def modul_bearbeiten(id):
    """Zeigt das Formular mit den Daten eines bestehenden Moduls."""
    with Session() as session:
        # Modul laden und das Formular mit den bisherigen Werten füllen
        modul = session.query(Modul).filter(Modul.id == id).first()
        if modul is None:
            return render_template("fehler.html", meldung="Modul nicht gefunden"), 404
        return render_template("modul_formular.html", titel="Modul bearbeiten",
                               aktion=url_for("modul_bearbeiten_speichern", id=id),
                               zurueck=url_for("modul_ansicht", id=id),
                               name=modul.name, ects=modul.ects, fehler=None)


@app.route("/modul/<int:id>/bearbeiten", methods=["POST"])
def modul_bearbeiten_speichern(id):
    """Speichert die Änderungen an einem Modul."""
    # Formulardaten lesen; strip() entfernt Leerzeichen am Anfang und Ende
    name = request.form["name"].strip()
    ects_text = request.form["ects"].strip()

    # Eingaben prüfen (Sanitizing); bei einem Fehler das Formular mit Meldung erneut zeigen
    fehler = modul_pruefen(name, ects_text)
    if fehler is not None:
        return render_template("modul_formular.html", titel="Modul bearbeiten",
                               aktion=url_for("modul_bearbeiten_speichern", id=id),
                               zurueck=url_for("modul_ansicht", id=id),
                               name=name, ects=ects_text, fehler=fehler)

    # Änderungen mit update() speichern (Folie 05)
    with Session() as session:
        session.query(Modul).filter(Modul.id == id).update(
            {"name": name, "ects": int(ects_text)})
        session.commit()

    # Rückmeldung anzeigen und zurück zur Moduldetailseite
    flash("Die Änderungen am Modul wurden gespeichert.")
    return redirect(url_for("modul_ansicht", id=id))


@app.route("/modul/<int:id>/loeschen", methods=["POST"])
def modul_loeschen(id):
    """Löscht ein Modul mitsamt seinen Leistungsnachweisen."""
    with Session() as session:
        # Modul suchen und das Semester merken, um danach dorthin zurückzukehren
        modul = session.query(Modul).filter(Modul.id == id).first()
        if modul is None:
            return render_template("fehler.html", meldung="Modul nicht gefunden"), 404
        semester_id = modul.semester_id

        # Zuerst die Leistungsnachweise löschen, sonst blieben sie
        # ohne Modul in der Datenbank zurück
        session.query(Leistungsnachweis).filter(
            Leistungsnachweis.modul_id == id).delete()
        session.query(Modul).filter(Modul.id == id).delete()
        session.commit()

    # Rückmeldung anzeigen und zurück zur Semesterübersicht
    flash("Das Modul wurde gelöscht.")
    return redirect(url_for("semester_ansicht", id=semester_id))


# ----------------------------------------------------------------------
# Leistungsnachweise erfassen, bearbeiten und löschen
# ----------------------------------------------------------------------
def summe_andere_gewichte(session, modul_id, ausser_id):
    """Summiert die Gewichtungen aller Leistungsnachweise eines Moduls.

    Der Leistungsnachweis mit der id ausser_id wird nicht mitgezählt
    (wichtig beim Bearbeiten). Beim Erfassen ist ausser_id None.
    """
    summe = 0
    nachweise = session.query(Leistungsnachweis).filter(
        Leistungsnachweis.modul_id == modul_id).all()

    # Gewichtungen zusammenzählen, den gerade bearbeiteten Nachweis aber auslassen
    for n in nachweise:
        if n.id != ausser_id:
            summe = summe + n.gewicht
    return summe


def nachweis_pruefen(name, gewicht_text, note_text, andere_gewichte):
    """Prüft die Eingaben des Leistungsnachweis-Formulars (Sanitizing).

    Gibt eine Fehlermeldung zurück oder None, wenn alles in Ordnung ist.
    """
    # Pflichtfelder prüfen
    if name == "":
        return "Bitte eine Bezeichnung eingeben."
    if gewicht_text == "":
        return "Bitte die Gewichtung eingeben."

    # Gewichtung: zwischen 1 und 100 und zusammen mit den anderen höchstens 100 %
    gewicht = int(gewicht_text)
    if gewicht <= 0 or gewicht > 100:
        return "Die Gewichtung muss zwischen 1 und 100 % liegen."
    if andere_gewichte + gewicht > 100:
        return f"Die Gewichtungen ergeben mehr als 100 % (bereits vergeben: {andere_gewichte} %)."

    # Die Note ist freiwillig (leer = offen); wenn ausgefüllt, zwischen 1 und 6
    if note_text != "":
        note = float(note_text)
        if note < 1 or note > 6:
            return "Die Note muss zwischen 1 und 6 liegen."
    return None


def note_umwandeln(note_text):
    """Wandelt die Eingabe in eine Note um. Leeres Feld bedeutet: Note noch offen."""
    if note_text == "":
        return None
    return float(note_text)


@app.route("/modul/<int:id>/nachweis/neu")
def nachweis_neu(id):
    """Zeigt das leere Formular für einen neuen Leistungsnachweis."""
    # Nur für ein existierendes Modul einen Leistungsnachweis anlegen
    if not modul_existiert(id):
        return render_template("fehler.html", meldung="Modul nicht gefunden"), 404

    return render_template("nachweis_formular.html", titel="Neuer Leistungsnachweis",
                           aktion=url_for("nachweis_neu_speichern", id=id),
                           zurueck=url_for("modul_ansicht", id=id),
                           name="", gewicht="", note="", fehler=None)


@app.route("/modul/<int:id>/nachweis/neu", methods=["POST"])
def nachweis_neu_speichern(id):
    """Speichert einen neuen Leistungsnachweis im Modul."""
    # Nur in ein existierendes Modul speichern
    if not modul_existiert(id):
        return render_template("fehler.html", meldung="Modul nicht gefunden"), 404

    # Formulardaten lesen; strip() entfernt Leerzeichen am Anfang und Ende
    name = request.form["name"].strip()
    gewicht_text = request.form["gewicht"].strip()
    note_text = request.form["note"].strip()

    with Session() as session:
        # Eingaben prüfen; dafür braucht es die Gewichtungen der bisherigen Nachweise
        andere = summe_andere_gewichte(session, id, None)
        fehler = nachweis_pruefen(name, gewicht_text, note_text, andere)
        if fehler is not None:
            return render_template("nachweis_formular.html", titel="Neuer Leistungsnachweis",
                                   aktion=url_for("nachweis_neu_speichern", id=id),
                                   zurueck=url_for("modul_ansicht", id=id),
                                   name=name, gewicht=gewicht_text, note=note_text,
                                   fehler=fehler)

        # Neuen Leistungsnachweis speichern (leeres Notenfeld wird zu None = offen)
        session.add_all([Leistungsnachweis(name=name, gewicht=int(gewicht_text),
                                           note=note_umwandeln(note_text), modul_id=id)])
        session.commit()

    # Rückmeldung anzeigen und zurück zur Moduldetailseite
    flash(f"Leistungsnachweis «{name}» wurde gespeichert.")
    return redirect(url_for("modul_ansicht", id=id))


@app.route("/nachweis/<int:id>/bearbeiten")
def nachweis_bearbeiten(id):
    """Zeigt das Formular mit den Daten eines bestehenden Leistungsnachweises."""
    with Session() as session:
        # Leistungsnachweis laden
        nachweis = session.query(Leistungsnachweis).filter(Leistungsnachweis.id == id).first()
        if nachweis is None:
            return render_template("fehler.html", meldung="Leistungsnachweis nicht gefunden"), 404

        # Offene Note als leeres Feld anzeigen statt "None"
        note = ""
        if nachweis.note is not None:
            note = nachweis.note

        return render_template("nachweis_formular.html", titel="Leistungsnachweis bearbeiten",
                               aktion=url_for("nachweis_bearbeiten_speichern", id=id),
                               zurueck=url_for("modul_ansicht", id=nachweis.modul_id),
                               name=nachweis.name, gewicht=nachweis.gewicht, note=note,
                               fehler=None)


@app.route("/nachweis/<int:id>/bearbeiten", methods=["POST"])
def nachweis_bearbeiten_speichern(id):
    """Speichert die Änderungen an einem Leistungsnachweis."""
    # Formulardaten lesen
    name = request.form["name"].strip()
    gewicht_text = request.form["gewicht"].strip()
    note_text = request.form["note"].strip()

    with Session() as session:
        # Leistungsnachweis suchen und das zugehörige Modul merken
        nachweis = session.query(Leistungsnachweis).filter(Leistungsnachweis.id == id).first()
        if nachweis is None:
            return render_template("fehler.html", meldung="Leistungsnachweis nicht gefunden"), 404
        modul_id = nachweis.modul_id

        # Eingaben prüfen; der bearbeitete Nachweis selbst zählt bei der Gewichtung nicht mit
        andere = summe_andere_gewichte(session, modul_id, id)
        fehler = nachweis_pruefen(name, gewicht_text, note_text, andere)
        if fehler is not None:
            return render_template("nachweis_formular.html", titel="Leistungsnachweis bearbeiten",
                                   aktion=url_for("nachweis_bearbeiten_speichern", id=id),
                                   zurueck=url_for("modul_ansicht", id=nachweis.modul_id),
                                   name=name, gewicht=gewicht_text, note=note_text,
                                   fehler=fehler)

        # Änderungen mit update() speichern
        session.query(Leistungsnachweis).filter(Leistungsnachweis.id == id).update(
            {"name": name, "gewicht": int(gewicht_text), "note": note_umwandeln(note_text)})
        session.commit()

    # Rückmeldung anzeigen und zurück zur Moduldetailseite
    flash("Die Änderungen am Leistungsnachweis wurden gespeichert.")
    return redirect(url_for("modul_ansicht", id=modul_id))


@app.route("/nachweis/<int:id>/loeschen", methods=["POST"])
def nachweis_loeschen(id):
    """Löscht einen Leistungsnachweis."""
    with Session() as session:
        # Leistungsnachweis suchen und das Modul merken, um danach dorthin zurückzukehren
        nachweis = session.query(Leistungsnachweis).filter(Leistungsnachweis.id == id).first()
        if nachweis is None:
            return render_template("fehler.html", meldung="Leistungsnachweis nicht gefunden"), 404
        modul_id = nachweis.modul_id

        # Leistungsnachweis löschen
        session.query(Leistungsnachweis).filter(Leistungsnachweis.id == id).delete()
        session.commit()

    # Rückmeldung anzeigen und zurück zur Moduldetailseite
    flash("Der Leistungsnachweis wurde gelöscht.")
    return redirect(url_for("modul_ansicht", id=modul_id))


# ----------------------------------------------------------------------
# Zielnoten-Rechner
# ----------------------------------------------------------------------
@app.route("/modul/<int:id>/zielnote")
def zielnote_formular(id):
    """Zeigt den Zielnoten-Rechner für ein Modul."""
    with Session() as session:
        # Modul suchen und den leeren Rechner anzeigen
        modul = session.query(Modul).filter(Modul.id == id).first()
        if modul is None:
            return render_template("fehler.html", meldung="Modul nicht gefunden"), 404
        return render_template("zielnote.html", modul=modul, wunschnote="",
                               ergebnis=None, fehler=None)


@app.route("/modul/<int:id>/zielnote", methods=["POST"])
def zielnote_berechnen(id):
    """Berechnet die benötigte Note für die eingegebene Wunschnote."""
    # Eingegebene Wunschnote lesen
    wunsch_text = request.form["wunschnote"].strip()

    with Session() as session:
        # Modul suchen; gibt es die id nicht, Fehlerseite mit Statuscode 404
        modul = session.query(Modul).filter(Modul.id == id).first()
        if modul is None:
            return render_template("fehler.html", meldung="Modul nicht gefunden"), 404

        # Eingabe prüfen (Sanitizing)
        if wunsch_text == "":
            return render_template("zielnote.html", modul=modul, wunschnote="",
                                   ergebnis=None, fehler="Bitte eine Wunschnote eingeben.")
        wunschnote = float(wunsch_text)
        if wunschnote < 1 or wunschnote > 6:
            return render_template("zielnote.html", modul=modul, wunschnote=wunsch_text,
                                   ergebnis=None,
                                   fehler="Die Wunschnote muss zwischen 1 und 6 liegen.")

        # Benötigte Note aus den Leistungsnachweisen berechnen (siehe berechnung.zielnote)
        nachweise = session.query(Leistungsnachweis).filter(
            Leistungsnachweis.modul_id == id).all()
        ergebnis = berechnung.zielnote(nachweise, wunschnote)
        return render_template("zielnote.html", modul=modul, wunschnote=wunsch_text,
                               ergebnis=ergebnis, fehler=None)


# ----------------------------------------------------------------------
# Auswertungen mit Diagrammen
# ----------------------------------------------------------------------
@app.route("/auswertung")
def auswertung():
    """Auswertungsseite mit Diagrammen zu Modulnoten und Modulstatus."""
    with Session() as session:
        # Note und Status aller Module berechnen
        alle_module = session.query(Modul).order_by(Modul.semester_id).all()
        zeilen = zeilen_erstellen(session, alle_module)

        # Modulnoten im Vergleich: nur Module, die schon eine Note haben
        namen = []
        noten = []
        for z in zeilen:
            if z["note"] is not None:
                namen.append(z["modul"].name)
                noten.append(z["note"])

        # Diagramm nur erstellen, wenn es mindestens eine Modulnote gibt
        plot_noten = None
        if len(namen) > 0:
            plot_noten = diagramme.balkendiagramm(namen, noten, "Modulnoten im Vergleich",
                                                  "Modul", "Note")

        # Anzahl Module pro Status
        k = berechnung.kennzahlen(zeilen)
        plot_status = diagramme.balkendiagramm(
            ["bestanden", "nicht bestanden", "offen"],
            [k["bestanden"], k["nicht_bestanden"], k["offen"]],
            "Module nach Status", "Status", "Anzahl Module")

        return render_template("auswertung.html", plot_noten=plot_noten,
                               plot_status=plot_status)


# ----------------------------------------------------------------------
# Fehlerseite für unbekannte Adressen
# ----------------------------------------------------------------------
@app.errorhandler(404)
def not_found(error):
    """Fehlerseite für unbekannte Adressen."""
    return render_template("fehler.html", meldung="Seite nicht gefunden"), 404


# ----------------------------------------------------------------------
# App starten (nur wenn main.py direkt ausgeführt wird)
# ----------------------------------------------------------------------
if __name__ == "__main__":
    app.run(debug=True)