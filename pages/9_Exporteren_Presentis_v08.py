"""PWF 0.9: download Excel voor de roostermaker, geen CSV-import."""
import io
import sys
from pathlib import Path
import pandas as pd
import streamlit as st
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'modules'))
from roostercontrole_v06 import audit
from roostercontrole_uitgebreid_v09 import audit_extra
from rooster_excel_export_v09 import maak_rooster_excel

st.title('Rooster downloaden voor de roostermaker')
st.caption('PWF Roosterplanner 0.9 | Excel voor handmatige invoer in Presentis')
st.warning('Testfase: alleen fictieve gegevens. Dit bestand wordt niet automatisch in Presentis geïmporteerd.')
if 'pwf_v08_excel_bytes' not in st.session_state or 'pwf_v08_resultaat' not in st.session_state:
    st.info('Upload eerst de centrale Excel en genereer een proefrooster.')
    st.stop()
try:
    data=pd.read_excel(io.BytesIO(st.session_state['pwf_v08_excel_bytes']),sheet_name=None,dtype=str,keep_default_na=False,engine='openpyxl')
    for col in ('blokken','max_groep'):data['Vakken'][col]=pd.to_numeric(data['Vakken'][col],errors='raise')
    result=st.session_state['pwf_v08_resultaat']
    errors=pd.concat([audit(result.copy(),data),audit_extra(result.copy(),data)],ignore_index=True).drop_duplicates()
except Exception as exc:
    st.error(f'Controle mislukt: {exc}')
    st.stop()
if not errors.empty:
    st.error(f'Export geblokkeerd: {len(errors)} roosterprobleemmeldingen.')
    st.dataframe(errors,hide_index=True,use_container_width=True)
    st.stop()
st.success('Roostercontrole akkoord. Excel-export kan worden gemaakt.')
# Template shipped as an asset in the repository root, not uploaded by the user.
root=Path(__file__).resolve().parent.parent
path=root/'rooster_sjabloon.xlsx'
if not path.exists():
    st.error('Het sjabloon rooster_sjabloon.xlsx ontbreekt in de hoofdmap van GitHub.')
    st.stop()
try:
    excel,warnings=maak_rooster_excel(result,data['Leerlingen'],path.read_bytes())
except Exception as exc:
    st.error(f'Excel-export mislukt: {exc}')
    st.stop()
for warning in warnings:st.warning(warning)
st.download_button('Download Excel-rooster voor handmatige Presentis-invoer',excel,
                   file_name='PWF_rooster_voor_roostermaker_PROEF.xlsx',
                   mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                   type='primary',use_container_width=True)
st.info('De originele sjabloonindeling blijft behouden. Het tabblad Invoerregels bevat alle leerlingregels, inclusief klassen die niet in het overzicht passen.')
