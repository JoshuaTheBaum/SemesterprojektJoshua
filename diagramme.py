"""Erstellt Diagramme mit Plotly als HTML-Snippets für die Templates."""

import plotly.express as px


def balkendiagramm(x, y, titel, x_text, y_text):
    """Erstellt ein Balkendiagramm und gibt es als HTML-Snippet zurück."""
    fig = px.bar(x=x, y=y, title=f"<b>{titel}</b>",
                 labels={"x": x_text, "y": y_text})

    # Als HTML-Fragment ausgeben, das im Template mit | safe eingefügt wird (Folie 06)
    plot = fig.to_html(
        full_html=False,         # nur ein HTML-Fragment erzeugen
        include_plotlyjs="cdn",  # Plotly-Javascript aus dem Internet laden
    )
    return plot