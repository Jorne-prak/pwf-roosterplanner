"""PWF Roosterplanner 0.8: controleer het rooster uit dezelfde Streamlit-sessie."""
from pathlib import Path
import io
import sys

import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "modules"))
from roostercontrole_v06 import audit

st.markdown('''<style>
.block-container{max-width:1160px;padding-top:1.7rem}
.pwf-head{background:linear-gradient(110deg,#123456,#215d80);padding:1.65rem 2rem;border-radius:16px;color:white;margin-bottom:1.4rem}
.pwf-head h1{font-size:1.85rem;color:white;margin:0 0 .4rem}
.pwf-head p{color:#e1f2f8;margin:0}
</style>''', unsafe_allow_html=True)
st.markdown('''<div class="pwf-head"><strong>Praktijkschool Westfriesland · Kwaliteitscontrole</strong>
<h1>Rooster controleren</h1><p>Controleer het bestaande proefrooster zonder opnieuw te berekenen.</p></div>''', unsafe_allow_html=True)
st.warning('Testfase met fictieve gegevens. Een groene controle is geen garantie dat het rooster geschikt is voor Presentis.')

if 'pwf_v08_excel_bytes' not in st.session_state:
    st.info('Er is nog geen centraal Excel-bestand geladen. Ga eerst naar Gegevens invoeren.')
    if st.button('Naar Gegevens invoeren'):
        st.switch_page('pages/6_Gegevensinvoer_v08.py')
    st.stop()
if 'pwf_v08_resultaat' not in st.session_state:
    st.info('Er is nog geen rooster berekend in deze sessie. Ga eerst naar Rooster genereren.')
    if st.button('Naar Rooster genereren'):
        st.switch_page('pages/7_Rooster_genereren_v08.py')
    st.stop()

try:
    raw = st.session_state['pwf_v08_excel_bytes']
    data = pd.read_excel(io.BytesIO(raw), sheet_name=None, dtype=str,
                         keep_default_na=False, engine='openpyxl')
    required = ['Leerlingen','Vakken','Groepsstage','Praktijkgroepen','VasteAVO','VasteBlokken']
    missing = [x for x in required if x not in data]
    if missing:
        raise ValueError('Ontbrekende tabbladen: '+', '.join(missing))
    for field in ('blokken','max_groep'):
        data['Vakken'][field] = pd.to_numeric(data['Vakken'][field], errors='raise')
    roster = st.session_state['pwf_v08_resultaat']
    if not isinstance(roster, pd.DataFrame) or roster.empty:
        raise ValueError('Geen geldig berekend rooster in het sessiegeheugen.')
    # Audit returns an independent report; do not modify the stored schedule.
    findings = audit(roster.copy(), data)
    if not isinstance(findings, pd.DataFrame):
        raise ValueError('De roostercontrole gaf geen geldig controleoverzicht terug.')
except Exception as exc:
    st.error(f'Roostercontrole kon niet worden uitgevoerd: {exc}')
    st.stop()

st.subheader('1. Controleoverzicht')
all_count = len(findings)
student_count = roster['leerling'].nunique()
col1,col2,col3 = st.columns(3)
col1.metric('Leerlingen in rooster', student_count)
col2.metric('Roosterregels', len(roster))
col3.metric('Probleemmeldingen', all_count)

if findings.empty:
    st.success('Geen problemen gevonden in de uitgevoerde roostercontroles.')
    st.caption('De controle blijft voorlopig: Presentis-import en schoolspecifieke regels zijn niet volledig gevalideerd.')
else:
    st.error(f'{all_count} probleemmelding(en) gevonden. Controleer deze voordat je een export gebruikt.')
    st.subheader('2. Problemen per onderdeel')
    counts = findings['Controle'].astype(str).value_counts().rename_axis('Controle').reset_index(name='Aantal')
    st.dataframe(counts, use_container_width=True, hide_index=True)
    choices = ['Alle controles'] + sorted(findings['Controle'].astype(str).unique().tolist())
    selected = st.selectbox('Filter probleemmeldingen', choices)
    visible = findings if selected == 'Alle controles' else findings[findings['Controle'].astype(str).eq(selected)]
    st.dataframe(visible, use_container_width=True, hide_index=True)
    st.download_button('Download foutoverzicht (CSV)',
                       data=findings.to_csv(index=False, sep=';').encode('utf-8-sig'),
                       file_name='PWF_roosterfouten_v08.csv', mime='text/csv')

st.subheader('3. Volgende stap')
st.info('Bij fouten: pas het Excel-bestand aan bij Gegevens invoeren en genereer daarna een nieuw rooster. Een wijziging in Excel verandert een bestaand rooster niet automatisch.')
if st.button('Terug naar Rooster genereren'):
    st.switch_page('pages/7_Rooster_genereren_v08.py')
