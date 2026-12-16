"""Standalone Streamlit test page for PWF v0.9 register-driven engine.
Does not replace existing page or bypass validation.
"""
import io
import sys
from pathlib import Path
import pandas as pd
import streamlit as st

MODULES = Path(__file__).resolve().parents[1] / 'modules'
if str(MODULES) not in sys.path:
    sys.path.insert(0, str(MODULES))

st.title('Rooster genereren - regelregister (TEST)')
st.warning('Testpagina op v0.9-opschoning. De bestaande roosterpagina blijft ongewijzigd. Geen definitieve roosters.')
st.write('Deze pagina leest het centrale Excel-bestand, controleert het regelregister en roept uitsluitend na validatie de nieuwe engine aan.')
file = st.file_uploader('Centrale Excel-invoer met Regelregister', type=['xlsx'], key='pwf_regelregister_test')
seconds = st.number_input('Maximale rekentijd (seconden)', min_value=5, max_value=120, value=20, step=5)
if st.button('Controleer en genereer proefrooster', disabled=file is None, type='primary'):
    from regelregister_runtime_v09 import controleer_invoer, RegelregisterFout
    try:
        data = pd.read_excel(io.BytesIO(file.getvalue()), sheet_name=None)
        errors = controleer_invoer(data)
    except (ValueError, KeyError, RegelregisterFout, OSError) as exc:
        st.error(f'Invoer afgekeurd: {exc}')
        st.stop()
    if errors:
        st.error('Geen rooster gegenereerd: er zijn blokkades. De harde regels worden niet overgeslagen.')
        for msg in errors[:40]:
            st.write('- ' + str(msg))
        if len(errors) > 40:
            st.caption(f'Nog {len(errors)-40} blokkades niet getoond.')
        st.stop()
    from rooster_engine_v09_regelregister import generate
    with st.spinner('Proefrooster berekenen...'):
        try:
            result = generate(data, seconds=int(seconds))
        except Exception as exc:
            st.error(f'Enginefout: {type(exc).__name__}: {exc}')
            st.stop()
    if not isinstance(result, tuple) or len(result) != 2:
        st.error('Onverwacht resultaat van de engine. Geen rooster vrijgegeven.')
        st.stop()
    schedule, issues = result
    if issues:
        st.error('Rooster niet vrijgegeven. Problemen:')
        for issue in issues[:40]: st.write('- ' + str(issue))
    elif schedule is None:
        st.warning('Geen rooster gevonden.')
    else:
        st.success('Proefberekening voltooid. Controleer het resultaat voordat je het gebruikt.')
        st.dataframe(schedule, use_container_width=True)
