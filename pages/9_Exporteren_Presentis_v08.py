"""JOEP: export a checked integrated roster using the existing Excel exporter."""
import io
import sys
from pathlib import Path
import pandas as pd
import streamlit as st
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'modules'))
from rooster_excel_export_v09 import maak_rooster_excel

st.title('JOEP | Excel voor de roostermaker')
result=st.session_state.get('joep_v010_engine_resultaat')
raw=st.session_state.get('pwf_v08_excel_bytes')
checked=st.session_state.get('joep_rooster_gecontroleerd') is True
if not isinstance(result,dict) or raw is None:
 st.warning('Genereer eerst een rooster met de geïntegreerde JOEP-engine.')
 st.stop()
if not checked:
 st.error('Export geblokkeerd. Open eerst Rooster controleren en los alle gemelde problemen op.')
 st.stop()
if result.get('Status')!='Volledig' or result.get('Puzzelpunten'):
 st.error('Geen volledige goedgekeurde roosteruitvoer. Export geblokkeerd.')
 st.stop()
try:
 data=pd.read_excel(io.BytesIO(raw),sheet_name=None,dtype=str,keep_default_na=False,engine='openpyxl')
 rows=pd.DataFrame(result['Rooster'])
 required={'leerling','dag','blok','vak','docent','lokaal','type','groep'}
 if rows.empty or not required.issubset(rows.columns):
  raise ValueError('Roosterregels ontbreken of zijn onvolledig')
 if 'Leerlingen' not in data:raise ValueError('Leerlingen ontbreekt in de invoer')
except Exception as exc:
 st.error(f'Export geblokkeerd: {exc}')
 st.stop()
st.success('Roostercontrole is geslaagd. De bestaande Excel-export kan worden getest.')
st.caption(f'{len(rows)} leerling-lesregels, 0 open puzzelpunten.')
template=st.file_uploader('Upload het bestaande Excel-sjabloon van Joep',type='xlsx',key='joep_export_template')
if template is not None:
 try:
  content,warnings=maak_rooster_excel(rows,data['Leerlingen'],template.getvalue())
  if not isinstance(content,(bytes,bytearray)) or not content:
   raise ValueError('De Excel-export gaf geen geldig bestand terug')
  if warnings:
   st.warning('Exportwaarschuwingen: '+'; '.join(map(str,warnings)))
  st.download_button('Download gecontroleerd conceptrooster (.xlsx)',data=content,
      file_name='JOEP_conceptrooster_voor_roostermaker.xlsx',
      mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
 except Exception as exc:
  st.error(f'Excel-export mislukt: {type(exc).__name__}: {exc}')
