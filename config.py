"""Konfiguration von GradeView: Datenbank und geheimer Schlüssel für die Session."""

# Pfad zur SQLite-Datenbank
DATENBANK_URL = "sqlite:///gradeview.db"

# Geheimer Schlüssel, mit dem Flask das Session-Cookie signiert. Ohne ihn
# funktionieren Login und Flash-Messages nicht. In einer echten Anwendung
# gehört er nicht ins Repository, sondern in eine Umgebungsvariable.
SECRET_KEY = "gradeview-semesterprojekt-pro2-4f8c2a91d7"
