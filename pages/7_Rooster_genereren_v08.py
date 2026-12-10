"""PWF 0.8: professionele roosterberekening vanuit een eerder ingelezen Excel."""
from pathlib import Path
import io
import sys
import time
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "modules"))
from rooster_engine_v06 import generate

st.markdown('''<style>
.block-container{max-width:1160px;padding-top:1.7rem}
.pwf-head{background:linear-gradient(110deg,#123456,#215d80);padding:1.65rem 2rem;border-radius:16px;color:white;margin-bottom:1.4rem}
.pwf-head h1{font-size:1.85rem;color:white;margin:0 0 .4rem}
.pwf-head p{color:#e1f2f8;margin:0}
</style>''',unsafe_allow_html=True)
st.markdown('''<div class="pwf-head"><strong>Praktijkschool Westfriesland · Roosterberekening</strong>
<h1>Rooster genereren</h1><p>Gebruik de eerder gecontroleerde Excel-invoer en bekijk het berekende proefrooster.</p></div>''',unsafe_allow_html=True)
st.warning('Testfase: gebruik uitsluitend fictieve leerlinggegevens. Een berekend rooster is nog niet automatisch geschikt voor Presentis.')

if 'pwf_v08_excel_bytes' not in st.session_state:
    st.info('Er is nog geen Excel-bestand geladen. Ga eerst naar Gegevens invoeren.')
    if st.button('Naar Gegevens invoeren'):
        st.switch_page('pages/6_Gegevensinvoer_v08.py')
    st.stop()

try:
    frames=pd.read_excel(io.BytesIO(st.session_state['pwf_v08_excel_bytes']),sheet_name=None,
                         dtype=str,keep_default_na=False,engine='openpyxl')
    needed=['Leerlingen','Docenten','Vakken','VasteBlokken','VasteAVO','Groepsstage','Praktijkgroepen','Lokalen']
    missing=[name for name in needed if name not in frames]
    if missing:raise ValueError('Ontbrekende tabbladen: '+', '.join(missing))
    data={name:frames[name].copy() for name in needed}
    for col in ('blokken','max_groep'):
        data['Vakken'][col]=pd.to_numeric(data['Vakken'][col],errors='raise')
    for name in ('VasteAVO','VasteBlokken'):
        if not data[name].empty:
            data[name]['blok']=pd.to_numeric(data[name]['blok'],errors='raise')
except Exception as exc:
    st.error(f'Het opgeslagen Excel-bestand kon niet worden verwerkt: {exc}')
    st.stop()

st.subheader('1. Invoer klaarzetten')
c1,c2,c3=st.columns(3)
c1.metric('Leerlingen in Excel',len(data['Leerlingen']))
c2.metric('Docenten',len(data['Docenten']))
c3.metric('Praktijkgroepen',data['Praktijkgroepen']['praktijkgroep'].nunique())
st.caption('Het Excel-bestand is afkomstig van Gegevens invoeren. Je hoeft het niet opnieuw te uploaden.')

st.subheader('2. Rooster berekenen')
if st.button('Genereer rooster',type='primary',use_container_width=True):
    st.session_state.pop('pwf_v08_resultaat',None)
    with st.spinner('OR-Tools berekent het rooster. Dit kan even duren...'):
        start=time.perf_counter()
        try:
            result,problems=generate(data,seconds=30)
        except Exception as exc:
            result,problems=None,[f'Berekening mislukt: {exc}']
        elapsed=time.perf_counter()-start
    if problems or result is None:
        st.error('Er kon geen geldig proefrooster worden berekend.')
        for msg in (problems or ['Geen resultaat ontvangen.']):st.write('• '+str(msg))
    else:
        st.session_state['pwf_v08_resultaat']=result
        st.session_state['pwf_v08_berekeningstijd']=elapsed
        st.success('Proefrooster berekend. Controleer het resultaat voordat je exporteert.')

if 'pwf_v08_resultaat' in st.session_state:
    result=st.session_state['pwf_v08_resultaat']
    st.subheader('3. Resultaat')
    a,b,c=st.columns(3)
    a.metric('Berekeningstijd',f"{st.session_state.get('pwf_v08_berekeningstijd',0):.2f} s")
    b.metric('Leerlingen ingeroosterd',f"{result['leerling'].nunique()} / {len(data['Leerlingen'])}")
    c.metric('Roosterregels',len(result))
    selected=st.selectbox('Bekijk leerlingrooster',sorted(result['leerling'].astype(str).unique()),key='pwf_v08_leerling')
    subset=result[result['leerling'].astype(str).eq(selected)].copy()
    subset['omschrijving']=subset.apply(lambda r:str(r['vak']) + (' ['+str(r['groep'])+']' if str(r['groep']) else '') + ' ('+str(r['type'])+')',axis=1)
    grid=subset.pivot_table(index='blok',columns='dag',values='omschrijving',aggfunc=lambda x:' / '.join(x),observed=True)
    st.dataframe(grid.reindex(index=[1,2,3],columns=['Ma','Di','Wo','Do','Vr']).astype('object').fillna(''),use_container_width=True)
    with st.expander('Alle roosterregels bekijken'):
        st.dataframe(result,use_container_width=True,hide_index=True)
    st.info('Ga via het menu naar Rooster controleren voor de uitgebreide controles. De voorlopige Presentis-export staat op een aparte pagina.')
