"""PWF Roosterplanner 0.10: herstel bestaande v0.9 gebruikersroute.

De bestaande, op v0.9 geteste modules en pagina's blijven de uitvoerende code.
De nieuwe modules/engine.py wordt hier bewust NIET als vervanging gebruikt.
"""
from pathlib import Path
import streamlit as st

st.set_page_config(page_title="JOEP | Jouw Onderwijs Efficiënt Plannen", page_icon="📅", layout="wide")
from joep_theme import apply_theme
apply_theme()
ROOT = Path(__file__).resolve().parent

# Functionele v0.9-route, met bestaande bestandsnamen en sessiesleutels.
PAGES = [
    ("Dashboard", "dashboard_v08.py"),
    ("Gegevens invoeren", "pages/6_Gegevensinvoer_v08.py"),
    ("Rooster genereren", "pages/7_Rooster_genereren_v08.py"),
    ("Rooster controleren", "pages/8_Rooster_controleren_v08.py"),
    ("Excel voor roostermaker", "pages/9_Exporteren_Presentis_v08.py"),
]

missing = [path for _, path in PAGES if not (ROOT / path).is_file()]
if missing:
    st.error("De bestaande v0.9-pagina's zijn niet compleet aanwezig.")
    st.code("\n".join(missing), language="text")
    st.info("Herstel deze bestanden uit de branch v0.9-opschoning. Wijzig main niet.")
    st.stop()

navigation = st.navigation([
    st.Page(path, title=title, default=(index == 0))
    for index, (title, path) in enumerate(PAGES)
], position="sidebar")
navigation.run()
