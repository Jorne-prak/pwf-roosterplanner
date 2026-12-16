"""JOEP 0.12 development page: engine, controls and export status."""
import io
import pandas as pd
import streamlit as st
from modules.joep_v012_bridge import run
from modules.engine import generate
st.title('JOEP 0.12 | Integratiecontrole')
st.warning('Ontwikkelpagina: deze versie geeft nog geen definitieve Excel-export vrij.')
f=st.file_uploader('Gestandaardiseerde JOEP-invoer (.xlsx)',type=['xlsx'])
maatwerk=st.checkbox('Maatwerkmodus',value=False)
if f is not None and st.button('Bereken en controleer'):
    try:
        data=pd.read_excel(io.BytesIO(f.getvalue()),sheet_name=None,dtype=str,keep_default_na=False)
        needs=data.get('Lesbehoefte')
        report=run(data,generate,maatwerk=maatwerk,lesbehoefte=needs)
        st.write('Fase:',report.stage)
        st.write(report.details)
        if not report.export_ready:
            st.error('Geen definitief rooster vrijgegeven. De onafhankelijke schoolcontrole en sjabloonexport zijn nog niet volledig aangesloten.')
    except Exception as exc:
        st.error(f'Invoer- of integratiefout: {type(exc).__name__}: {exc}')
