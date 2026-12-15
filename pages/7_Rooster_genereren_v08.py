"""PWF 0.9: volledig en maatwerkrooster, met zachte hoofdvakvoorkeur."""
import io
import sys
import time
from pathlib import Path
import pandas as pd
import streamlit as st
sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'modules'))
from rooster_met_vaste_lessen_v09 import generate_met_vaste_lessen
from maatwerk_v09 import genereer_maatwerk
from stagecapaciteit_v09 import controleer_stagecapaciteit
from lokaalregels_v09 import controleer as controleer_lokalen
from vaste_lesmomenten_v09 import voorbereiden

st.title('PWF Roosterplanner | Rooster genereren')
st.warning('Testversie. Gebruik uitsluitend fictieve gegevens.')
if 'pwf_v08_excel_bytes' not in st.session_state:
    st.info('Upload eerst de centrale Excel bij Gegevens invoeren.')
    st.stop()
try:
    data = pd.read_excel(io.BytesIO(st.session_state['pwf_v08_excel_bytes']), sheet_name=None,
                         dtype=str, keep_default_na=False, engine='openpyxl')
    for col in ('blokken', 'max_groep'):
        data['Vakken'][col] = pd.to_numeric(data['Vakken'][col], errors='raise')
    for name in ('VasteAVO', 'VasteBlokken'):
        if not data[name].empty:
            data[name]['blok'] = pd.to_numeric(data[name]['blok'], errors='raise')
    stage_errors, _ = controleer_stagecapaciteit(data)
    _, local_errors = controleer_lokalen(data)
    _, fixed_errors = voorbereiden(data)
    errors = list(dict.fromkeys(stage_errors + local_errors + fixed_errors))
except Exception as exc:
    st.error(f'Invoerfout: {exc}')
    st.stop()
if errors:
    st.error('Harde invoerregels zijn ongeldig.')
    st.dataframe(pd.DataFrame({'Probleem': errors}), hide_index=True)
    st.stop()
st.success('Harde invoerregels akkoord.')
a, b = st.columns(2)
strict = a.button('Genereer volledig rooster', type='primary', use_container_width=True)
partial = b.button('Genereer maatwerkrooster', use_container_width=True)
if strict or partial:
    for key in ('pwf_v08_resultaat', 'pwf_v09_puzzelpunten', 'pwf_v09_check_data', 'pwf_v09_mode'):
        st.session_state.pop(key, None)
    with st.spinner('Rooster berekenen...'):
        start = time.perf_counter()
        try:
            if strict:
                result, problems = generate_met_vaste_lessen(data, seconds=30)
                puzzles = pd.DataFrame(columns=['Leerling', 'Vak', 'Probleem', 'Mogelijk alternatief', 'Status', 'Prioriteit'])
                check_data = data
            else:
                response = genereer_maatwerk(data, seconds=15, max_pogingen=30)
                if len(response) == 4:
                    result, puzzles, problems, check_data = response
                else:
                    raise ValueError('Maatwerkmodule retourneert geen vier waarden. Controleer maatwerk_v09.py.')
        except Exception as exc:
            result, puzzles, problems, check_data = None, None, [str(exc)], None
        elapsed = time.perf_counter() - start
    if result is None:
        st.error('Geen geldig rooster gevonden.')
        for message in problems: st.write('- ' + str(message))
    else:
        st.session_state['pwf_v08_resultaat'] = result
        st.session_state['pwf_v09_puzzelpunten'] = puzzles
        st.session_state['pwf_v09_check_data'] = check_data
        st.session_state['pwf_v09_mode'] = 'Maatwerk' if partial else 'Volledig'
        st.session_state['pwf_v08_berekeningstijd'] = elapsed
if 'pwf_v08_resultaat' in st.session_state:
    result = st.session_state['pwf_v08_resultaat']
    puzzles = st.session_state['pwf_v09_puzzelpunten']
    st.metric('Roosterregels', len(result))
    st.metric('Open puzzelpunten', len(puzzles))
    if len(puzzles):
        st.warning('Gedeeltelijk rooster: er zijn nog open puzzelpunten.')
        st.dataframe(puzzles, hide_index=True, use_container_width=True)
    else:
        st.success('Geen puzzelpunten geregistreerd.')
    with st.expander('Roosterregels'):
        st.dataframe(result, hide_index=True, use_container_width=True)
