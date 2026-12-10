"""PWF Roosterplanner 0.8: menu met eigen dashboard; bestaande modules blijven intact."""
from pathlib import Path
import streamlit as st

ROOT = Path(__file__).resolve().parent
st.set_page_config(page_title='PWF Roosterplanner',page_icon='📅',layout='wide')
PAGES = [
    ('🏠 Dashboard','dashboard_v08.py'),
    ('📂 Gegevens invoeren','pages/1_Centrale_Excel_upload.py'),
    ('⚙️ Rooster genereren','pages/3_Excel_naar_Presentis_proef.py'),
    ('✅ Rooster controleren','pages/5_Presentis_exportcontrole.py'),
    ('📥 Exporteren naar Presentis','pages/4_Presentis_codes_automatisch.py'),
]
missing=[path for _,path in PAGES if not (ROOT/path).is_file()]
if missing:
    st.error('Ontbrekende bestanden: '+', '.join(missing))
    st.stop()
nav=st.navigation([st.Page(path,title=title,default=(i==0)) for i,(title,path) in enumerate(PAGES)],position='sidebar')
nav.run()
