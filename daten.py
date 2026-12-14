"""Beispieldaten für GradeView und Funktion zum Einfügen in die leere Datenbank."""

from werkzeug.security import generate_password_hash
from models import Session, Semester, Modul, Leistungsnachweis, Benutzer

# Beispieldaten als Listen von Dicts (Studienplan Digital Business Management)
semester = [
    {"id": 1, "name": "1. Semester"},
    {"id": 2, "name": "2. Semester"},
    {"id": 3, "name": "3. Semester"},
    {"id": 4, "name": "4. Semester"},
    {"id": 5, "name": "5. Semester"},
    {"id": 6, "name": "6. Semester"},
    {"id": 7, "name": "7. Semester"},
    {"id": 8, "name": "8. Semester"},
]

# Alle Module mit 4 ECTS, die Bachelor Thesis mit 12 ECTS
module = [
    {"id": 1, "name": "Wissenschaftliches Arbeiten", "ects": 4, "semester_id": 1},
    {"id": 2, "name": "Mathematik", "ects": 4, "semester_id": 1},
    {"id": 3, "name": "Grundlagen von Informationssystemen", "ects": 4, "semester_id": 1},
    {"id": 4, "name": "Design Thinking", "ects": 4, "semester_id": 1},
    {"id": 5, "name": "Digital Business", "ects": 4, "semester_id": 1},
    {"id": 6, "name": "Statistik", "ects": 4, "semester_id": 2},
    {"id": 7, "name": "Kommunikation", "ects": 4, "semester_id": 2},
    {"id": 8, "name": "Konzeption und Prototyping", "ects": 4, "semester_id": 2},
    {"id": 9, "name": "Betriebswirtschaft", "ects": 4, "semester_id": 2},
    {"id": 10, "name": "Digitale Strategien und Geschäftsmodelle", "ects": 4, "semester_id": 2},
    {"id": 11, "name": "AI Fundamentals", "ects": 4, "semester_id": 3},
    {"id": 12, "name": "Recht", "ects": 4, "semester_id": 3},
    {"id": 13, "name": "Programmierung 1", "ects": 4, "semester_id": 3},
    {"id": 14, "name": "Wirtschaftsinformatik", "ects": 4, "semester_id": 3},
    {"id": 15, "name": "Digital Marketing", "ects": 4, "semester_id": 3},
    {"id": 16, "name": "Innovation", "ects": 4, "semester_id": 4},
    {"id": 17, "name": "Requirements Engineering", "ects": 4, "semester_id": 4},
    {"id": 18, "name": "Programmierung 2", "ects": 4, "semester_id": 4},
    {"id": 19, "name": "Projektmanagement", "ects": 4, "semester_id": 4},
    {"id": 20, "name": "Datenbankmanagementsysteme", "ects": 4, "semester_id": 5},
    {"id": 21, "name": "Human Computer Interaction", "ects": 4, "semester_id": 5},
    {"id": 22, "name": "Wahlpflichtmodul 1", "ects": 4, "semester_id": 5},
    {"id": 23, "name": "Wahlpflichtmodul 2", "ects": 4, "semester_id": 5},
    {"id": 24, "name": "Wahlpflichtmodul 3", "ects": 4, "semester_id": 5},
    {"id": 25, "name": "Markt- und Sozialforschung", "ects": 4, "semester_id": 6},
    {"id": 26, "name": "Business Intelligence", "ects": 4, "semester_id": 6},
    {"id": 27, "name": "Agiles Projektmanagement", "ects": 4, "semester_id": 6},
    {"id": 28, "name": "Wahlpflichtmodul 4", "ects": 4, "semester_id": 6},
    {"id": 29, "name": "Wahlpflichtmodul 5", "ects": 4, "semester_id": 6},
    {"id": 30, "name": "Wahlpflichtmodul 6", "ects": 4, "semester_id": 6},
    {"id": 31, "name": "Doing and Designing Research", "ects": 4, "semester_id": 7},
    {"id": 32, "name": "Digital Relationship Management", "ects": 4, "semester_id": 7},
    {"id": 33, "name": "Wahlpflichtmodul 7", "ects": 4, "semester_id": 7},
    {"id": 34, "name": "Wahlpflichtmodul 8", "ects": 4, "semester_id": 7},
    {"id": 35, "name": "Wahlpflichtmodul 9", "ects": 4, "semester_id": 7},
    {"id": 36, "name": "Wahlpflichtmodul 10", "ects": 4, "semester_id": 8},
    {"id": 37, "name": "Wahlpflichtmodul 11", "ects": 4, "semester_id": 8},
    {"id": 38, "name": "Unternehmensprojekt", "ects": 4, "semester_id": 8},
    {"id": 39, "name": "Bachelor Thesis", "ects": 12, "semester_id": 8},
]

# Einige Beispielnoten zum Testen; None = Note noch offen
nachweise = [
    {"id": 1, "name": "Prüfung", "gewicht": 100, "note": 4.5, "modul_id": 2},
    {"id": 2, "name": "Prüfung", "gewicht": 60, "note": 5.0, "modul_id": 13},
    {"id": 3, "name": "Projekt", "gewicht": 40, "note": 4.5, "modul_id": 13},
    {"id": 4, "name": "Prüfung", "gewicht": 100, "note": 3.5, "modul_id": 6},
    {"id": 5, "name": "Prüfung 1", "gewicht": 10, "note": 2.0, "modul_id": 18},
    {"id": 6, "name": "Prüfung 2", "gewicht": 20, "note": None, "modul_id": 18},
    {"id": 7, "name": "Prüfung 3", "gewicht": 20, "note": None, "modul_id": 18},
    {"id": 8, "name": "Projekt", "gewicht": 50, "note": None, "modul_id": 18},
]


def beispieldaten_einfuegen():
    """Fügt die Beispieldaten ein, falls die Datenbank noch leer ist."""
    with Session() as session:
        # Wenn schon ein Semester existiert, nichts tun
        if session.query(Semester).first() is not None:
            return

        # Dicts in Objekte der Datenklassen umwandeln
        objekte = []
        for s in semester:
            objekte.append(Semester(id=s["id"], name=s["name"]))
        for m in module:
            objekte.append(Modul(id=m["id"], name=m["name"], ects=m["ects"],
                                 semester_id=m["semester_id"]))
        for n in nachweise:
            objekte.append(Leistungsnachweis(id=n["id"], name=n["name"],
                                             gewicht=n["gewicht"], note=n["note"],
                                             modul_id=n["modul_id"]))

        # Alle Objekte auf einmal speichern
        session.add_all(objekte)
        session.commit()


def testbenutzer_einfuegen():
    """Legt ein Testkonto an, falls es noch keinen Benutzer gibt.

    Zugangsdaten des Testkontos: Benutzername "demo", Passwort "demo1234".
    """
    with Session() as session:
        # Wenn schon ein Benutzer existiert, nichts tun
        if session.query(Benutzer).first() is not None:
            return

        # Passwort nur als Hash speichern (Folie 06)
        passwort_hash = generate_password_hash("demo1234", method="pbkdf2:sha256")
        session.add_all([Benutzer(name="demo", passwort_hash=passwort_hash)])
        session.commit()
