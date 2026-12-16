import io
import pandas as pd
import streamlit as st
from modules.input_contract import validate,demand_total
st.title('PWF Roosterplanner | Gestandaardiseerde invoer')
st.info('Gebruik alleen het afgesproken Excel-formaat. Geen automatische vertaling van vakafkortingen.')
f=st.file_uploader('Upload invoerbestand (.xlsx)',type='xlsx')
if f:
    try:
        data=pd.read_excel(io.BytesIO(f.getvalue()),sheet_name=None,dtype=str,keep_default_na=False,engine='openpyxl')
        issues=validate(data)
    except Exception as exc:
        st.error(f'Invoer kon niet worden gelezen: {exc}');st.stop()
    if issues:
        st.error('Invoer afgekeurd');st.write(issues)
    else:
        st.success('Invoercontract geldig; roosterberekening nog in ontwikkeling')
        st.metric('Lesblokken gevraagd',demand_total(data))
