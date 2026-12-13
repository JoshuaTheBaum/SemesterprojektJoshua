"""GradeView – Flask-Webapplikation zur persönlichen Notenübersicht.

Enthält alle Routen der App: Dashboard, Semester- und Modulansicht,
Formulare zum Erfassen/Bearbeiten/Löschen, Zielnoten-Rechner und Auswertungen.
"""
from flask import Flask, render_template, request, redirect, url_for
from models import Session, Semester, Modul, Leistungsnachweis
import daten
import berechnung
import diagramme

app = Flask(__name__)
daten.beispieldaten_einfuegen()


def zeilen_erstellen(session, module_liste):
    """Berechnet für jedes Modul die Note und den Status.

    Gibt eine Liste von Dicts mit den Schlüsseln 'modul', 'note' und 'status' zurück.
    """
    zeilen = []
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
    if name == "":
        return "Bitte einen Namen eingeben."
    if ects_text == "":
        return "Bitte die ECTS eingeben."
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


@app.route("/")
def index():
    """Dashboard mit Semester-Kacheln, Kennzahlen und Diagramm der Semesterschnitte."""
    with Session() as session:
        alle_semester = session.query(Semester).order_by(Semester.id).all()
        alle_module = session.query(Modul).all()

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

        plot = None
        if len(namen) > 0:
            plot = diagramme.balkendiagramm(namen, schnitte, "Notenentwicklung",
                                            "Semester", "Semesterschnitt")

        return render_template("index.html", semester_liste=semester_liste, k=k, plot=plot)


@app.route("/semester/<int:id>")
def semester_ansicht(id):
    """Zeigt alle Module eines Semesters mit Note, Status und Semesterschnitt."""
    with Session() as session:
        gefunden = session.query(Semester).filter(Semester.id == id).first()
        if gefunden is None:
            return render_template("fehler.html", meldung="Semester nicht gefunden"), 404

        module_liste = session.query(Modul).filter(Modul.semester_id == id).all()
        zeilen = zeilen_erstellen(session, module_liste)
        schnitt = berechnung.semesterschnitt(zeilen)
        return render_template("semester.html", semester=gefunden,
                               zeilen=zeilen, schnitt=schnitt)


@app.route("/modul/<int:id>")
def modul_ansicht(id):
    """Zeigt ein Modul mit allen Leistungsnachweisen und der Modulnote."""
    with Session() as session:
        modul = session.query(Modul).filter(Modul.id == id).first()
        if modul is None:
            return render_template("fehler.html", meldung="Modul nicht gefunden"), 404

        nachweise = session.query(Leistungsnachweis).filter(
            Leistungsnachweis.modul_id == id).all()
        note = berechnung.modulnote(nachweise)
        return render_template("modul.html", modul=modul, nachweise=nachweise,
                               note=note, status=berechnung.status(note))


@app.route("/semester/<int:id>/modul/neu")
def modul_neu(id):
    """Zeigt das leere Formular für ein neues Modul."""
    if not semester_existiert(id):
        return render_template("fehler.html", meldung="Semester nicht gefunden"), 404

    return render_template("modul_formular.html", titel="Neues Modul",
                           aktion=url_for("modul_neu_speichern", id=id),
                           zurueck=url_for("semester_ansicht", id=id),
                           name="", ects=4, fehler=None)


@app.route("/semester/<int:id>/modul/neu", methods=["POST"])
def modul_neu_speichern(id):
    """Speichert ein neues Modul im Semester."""
    if not semester_existiert(id):
        return render_template("fehler.html", meldung="Semester nicht gefunden"), 404

    name = request.form["name"].strip()
    ects_text = request.form["ects"].strip()

    fehler = modul_pruefen(name, ects_text)
    if fehler is not None:
        return render_template("modul_formular.html", titel="Neues Modul",
                               aktion=url_for("modul_neu_speichern", id=id),
                               zurueck=url_for("semester_ansicht", id=id),
                               name=name, ects=ects_text, fehler=fehler)

    with Session() as session:
        session.add_all([Modul(name=name, ects=int(ects_text), semester_id=id)])
        session.commit()
    return redirect(url_for("semester_ansicht", id=id))


