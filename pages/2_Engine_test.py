import io
import pandas as pd
import streamlit as st
from modules.engine import generate
st.title('PWF Roosterplanner | Geintegreerde engine (test)')
st.warning('Nog geen productie-engine. Harde regels worden niet overgeslagen.')
f=st.file_uploader('Gestandaardiseerde invoer',type='xlsx')
if f and st.button('Controleer roosterbaarheid'):
    try:
        data=pd.read_excel(io.BytesIO(f.getvalue()),sheet_name=None,dtype=str,keep_default_na=False,engine='openpyxl')
        result,issues=generate(data)
        if issues:st.error('Nog geen rooster vrijgegeven');st.write(issues)
        else:st.dataframe(result)
    except Exception as exc:st.error(f'Fout: {exc}')
