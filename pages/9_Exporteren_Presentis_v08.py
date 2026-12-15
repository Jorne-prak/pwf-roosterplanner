import io,sys
from pathlib import Path
import pandas as pd
import streamlit as st
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'modules'))
from roostercontrole_v06 import audit
from roostercontrole_uitgebreid_v09 import audit_extra
from maatwerk_export_v09 import maak_maatwerk_excel
st.title('Excel-rooster voor de roostermaker')
st.warning('Voor handmatige invoer in Presentis. Alleen fictieve testgegevens.')
if 'pwf_v08_resultaat' not in st.session_state or 'pwf_v08_excel_bytes' not in st.session_state:
 st.info('Genereer eerst een rooster.');st.stop()
try:
 data=pd.read_excel(io.BytesIO(st.session_state['pwf_v08_excel_bytes']),sheet_name=None,dtype=str,keep_default_na=False,engine='openpyxl')
 for col in ('blokken','max_groep'):data['Vakken'][col]=pd.to_numeric(data['Vakken'][col],errors='raise')
 result=st.session_state['pwf_v08_resultaat']
 check_data=st.session_state.get('pwf_v09_check_data',data)
 issues=pd.concat([audit(result.copy(),check_data),audit_extra(result.copy(),check_data)],ignore_index=True).drop_duplicates()
except Exception as exc:st.error(str(exc));st.stop()
if not issues.empty:
 st.error('Roosterconflicten gevonden: export geblokkeerd.');st.dataframe(issues);st.stop()
puzzles=st.session_state.get('pwf_v09_puzzelpunten',pd.DataFrame())
if st.session_state.get('pwf_v09_mode')=='Maatwerk' and 'pwf_v09_puzzelpunten' not in st.session_state:
 st.error('Maatwerkstatus ontbreekt. Genereer opnieuw.');st.stop()
if len(puzzles):
 st.warning(f'{len(puzzles)} puzzelpunten. Het rooster is conflictvrij maar onvolledig.')
 st.dataframe(puzzles,hide_index=True,use_container_width=True)
else:st.success('Geen roosterconflicten en geen geregistreerde puzzelpunten.')
template=Path(__file__).resolve().parent.parent/'rooster_sjabloon.xlsx'
if not template.exists():st.error('rooster_sjabloon.xlsx ontbreekt.');st.stop()
try:content,warnings=maak_maatwerk_excel(result,data['Leerlingen'],template.read_bytes(),puzzles)
except Exception as exc:st.error(f'Export mislukt: {exc}');st.stop()
for msg in warnings:st.warning(msg)
st.download_button('Download Excel met Puzzelpunten',content,'PWF_rooster_met_puzzelpunten_PROEF.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',type='primary')
