"""PWF Roosterplanner 0.9 - 14-bladige invoer en vaste lesmomenten."""
import io
import sys
import time
from pathlib import Path
import pandas as pd
import streamlit as st

sys.path.insert(0,str(Path(__file__).resolve().parent.parent / 'modules'))
from rooster_met_vaste_lessen_v09 import generate_met_vaste_lessen
from stagecapaciteit_v09 import controleer_stagecapaciteit
from vaste_lesmomenten_v09 import voorbereiden
from lokaalregels_v09 import controleer as controleer_lokalen

st.title('PWF Roosterplanner | Rooster genereren')
st.caption('Versie 0.9 - vaste lesmomenten, gezamenlijke AVO, groepsstage en harde lokaalregels')
st.warning('Testfase: gebruik alleen fictieve gegevens.')
if 'pwf_v08_excel_bytes' not in st.session_state:
    st.info('Upload eerst het centrale Excel-bestand bij Gegevens invoeren.')
    if st.button('Naar Gegevens invoeren'):
        st.switch_page('pages/6_Gegevensinvoer_v08.py')
    st.stop()

try:
    book=pd.read_excel(io.BytesIO(st.session_state['pwf_v08_excel_bytes']),sheet_name=None,
                       dtype=str,keep_default_na=False,engine='openpyxl')
    needed=['Leerlingen','Docenten','Vakken','VasteBlokken','VasteAVO','Groepsstage',
            'Praktijkgroepen','Lokalen','Klassen','Stagecapaciteit','Lokaalregels','VasteLesmomenten']
    missing=[name for name in needed if name not in book]
    if missing:raise ValueError('Ontbrekende tabbladen: '+', '.join(missing))
    data={name:book[name].copy() for name in needed}
    for col in ['blokken','max_groep']:
        data['Vakken'][col]=pd.to_numeric(data['Vakken'][col],errors='raise')
    for name in ['VasteAVO','VasteBlokken']:
        if not data[name].empty:data[name]['blok']=pd.to_numeric(data[name]['blok'],errors='raise')
except Exception as exc:
    st.error(f'Excel kon niet worden voorbereid: {exc}')
    st.stop()

st.subheader('1. Invoer')
c1,c2,c3=st.columns(3)
c1.metric('Leerlingen',len(data['Leerlingen']))
c2.metric('Klassen met vaste momenten',data['VasteLesmomenten']['klas'].nunique())
c3.metric('Vaste lesregels',len(data['VasteLesmomenten']))
st.dataframe(data['VasteLesmomenten'],hide_index=True,use_container_width=True)

st.subheader('2. Harde regels controleren')
stage_errors,stage_summary=controleer_stagecapaciteit(data)
allowed,local_errors=controleer_lokalen(data)
prepared,fixed_errors=voorbereiden(data)
errors=list(dict.fromkeys(stage_errors+local_errors+fixed_errors))
if errors:
    st.error(f'{len(errors)} probleemmelding(en). Roosterberekening is geblokkeerd.')
    st.dataframe(pd.DataFrame({'Probleem':errors}),hide_index=True,use_container_width=True)
else:
    st.success('Stagecapaciteit, lokalen en vaste lesmomenten zijn geldig.')
with st.expander('Stagecapaciteit bekijken'):
    st.dataframe(pd.DataFrame(stage_summary),hide_index=True,use_container_width=True)

st.subheader('3. Rooster genereren')
if st.button('Genereer rooster',type='primary',disabled=bool(errors)):
    st.session_state.pop('pwf_v08_resultaat',None)
    with st.spinner('OR-Tools berekent het rooster...'):
        start=time.perf_counter()
        try:
            result,problems=generate_met_vaste_lessen(data,seconds=30)
        except Exception as exc:
            result,problems=None,[str(exc)]
        elapsed=time.perf_counter()-start
    if problems or result is None:
        st.error('Geen passend rooster gevonden.')
        for msg in problems or ['Geen rooster ontvangen.']:st.write('- '+str(msg))
    else:
        st.session_state['pwf_v08_resultaat']=result
        st.session_state['pwf_v08_berekeningstijd']=elapsed
        st.success('Proefrooster berekend, inclusief vaste lesmomenten.')

if 'pwf_v08_resultaat' in st.session_state:
    result=st.session_state['pwf_v08_resultaat']
    st.subheader('4. Resultaat')
    a,b,c=st.columns(3)
    a.metric('Berekeningstijd',f"{st.session_state.get('pwf_v08_berekeningstijd',0):.2f} s")
    b.metric('Leerlingen',result['leerling'].nunique())
    c.metric('Roosterregels',len(result))
    selected=st.selectbox('Kies leerling',sorted(result['leerling'].astype(str).unique()),key='v09_fixed_student')
    sub=result[result['leerling'].astype(str).eq(selected)].copy()
    sub['omschrijving']=sub['vak'].astype(str)+' ('+sub['type'].astype(str)+')'
    grid=sub.pivot_table(index='blok',columns='dag',values='omschrijving',aggfunc=lambda x:' / '.join(x),observed=True)
    st.dataframe(grid.reindex(index=[1,2,3],columns=['Ma','Di','Wo','Do','Vr']).astype('object').fillna(''),use_container_width=True)
    with st.expander('Alle roosterregels'):
        st.dataframe(result,use_container_width=True,hide_index=True)
    st.info('Controleer daarna het rooster via Rooster controleren.')
