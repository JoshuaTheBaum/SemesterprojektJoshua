"""Berechnungen für GradeView: Modulnote, Status, Schnitte, Kennzahlen und Zielnote."""


def modulnote(nachweise):
    """Berechnet die gewichtete Modulnote.

    Gibt None zurück, wenn noch eine Note offen ist oder die
    Gewichtungen zusammen nicht 100 % ergeben.
    """
    summe_gewicht = 0
    summe_noten = 0
    for n in nachweise:
        if n.note is None:
            return None
        summe_gewicht = summe_gewicht + n.gewicht
        summe_noten = summe_noten + n.note * n.gewicht

    if summe_gewicht != 100:
        return None
    return round(summe_noten / 100, 2)


def status(note):
    """Gibt den Status eines Moduls als Text zurück."""
    if note is None:
        return "offen"
    if note >= 4:
        return "bestanden"
    return "nicht bestanden"


def semesterschnitt(zeilen):
    """Berechnet den ECTS-gewichteten Schnitt aller Module mit Note.

    zeilen ist eine Liste von Dicts mit den Schlüsseln 'modul' und 'note'.
    """
    summe_ects = 0
    summe_noten = 0
    for z in zeilen:
        if z["note"] is not None:
            summe_ects = summe_ects + z["modul"].ects
            summe_noten = summe_noten + z["note"] * z["modul"].ects

    if summe_ects == 0:
        return None
    return round(summe_noten / summe_ects, 2)


def kennzahlen(zeilen):
    """Berechnet die Kennzahlen für das Dashboard.

    Gibt ein Dict mit Gesamtschnitt, gesammelten ECTS und der Anzahl
    bestandener, nicht bestandener und offener Module zurück.
    """
    ects = 0
    bestanden = 0
    nicht_bestanden = 0
    offen = 0
    for z in zeilen:
        if z["status"] == "bestanden":
            bestanden = bestanden + 1
            ects = ects + z["modul"].ects
        elif z["status"] == "nicht bestanden":
            nicht_bestanden = nicht_bestanden + 1
        else:
            offen = offen + 1

    return {
        "schnitt": semesterschnitt(zeilen),
        "ects": ects,
        "bestanden": bestanden,
        "nicht_bestanden": nicht_bestanden,
        "offen": offen,
    }


def zielnote(nachweise, wunschnote):
    """Berechnet, welche Note in den offenen Leistungsnachweisen nötig ist,
    um die Wunschnote im Modul zu erreichen.

    Gibt ein Dict mit 'note' (benötigter Schnitt oder None) und 'meldung' zurück.
    """
    summe_gewicht = 0
    offenes_gewicht = 0
    erreicht = 0
    for n in nachweise:
        summe_gewicht = summe_gewicht + n.gewicht
        if n.note is None:
            offenes_gewicht = offenes_gewicht + n.gewicht
        else:
            erreicht = erreicht + n.note * n.gewicht

    if summe_gewicht != 100:
        return {"note": None, "meldung": "Die Gewichtungen ergeben noch nicht 100 %."}
    if offenes_gewicht == 0:
        return {"note": None, "meldung": "Alle Noten sind bereits eingetragen."}

    # Wunschnote * 100 = erreichte Punkte + benötigte Note * offenes Gewicht
    benoetigt = round((wunschnote * 100 - erreicht) / offenes_gewicht, 2)

    if benoetigt > 6:
        # Bestmögliche Modulnote: in allen offenen Leistungsnachweisen eine 6
        maximal = round((erreicht + 6 * offenes_gewicht) / 100, 2)
        meldung = f"Die Wunschnote ist nicht mehr erreichbar. Maximal erreichbar ist eine {maximal}."
    elif benoetigt < 1:
        meldung = "Die Wunschnote ist bereits sicher erreicht."
    else:
        meldung = f"Du brauchst im Schnitt eine {benoetigt} in den offenen Leistungsnachweisen."
    return {"note": benoetigt, "meldung": meldung}