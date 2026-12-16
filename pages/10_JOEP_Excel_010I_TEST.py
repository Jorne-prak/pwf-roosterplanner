"""Independent test page. Does not replace the working legacy Excel export."""
import io
from pathlib import Path
import pandas as pd
import streamlit as st
from modules.joep_export_bridge_v010 import ExportBlokkade, normaliseer_engine_resultaat, maak_joep_excel

st.title('JOEP 0.10I | Excel-export (ontwikkelversie)')
st.info('De bestaande Excel-export blijft beschikbaar. Deze pagina geeft geen rooster vrij zonder onafhankelijke harde-regelcontrole.')
st.warning('De geïntegreerde engine is nog niet end-to-end gevalideerd. De download blijft geblokkeerd totdat de volledige controle is aangesloten.')

# Do not silently read a legacy session result as if it came from the new engine.
result=st.session_state.get('joep_v010_engine_resultaat')
if result is None:
    st.info('Nog geen resultaat van de geïntegreerde JOEP-engine in deze sessie.')
    st.stop()
try:
    rooster,puzzels,status=normaliseer_engine_resultaat(result)
except ExportBlokkade as exc:
    st.error(str(exc));st.stop()
st.metric('Roosterregels',len(rooster))
st.metric('Open puzzelpunten',len(puzzels))
st.dataframe(puzzels,hide_index=True,use_container_width=True)
st.warning('Excel-download geblokkeerd: de onafhankelijke volledige roostercontrole en de sessiekoppeling moeten nog worden aangesloten.')
