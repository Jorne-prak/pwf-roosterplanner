"""PWF Roosterplanner 0.8: schoon menu met Streamlit st.navigation.
BELANGRIJK: bewaar de vorige app.py eerst als legacy_app.py.
"""
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parent

st.set_page_config(page_title='PWF Roosterplanner', page_icon='📅', layout='wide')

# Expliciete navigatie voorkomt dat losse hulpscripts onder pages/ als pagina verschijnen.
# Geen wijzigingen aan de rooster-engine of exportmodules.
PAGES = [
    ('🏠 Dashboard', 'legacy_app.py'),
    ('📂 Gegevens invoeren', 'pages/1_Centrale_Excel_upload.py'),
    ('⚙️ Rooster genereren', 'pages/3_Excel_naar_Presentis_proef.py'),
    ('✅ Rooster controleren', 'pages/5_Presentis_exportcontrole.py'),
    ('📥 Exporteren naar Presentis', 'pages/4_Presentis_codes_automatisch.py'),
]

missing = [path for _, path in PAGES if not (ROOT / path).is_file()]
if missing:
    st.error('Menu kan niet worden gestart. Ontbrekende bestanden: ' + ', '.join(missing))
    st.info('Controleer de bestandsnamen en zet de vorige app.py terug als legacy_app.py.')
    st.stop()

nav = st.navigation([st.Page(path, title=title, default=(i == 0)) for i, (title, path) in enumerate(PAGES)], position='sidebar')
nav.run()
