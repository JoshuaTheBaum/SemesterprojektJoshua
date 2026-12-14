"""Datenbankverbindung (SQLite) und SQLAlchemy-Datenklassen für GradeView."""

from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy import Column, Integer, String, Float
import config

# Datenbank-Verbindung herstellen
engine = create_engine(config.DATENBANK_URL)

# Basisklasse für die Datenklassen
Base = declarative_base()

# Session erstellen
Session = sessionmaker(bind=engine)


class Semester(Base):
    """Datenklasse für die Tabelle 'semester'."""
    __tablename__ = "semester"
    id = Column(Integer, primary_key=True)
    name = Column(String)


class Modul(Base):
    """Datenklasse für die Tabelle 'module'."""
    __tablename__ = "module"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    ects = Column(Integer)
    # Verknüpfung zum Semester über dessen id (ohne ForeignKey)
    semester_id = Column(Integer)


class Leistungsnachweis(Base):
    """Datenklasse für die Tabelle 'leistungsnachweise'."""
    __tablename__ = "leistungsnachweise"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    gewicht = Column(Integer)
    # None (leer), solange die Note noch offen ist
    note = Column(Float)
    # Verknüpfung zum Modul über dessen id (ohne ForeignKey)
    modul_id = Column(Integer)



class Benutzer(Base):
    """Datenklasse für die Tabelle 'benutzer'."""
    __tablename__ = "benutzer"
    id = Column(Integer, primary_key=True)
    name = Column(String)
    # Nur der Hash des Passworts wird gespeichert, nie das Passwort selbst (Folie 06)
    passwort_hash = Column(String)


# Tabellen erzeugen, falls sie noch nicht existieren
Base.metadata.create_all(engine)