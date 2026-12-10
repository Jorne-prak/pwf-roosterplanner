"""PWF 0.8: exporteer uitsluitend het al berekende en opnieuw gecontroleerde sessierooster."""
from datetime import date
from pathlib import Path
import io
import sys
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "modules"))
from roostercontrole_v06 import audit
from presentis_codes_v07 import build_csv

st.markdown('''<style>
.block-container{max-width:1160px;padding-top:1.7rem}
.pwf-head{background:linear-gradient(110deg,#123456,#215d80);padding:1.65rem 2rem;border-radius:16px;color:white;margin-bottom:1.4rem}
.pwf-head h1{font-size:1.85rem;color:white;margin:0 0 .4rem}
.pwf-head p{color:#e1f2f8;margin:0}
</style>''', unsafe_allow_html=True)
st.markdown('''<div class="pwf-head"><strong>Praktijkschool Westfriesland · Uitvoer</strong>
<h1>Exporteren naar Presentis</h1><p>Gebruik het eerder berekende en gecontroleerde rooster. Geen nieuwe roosterberekening nodig.</p></div>''', unsafe_allow_html=True)
st.warning('Voorlopig CSV-formaat. Niet officieel door Presentis bevestigd. Gebruik uitsluitend fictieve testgegevens.')

if 'pwf_v08_excel_bytes' not in st.session_state:
    st.info('Er is geen centraal Excel-bestand in deze sessie. Ga eerst naar Gegevens invoeren.')
    if st.button('Naar Gegevens invoeren'):
        st.switch_page('pages/6_Gegevensinvoer_v08.py')
    st.stop()
if 'pwf_v08_resultaat' not in st.session_state:
    st.info('Er is nog geen berekend rooster. Ga eerst naar Rooster genereren.')
    if st.button('Naar Rooster genereren'):
        st.switch_page('pages/7_Rooster_genereren_v08.py')
    st.stop()

try:
    frames = pd.read_excel(io.BytesIO(st.session_state['pwf_v08_excel_bytes']),
                           sheet_name=None, dtype=str, keep_default_na=False, engine='openpyxl')
    required = ['Leerlingen','Vakken','Groepsstage','Praktijkgroepen','VasteAVO','VasteBlokken','PresentisCodes']
    missing = [name for name in required if name not in frames]
    if missing:
        raise ValueError('Ontbrekende tabbladen: '+', '.join(missing))
    for field in ('blokken','max_groep'):
        frames['Vakken'][field] = pd.to_numeric(frames['Vakken'][field], errors='raise')
    result = st.session_state['pwf_v08_resultaat']
    if not isinstance(result, pd.DataFrame) or result.empty:
        raise ValueError('Geen geldig rooster in de huidige sessie.')
    problems = audit(result.copy(), frames)
    if not isinstance(problems, pd.DataFrame):
        raise ValueError('De roostercontrole leverde geen geldig resultaat.')
except Exception as exc:
    st.error(f'Exportcontrole kon niet starten: {exc}')
    st.stop()

st.subheader('1. Roostercontrole')
a,b,c=st.columns(3)
a.metric('Leerlingen', result['leerling'].nunique())
b.metric('Roosterregels', len(result))
c.metric('Roosterproblemen', len(problems))
if not problems.empty:
    st.error('Export geblokkeerd: de roostercontrole heeft problemen gevonden.')
    st.dataframe(problems, use_container_width=True, hide_index=True)
    st.download_button('Download foutoverzicht',
                       problems.to_csv(index=False, sep=';').encode('utf-8-sig'),
                       file_name='PWF_roosterproblemen_v08.csv', mime='text/csv')
    st.stop()
st.success('Geen problemen gevonden door de huidige roostercontrole.')

st.subheader('2. Roosterperiode')
start = st.date_input('Startdatum', value=date(2027,9,1), key='pwf_v08_export_start')
end = st.date_input('Einddatum', value=date(2028,7,31), key='pwf_v08_export_end')
if start > end:
    st.error('De einddatum moet op of na de startdatum liggen.')
    st.stop()

st.subheader('3. Presentis-codes controleren')
try:
    csv_bytes, mapping_errors, warnings, exported_count = build_csv(
        result.copy(), frames['Leerlingen'], frames['PresentisCodes'], start, end)
except Exception as exc:
    st.error(f'Codekoppeling kon niet worden gecontroleerd: {exc}')
    st.stop()

if mapping_errors or csv_bytes is None:
    st.error(f'Export geblokkeerd: {len(mapping_errors)} ontbrekende of ongeldige koppelingen.')
    if mapping_errors:
        st.dataframe(pd.DataFrame({'Probleem':mapping_errors}), hide_index=True, use_container_width=True)
    st.info('Pas de fictieve koppeltabel in Excel aan en upload het bestand opnieuw bij Gegevens invoeren.')
    st.stop()

st.success(f'{exported_count} lesregels met fictieve Presentis-codes klaar voor proefexport.')
for warning in warnings:
    st.info(warning)
st.caption('Stage en vaste blokken zonder volledige lesgegevens blijven buiten de CSV. De bestaande stageafspraken in Presentis moeten bij een toekomstige import worden gecontroleerd.')
st.download_button('Download gecontroleerde voorlopige Presentis-CSV',
                   data=csv_bytes,
                   file_name='PWF_Presentis_v08_GECONTROLEERD_PROEF.csv',
                   mime='text/csv', type='primary', use_container_width=True)
