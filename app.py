"""PWF Roosterplanner 0.9 - hoofdmenu inclusief regelregister-testpagina."""
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title="PWF Roosterplanner", page_icon="📅", layout="wide")

PAGES = [
    ("🏠 Dashboard", "dashboard_v08.py"),
    ("📂 Gegevens invoeren", "pages/6_Gegevensinvoer_v08.py"),
    ("⚙️ Rooster genereren", "pages/7_Rooster_genereren_v08.py"),
    ("✅ Rooster controleren", "pages/8_Rooster_controleren_v08.py"),
    ("📥 Exporteren naar Presentis", "pages/9_Exporteren_Presentis_v08.py"),
    ("🧪 Regelregister testen", "pages/7_Rooster_genereren_regelregister_TEST.py"),
    ("🧪 Geïntegreerde engine TEST", "pages/7_Rooster_genereren_geintegreerd_TEST.py"),
    ("🧩 Geïntegreerde engine testen", "pages/7_Rooster_genereren_geintegreerd_TEST.py"),
]

missing = [path for _, path in PAGES if not (ROOT / path).is_file()]
if missing:
    st.error("Menu kan niet starten. Ontbrekende bestanden: " + ", ".join(missing))
    st.info("Controleer de bestandsnamen en de map pages op de testbranch.")
    st.stop()

nav = st.navigation(
    [st.Page(path, title=title, default=(index == 0))
     for index, (title, path) in enumerate(PAGES)],
    position="sidebar",
)
nav.run()
