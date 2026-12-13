"""GradeView – Flask-Webapplikation zur persönlichen Notenübersicht.

Enthält alle Routen der App: Dashboard, Semester- und Modulansicht,
Formulare zum Erfassen/Bearbeiten/Löschen, Zielnoten-Rechner und Auswertungen.
"""

# Funktionen aus Flask und die eigenen Module der App importieren
from flask import Flask, render_template, request, redirect, url_for
from models import Session, Semester, Modul, Leistungsnachweis
import daten
import berechnung
import diagramme

# Flask-App erstellen und beim Start die Beispieldaten einfügen
# (nur wenn die Datenbank noch leer ist)
app = Flask(__name__)
daten.beispieldaten_einfuegen()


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

    # Nach dem Speichern umleiten, damit das Formular beim Neuladen
    # der Seite nicht nochmals abgeschickt wird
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

    # Zurück zur Moduldetailseite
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

    # Zurück zur Semesterübersicht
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

    # Nach dem Speichern zurück zur Moduldetailseite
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

    # Zurück zur Moduldetailseite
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

    # Zurück zur Moduldetailseite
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