@app.route("/modul/<int:id>/bearbeiten")
def modul_bearbeiten(id):
    """Zeigt das Formular mit den Daten eines bestehenden Moduls."""
    with Session() as session:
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
    name = request.form["name"].strip()
    ects_text = request.form["ects"].strip()

    fehler = modul_pruefen(name, ects_text)
    if fehler is not None:
        return render_template("modul_formular.html", titel="Modul bearbeiten",
                               aktion=url_for("modul_bearbeiten_speichern", id=id),
                               zurueck=url_for("modul_ansicht", id=id),
                               name=name, ects=ects_text, fehler=fehler)

    with Session() as session:
        session.query(Modul).filter(Modul.id == id).update(
            {"name": name, "ects": int(ects_text)})
        session.commit()
    return redirect(url_for("modul_ansicht", id=id))


@app.route("/modul/<int:id>/loeschen", methods=["POST"])
def modul_loeschen(id):
    """Löscht ein Modul mitsamt seinen Leistungsnachweisen."""
    with Session() as session:
        modul = session.query(Modul).filter(Modul.id == id).first()
        if modul is None:
            return render_template("fehler.html", meldung="Modul nicht gefunden"), 404
        semester_id = modul.semester_id

        session.query(Leistungsnachweis).filter(
            Leistungsnachweis.modul_id == id).delete()
        session.query(Modul).filter(Modul.id == id).delete()
        session.commit()
    return redirect(url_for("semester_ansicht", id=semester_id))


def summe_andere_gewichte(session, modul_id, ausser_id):
    """Summiert die Gewichtungen aller Leistungsnachweise eines Moduls.

    Der Leistungsnachweis mit der id ausser_id wird nicht mitgezählt
    (wichtig beim Bearbeiten). Beim Erfassen ist ausser_id None.
    """
    summe = 0
    nachweise = session.query(Leistungsnachweis).filter(
        Leistungsnachweis.modul_id == modul_id).all()
    for n in nachweise:
        if n.id != ausser_id:
            summe = summe + n.gewicht
    return summe


def nachweis_pruefen(name, gewicht_text, note_text, andere_gewichte):
    """Prüft die Eingaben des Leistungsnachweis-Formulars (Sanitizing).

    Gibt eine Fehlermeldung zurück oder None, wenn alles in Ordnung ist.
    """
    if name == "":
        return "Bitte eine Bezeichnung eingeben."
    if gewicht_text == "":
        return "Bitte die Gewichtung eingeben."

    gewicht = int(gewicht_text)
    if gewicht <= 0 or gewicht > 100:
        return "Die Gewichtung muss zwischen 1 und 100 % liegen."
    if andere_gewichte + gewicht > 100:
        return f"Die Gewichtungen ergeben mehr als 100 % (bereits vergeben: {andere_gewichte} %)."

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
    if not modul_existiert(id):
        return render_template("fehler.html", meldung="Modul nicht gefunden"), 404

    return render_template("nachweis_formular.html", titel="Neuer Leistungsnachweis",
                           aktion=url_for("nachweis_neu_speichern", id=id),
                           zurueck=url_for("modul_ansicht", id=id),
                           name="", gewicht="", note="", fehler=None)


@app.route("/modul/<int:id>/nachweis/neu", methods=["POST"])
def nachweis_neu_speichern(id):
    """Speichert einen neuen Leistungsnachweis im Modul."""
    if not modul_existiert(id):
        return render_template("fehler.html", meldung="Modul nicht gefunden"), 404

    name = request.form["name"].strip()
    gewicht_text = request.form["gewicht"].strip()
    note_text = request.form["note"].strip()

    with Session() as session:
        andere = summe_andere_gewichte(session, id, None)
        fehler = nachweis_pruefen(name, gewicht_text, note_text, andere)
        if fehler is not None:
            return render_template("nachweis_formular.html", titel="Neuer Leistungsnachweis",
                                   aktion=url_for("nachweis_neu_speichern", id=id),
                                   zurueck=url_for("modul_ansicht", id=id),
                                   name=name, gewicht=gewicht_text, note=note_text,
                                   fehler=fehler)

        session.add_all([Leistungsnachweis(name=name, gewicht=int(gewicht_text),
                                           note=note_umwandeln(note_text), modul_id=id)])
        session.commit()
    return redirect(url_for("modul_ansicht", id=id))


