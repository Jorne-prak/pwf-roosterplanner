import io
import sys
from pathlib import Path
import pandas as pd
import streamlit as st
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'modules'))
from hoofdvak_controle_v09 import audit, aandachtspunten
from roostercontrole_uitgebreid_v09 import audit_extra
from maatwerk_export_v09 import maak_maatwerk_excel

st.title('PWF | Excel-export voor de roostermaker')
st.caption('Alleen fictieve testgegevens. Handmatige invoer in Presentis.')
if 'pwf_v08_resultaat' not in st.session_state or 'pwf_v08_excel_bytes' not in st.session_state:
    st.info('Genereer eerst een rooster.')
    st.stop()
try:
    data = pd.read_excel(io.BytesIO(st.session_state['pwf_v08_excel_bytes']), sheet_name=None,
                         dtype=str, keep_default_na=False, engine='openpyxl')
    for col in ('blokken', 'max_groep'):
        data['Vakken'][col] = pd.to_numeric(data['Vakken'][col], errors='raise')
    result = st.session_state['pwf_v08_resultaat']
    check_data = st.session_state.get('pwf_v09_check_data', data)
    issues = pd.concat([audit(result.copy(), check_data), audit_extra(result.copy(), check_data)],
                       ignore_index=True).drop_duplicates()
    notes = aandachtspunten(result, data)
except Exception as exc:
    st.error(f'Controle voor export mislukt: {exc}')
    st.stop()
if not issues.empty:
    st.error('Export geblokkeerd vanwege harde roosterconflicten.')
    st.dataframe(issues, hide_index=True, use_container_width=True)
    st.stop()
if not notes.empty:
    st.warning('Hoofdvak in twee losse blokken: toegestaan, aandachtspunt.')
    st.dataframe(notes, hide_index=True, use_container_width=True)
puzzles = st.session_state.get('pwf_v09_puzzelpunten', pd.DataFrame())
if len(puzzles):
    st.warning(f'{len(puzzles)} open puzzelpunten: dit rooster is onvolledig.')
    st.dataframe(puzzles, hide_index=True, use_container_width=True)
template = Path(__file__).resolve().parent.parent / 'rooster_sjabloon.xlsx'
if not template.exists():
    st.error('rooster_sjabloon.xlsx ontbreekt.')
    st.stop()
try:
    content, warnings = maak_maatwerk_excel(result, data['Leerlingen'], template.read_bytes(), puzzles)
except Exception as exc:
    st.error(f'Excel-export mislukt: {exc}')
    st.stop()
for message in warnings:
    st.warning(message)
st.download_button('Download Excel-rooster', content, 'PWF_rooster_met_puzzelpunten_PROEF.xlsx',
                   mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet', type='primary')
