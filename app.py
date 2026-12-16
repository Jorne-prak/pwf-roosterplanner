"""PWF Roosterplanner v0.9: expliciet menu met unieke URL-paden."""
from pathlib import Path
import streamlit as st

st.set_page_config(page_title="PWF Roosterplanner", page_icon="📅", layout="wide")
ROOT = Path(__file__).resolve().parent

# Unieke url_path voorkomt botsingen tussen de twee rooster-testpagina's.
PAGES = [
    ("Dashboard", "dashboard_v08.py", "dashboard"),
    ("Gegevens invoeren", "pages/6_Gegevensinvoer_v08.py", "gegevens-invoeren"),
    ("Rooster genereren", "pages/7_Rooster_genereren_v08.py", "rooster-genereren"),
    ("Rooster controleren", "pages/8_Rooster_controleren_v08.py", "rooster-controleren"),
    ("Exporteren naar Presentis", "pages/9_Exporteren_Presentis_v08.py", "exporteren-presentis"),
    ("Regelregister testen", "pages/7_Rooster_genereren_regelregister_TEST.py", "regelregister-test"),
    ("Geïntegreerde engine testen", "pages/7_Rooster_genereren_geintegreerd_TEST.py", "geintegreerde-engine-test"),
]

beschikbaar = []
ontbrekend = []
for title, relative_path, url_path in PAGES:
    path = ROOT / relative_path
    if path.is_file():
        beschikbaar.append(st.Page(str(path), title=title, url_path=url_path, default=(title == "Dashboard")))
    else:
        ontbrekend.append(relative_path)

if ontbrekend:
    st.warning("Niet alle pagina's zijn aanwezig op deze branch: " + ", ".join(ontbrekend))

if not beschikbaar:
    st.error("Geen pagina's gevonden. Controleer de map pages en de branch.")
    st.stop()

navigatie = st.navigation(beschikbaar, position="sidebar")
navigatie.run()
