"""PWF Roosterplanner - schone ontwikkelstart."""
import streamlit as st
st.set_page_config(page_title="PWF Roosterplanner", layout="wide")
nav=st.navigation([
    st.Page("pages/1_Invoer_en_controle.py",title="Invoer en controle",default=True),
    st.Page("pages/2_Engine_test.py",title="Rooster-engine (test)"),
])
nav.run()
