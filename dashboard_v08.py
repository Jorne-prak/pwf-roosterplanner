"""Dashboard 0.8: knoppen verwijzen naar de actuele invoerpagina."""
import streamlit as st
st.markdown('''<style>
.block-container{max-width:1160px;padding-top:2rem}
.pwf-hero{background:linear-gradient(115deg,#123456,#215d80);color:white;padding:2rem;border-radius:18px;margin-bottom:1.6rem}
.pwf-hero h1{color:white;font-size:2rem;margin:.3rem 0}.pwf-hero p{color:#e8f4fa;margin:0}
</style>''',unsafe_allow_html=True)
st.markdown('''<div class="pwf-hero"><strong>Praktijkschool Westfriesland · Stedebroec</strong><h1>PWF Roosterplanner</h1>
<p>Van Excel-invoer naar proefrooster en voorlopige Presentis-export.</p></div>''',unsafe_allow_html=True)
st.info('Versie 0.8 · Testfase met uitsluitend fictieve gegevens. De Presentis-import is nog niet officieel gevalideerd.')
st.subheader('Aan de slag')
c1,c2,c3=st.columns(3)
with c1:
 st.markdown('### 📂 Gegevens invoeren')
 st.write('Upload het centrale Excel-bestand en bekijk de negen tabbladen.')
 if st.button('Naar gegevensinvoer',use_container_width=True,type='primary'):st.switch_page('pages/6_Gegevensinvoer_v08.py')
with c2:
 st.markdown('### ⚙️ Rooster genereren')
 st.write('Bereken een proefrooster met OR-Tools.')
 if st.button('Naar roosterberekening',use_container_width=True):st.switch_page('pages/3_Excel_naar_Presentis_proef.py')
with c3:
 st.markdown('### ✅ Rooster controleren')
 st.write('Controleer de roosterregels en de voorlopige export.')
 if st.button('Naar roostercontrole',use_container_width=True):st.switch_page('pages/5_Presentis_exportcontrole.py')
st.divider()
st.subheader('📥 Exporteren naar Presentis')
st.write('Vertaal fictieve codes en maak een voorlopige CSV-export.')
if st.button('Naar Presentis-codekoppeling'):st.switch_page('pages/4_Presentis_codes_automatisch.py')