@app.route("/nachweis/<int:id>/bearbeiten")
def nachweis_bearbeiten(id):
    """Zeigt das Formular mit den Daten eines bestehenden Leistungsnachweises."""
    with Session() as session:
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
    name = request.form["name"].strip()
    gewicht_text = request.form["gewicht"].strip()
    note_text = request.form["note"].strip()

    with Session() as session:
        nachweis = session.query(Leistungsnachweis).filter(Leistungsnachweis.id == id).first()
        if nachweis is None:
            return render_template("fehler.html", meldung="Leistungsnachweis nicht gefunden"), 404
        modul_id = nachweis.modul_id

        andere = summe_andere_gewichte(session, modul_id, id)
        fehler = nachweis_pruefen(name, gewicht_text, note_text, andere)
        if fehler is not None:
            return render_template("nachweis_formular.html", titel="Leistungsnachweis bearbeiten",
                                   aktion=url_for("nachweis_bearbeiten_speichern", id=id),
                                   zurueck=url_for("modul_ansicht", id=nachweis.modul_id),
                                   name=name, gewicht=gewicht_text, note=note_text,
                                   fehler=fehler)

        session.query(Leistungsnachweis).filter(Leistungsnachweis.id == id).update(
            {"name": name, "gewicht": int(gewicht_text), "note": note_umwandeln(note_text)})
        session.commit()
    return redirect(url_for("modul_ansicht", id=modul_id))


@app.route("/nachweis/<int:id>/loeschen", methods=["POST"])
def nachweis_loeschen(id):
    """Löscht einen Leistungsnachweis."""
    with Session() as session:
        nachweis = session.query(Leistungsnachweis).filter(Leistungsnachweis.id == id).first()
        if nachweis is None:
            return render_template("fehler.html", meldung="Leistungsnachweis nicht gefunden"), 404
        modul_id = nachweis.modul_id

        session.query(Leistungsnachweis).filter(Leistungsnachweis.id == id).delete()
        session.commit()
    return redirect(url_for("modul_ansicht", id=modul_id))


@app.route("/modul/<int:id>/zielnote")
def zielnote_formular(id):
    """Zeigt den Zielnoten-Rechner für ein Modul."""
    with Session() as session:
        modul = session.query(Modul).filter(Modul.id == id).first()
        if modul is None:
            return render_template("fehler.html", meldung="Modul nicht gefunden"), 404
        return render_template("zielnote.html", modul=modul, wunschnote="",
                               ergebnis=None, fehler=None)


@app.route("/modul/<int:id>/zielnote", methods=["POST"])
def zielnote_berechnen(id):
    """Berechnet die benötigte Note für die eingegebene Wunschnote."""
    wunsch_text = request.form["wunschnote"].strip()

    with Session() as session:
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

        nachweise = session.query(Leistungsnachweis).filter(
            Leistungsnachweis.modul_id == id).all()
        ergebnis = berechnung.zielnote(nachweise, wunschnote)
        return render_template("zielnote.html", modul=modul, wunschnote=wunsch_text,
                               ergebnis=ergebnis, fehler=None)


@app.route("/auswertung")
def auswertung():
    """Auswertungsseite mit Diagrammen zu Modulnoten und Modulstatus."""
    with Session() as session:
        alle_module = session.query(Modul).order_by(Modul.semester_id).all()
        zeilen = zeilen_erstellen(session, alle_module)

        # Modulnoten im Vergleich: nur Module, die schon eine Note haben
        namen = []
        noten = []
        for z in zeilen:
            if z["note"] is not None:
                namen.append(z["modul"].name)
                noten.append(z["note"])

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


@app.errorhandler(404)
def not_found(error):
    """Fehlerseite für unbekannte Adressen."""
    return render_template("fehler.html", meldung="Seite nicht gefunden"), 404


if __name__ == "__main__":
    app.run(debug=True)