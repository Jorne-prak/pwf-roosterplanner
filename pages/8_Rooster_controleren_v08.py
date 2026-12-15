"""PWF 0.9: controle van bestaand sessierooster, zonder herberekening."""
from pathlib import Path
import io
import sys
import pandas as pd
import streamlit as st
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'modules'))
from roostercontrole_v06 import audit
from roostercontrole_uitgebreid_v09 import audit_extra

st.title('PWF Roosterplanner | Rooster controleren')
st.caption('Versie 0.9 - klas-3-AVO, groepsstage, lokalen en vaste lesmomenten')
st.warning('Alleen fictieve gegevens. De controle is nog geen goedkeuring voor gebruik in Presentis.')
if 'pwf_v08_excel_bytes' not in st.session_state or 'pwf_v08_resultaat' not in st.session_state:
    st.info('Upload eerst Excel en genereer een rooster.')
    st.stop()
try:
    data=pd.read_excel(io.BytesIO(st.session_state['pwf_v08_excel_bytes']),sheet_name=None,dtype=str,keep_default_na=False,engine='openpyxl')
    for field in ('blokken','max_groep'):data['Vakken'][field]=pd.to_numeric(data['Vakken'][field],errors='raise')
    result=st.session_state['pwf_v08_resultaat']
    check_data=st.session_state.get('pwf_v09_check_data',data)
    old=audit(result.copy(),check_data)
    extra=audit_extra(result.copy(),check_data)
    problems=pd.concat([old,extra],ignore_index=True).drop_duplicates().reset_index(drop=True)
except Exception as exc:
    st.error(f'Roostercontrole mislukt: {exc}')
    st.stop()

c1,c2,c3=st.columns(3)
c1.metric('Leerlingen',result['leerling'].nunique())
c2.metric('Roosterregels',len(result))
c3.metric('Probleemmeldingen',len(problems))
puzzles=st.session_state.get('pwf_v09_puzzelpunten',pd.DataFrame())
if len(puzzles):
    st.warning(f'{len(puzzles)} open puzzelpunten. Dit rooster is onvolledig.')
    st.dataframe(puzzles,hide_index=True,use_container_width=True)
if problems.empty:
    st.success('Geen problemen gevonden in de uitgevoerde roostercontroles.')
else:
    st.error(f'{len(problems)} probleemmelding(en) gevonden.')
    st.dataframe(problems.groupby('Controle',as_index=False).size().rename(columns={'size':'Aantal'}),hide_index=True,use_container_width=True)
    choice=st.selectbox('Filter problemen',['Alle']+sorted(problems['Controle'].astype(str).unique().tolist()))
    shown=problems if choice=='Alle' else problems[problems['Controle'].eq(choice)]
    st.dataframe(shown,hide_index=True,use_container_width=True)
    st.download_button('Download foutoverzicht',problems.to_csv(index=False,sep=';').encode('utf-8-sig'),'PWF_roosterfouten_v09.csv',mime='text/csv')
st.info('De voorlopige exportpagina voert nog de bestaande controle uit. Deze nieuwe regels moeten ook aan de exportblokkering worden gekoppeld voordat de export volledig is afgedekt.')
