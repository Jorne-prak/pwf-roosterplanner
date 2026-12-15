"""PWF 0.9: centrale Excel-upload met 14 tabbladen en sessiehergebruik."""
import io
import pandas as pd
import streamlit as st

st.title('PWF Roosterplanner | Gegevens invoeren')
st.caption('Versie 0.9 - centraal Excel-bestand met 14 tabbladen')
st.warning('Uitsluitend fictieve gegevens gebruiken.')
required=['Leerlingen','Docenten','Vakken','VasteBlokken','VasteAVO','Groepsstage',
          'Praktijkgroepen','Lokalen','PresentisCodes','Klassen','Stagecapaciteit',
          'Roosterregels','Lokaalregels','VasteLesmomenten']
upload=st.file_uploader('Upload het centrale Excel-bestand (.xlsx)',type=['xlsx'])
if upload is None and 'pwf_v08_excel_bytes' not in st.session_state:
    st.info('Upload het fictieve testbestand met 14 tabbladen.')
    st.stop()
raw=upload.getvalue() if upload is not None else st.session_state['pwf_v08_excel_bytes']
try:
    if len(raw)>5_000_000:raise ValueError('Excel-bestand groter dan 5 MB.')
    data=pd.read_excel(io.BytesIO(raw),sheet_name=None,dtype=str,keep_default_na=False,engine='openpyxl')
    missing=[name for name in required if name not in data]
    if missing:raise ValueError('Ontbrekende tabbladen: '+', '.join(missing))
    fixed=['klas','vak','dag','startblok','aantal_blokken','docent','lokaal']
    if any(col not in data['VasteLesmomenten'] for col in fixed):
        raise ValueError('VasteLesmomenten mist verplichte kolommen.')
    if 'klas' not in data['Leerlingen']:
        raise ValueError('Leerlingen mist kolom klas.')
except Exception as exc:
    st.error(f'Excel-invoer ongeldig: {exc}')
    st.stop()

if st.session_state.get('pwf_v08_excel_bytes')!=raw:
    st.session_state.pop('pwf_v08_resultaat',None)
st.session_state['pwf_v08_excel_bytes']=raw
st.success('Alle 14 tabbladen ingelezen. De roosterregels worden vóór berekenen gecontroleerd.')
a,b=st.columns(2)
a.metric('Leerlingen',len(data['Leerlingen']))
b.metric('Vaste lesmomenten',len(data['VasteLesmomenten']))
selected=st.selectbox('Bekijk een tabblad',required)
st.dataframe(data[selected],hide_index=True,use_container_width=True)
if st.button('Verder naar Rooster genereren',type='primary'):
    st.switch_page('pages/7_Rooster_genereren_v08.py')
