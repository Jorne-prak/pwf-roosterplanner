"""JOEP | Rooster genereren via uitsluitend de geintegreerde engine.

Vervangt de oude pagina op de ontwikkelbranch. Geen stille legacy fallback.
"""
import io
import sys
import time
from pathlib import Path
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from modules.engine import generate
from modules.input_contract import validate

st.title('JOEP | Rooster genereren')
st.warning('Ontwikkelversie. Gebruik alleen fictieve gegevens. Export pas na volledige onafhankelijke controle.')

if 'pwf_v08_excel_bytes' not in st.session_state:
    st.info('Upload eerst de centrale Excel bij Gegevens invoeren.')
    st.stop()

try:
    data = pd.read_excel(io.BytesIO(st.session_state['pwf_v08_excel_bytes']),
                         sheet_name=None, dtype=str, keep_default_na=False, engine='openpyxl')
    errors = validate(data)
except Exception as exc:
    st.error(f'Invoer kon niet worden gelezen: {type(exc).__name__}: {exc}')
    st.stop()
if errors:
    st.error('Invoer afgekeurd. Geen rooster berekend.')
    st.dataframe(pd.DataFrame({'Probleem': errors}), hide_index=True)
    st.stop()

st.success('Invoercontract akkoord.')
a, b = st.columns(2)
strict = a.button('Genereer volledig rooster', type='primary', use_container_width=True)
partial = b.button('Genereer maatwerkrooster', use_container_width=True)

if strict or partial:
    # Old results must not be mistaken for a result from the new engine.
    for key in ('pwf_v08_resultaat', 'pwf_v09_puzzelpunten', 'pwf_v09_check_data',
                'pwf_v09_mode', 'pwf_v08_berekeningstijd', 'joep_v010_engine_resultaat',
                'joep_rooster_gecontroleerd', 'joep_export_vrijgegeven'):
        st.session_state.pop(key, None)
    start = time.perf_counter()
    try:
        result, problems = generate(data, seconds=30, maatwerk=bool(partial))
    except Exception as exc:
        result, problems = None, [f'{type(exc).__name__}: {exc}']
    elapsed = time.perf_counter() - start
    if result is None or problems:
        st.error('De geintegreerde engine heeft geen geldig rooster opgeleverd.')
        for message in problems or ['Onbekende berekeningsfout']:
            st.write('- ' + str(message))
    elif not isinstance(result, dict) or not {'Status', 'Rooster', 'Puzzelpunten', 'BronRooster'}.issubset(result):
        st.error('De engine gaf een onverwachte resultaatstructuur terug. Geen rooster vrijgegeven.')
    else:
        rows = pd.DataFrame(result['Rooster'])
        source_rows = pd.DataFrame(result['BronRooster'])
        puzzles = pd.DataFrame(result['Puzzelpunten'])
        status = str(result['Status']).strip()
        if rows.empty or source_rows.empty:
            st.error('Het rooster is leeg. Geen resultaat vrijgegeven.')
        elif (status == 'Volledig' and not puzzles.empty) or (status == 'Gedeeltelijk' and puzzles.empty):
            st.error('Roosterstatus en puzzelpunten zijn tegenstrijdig. Geen resultaat vrijgegeven.')
        elif status not in ('Volledig', 'Gedeeltelijk'):
            st.error('Onbekende roosterstatus. Geen resultaat vrijgegeven.')
        else:
            st.session_state['joep_v010_engine_resultaat'] = result
            st.session_state['pwf_v08_berekeningstijd'] = elapsed
            st.session_state['joep_rooster_gecontroleerd'] = False
            st.session_state['joep_export_vrijgegeven'] = False
            st.success('Conceptrooster berekend; onafhankelijke eindcontrole nog vereist.')

if 'joep_v010_engine_resultaat' in st.session_state:
    result = st.session_state['joep_v010_engine_resultaat']
    roster = pd.DataFrame(result['Rooster'])
    puzzles = pd.DataFrame(result['Puzzelpunten'])
    st.metric('Roosterregels', len(roster))
    st.metric('Open puzzelpunten', len(puzzles))
    st.info('Dit rooster is nog niet vrijgegeven voor de bestaande Excel-export.')
    if not puzzles.empty:
        st.warning('Gedeeltelijk rooster: open puzzelpunten.')
        st.dataframe(puzzles, hide_index=True, use_container_width=True)
    with st.expander('Roosterregels'):
        st.dataframe(roster, hide_index=True, use_container_width=True)
