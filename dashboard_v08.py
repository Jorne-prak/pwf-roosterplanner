"""Startpagina PWF Roosterplanner 0.8. Geen persoonsgegevens of fictieve live-statistieken."""
import streamlit as st

st.markdown('''<style>
.block-container {max-width: 1160px; padding-top: 2rem; padding-bottom: 3rem;}
.pwf-hero {background:linear-gradient(115deg,#123456,#215d80);color:white;padding:2rem 2.2rem;border-radius:18px;margin-bottom:1.6rem;}
.pwf-eyebrow {font-size:.82rem;letter-spacing:.1em;text-transform:uppercase;color:#bde8f3;font-weight:700;}
.pwf-hero h1 {color:white;font-size:2.1rem;line-height:1.2;margin:.5rem 0;}
.pwf-hero p {color:#e8f4fa;margin:.4rem 0 0;}
.pwf-card {background:rgba(112,149,170,.09);border:1px solid rgba(112,149,170,.26);padding:1.2rem;border-radius:14px;min-height:155px;margin-bottom:.6rem;}
.pwf-card h3 {font-size:1.1rem;margin:0 0 .6rem;}
.pwf-card p {font-size:.93rem;margin:0;}
.pwf-tag {display:inline-block;background:#e4f4eb;color:#14583d;padding:.3rem .65rem;border-radius:50px;font-size:.8rem;font-weight:700;}
@media (prefers-color-scheme: dark) {.pwf-tag{background:#214b3b;color:#c4f1d8;}}
</style>''', unsafe_allow_html=True)

st.markdown('''<div class="pwf-hero"><div class="pwf-eyebrow">Praktijkschool Westfriesland · Stedebroec</div>
<h1>PWF Roosterplanner</h1><p>Van centrale Excel-invoer naar een gecontroleerd proefrooster en een voorlopige Presentis-export.</p></div>''',unsafe_allow_html=True)

st.markdown('**Versie 0.8** &nbsp; · &nbsp; <span class="pwf-tag">Testfase met fictieve gegevens</span>',unsafe_allow_html=True)
st.caption('Dit dashboard toont geen live leerlingaantallen of roosterstatus. Gebruik de afzonderlijke pagina’s om gegevens te controleren en te berekenen.')

st.subheader('Aan de slag')
col1,col2,col3=st.columns(3,gap='medium')
with col1:
    st.markdown('<div class="pwf-card"><h3>📂 1. Gegevens invoeren</h3><p>Upload het centrale Excel-bestand en controleer de tabbladen.</p></div>',unsafe_allow_html=True)
    if st.button('Naar gegevensinvoer',use_container_width=True,type='primary'):
        st.switch_page('pages/1_Centrale_Excel_upload.py')
with col2:
    st.markdown('<div class="pwf-card"><h3>⚙️ 2. Rooster genereren</h3><p>Bereken een proefrooster met de bestaande OR-Tools-engine.</p></div>',unsafe_allow_html=True)
    if st.button('Naar roosterberekening',use_container_width=True):
        st.switch_page('pages/3_Excel_naar_Presentis_proef.py')
with col3:
    st.markdown('<div class="pwf-card"><h3>✅ 3. Rooster controleren</h3><p>Controleer roosterregels en codekoppelingen voordat je exporteert.</p></div>',unsafe_allow_html=True)
    if st.button('Naar roostercontrole',use_container_width=True):
        st.switch_page('pages/5_Presentis_exportcontrole.py')

st.divider()
left,right=st.columns([2,1],gap='large')
with left:
    st.subheader('Export naar Presentis')
    st.write('Maak een CSV met fictieve Presentis-codes. De daadwerkelijke importindeling is nog niet officieel bevestigd.')
    if st.button('📥 Naar Presentis-codekoppeling'):
        st.switch_page('pages/4_Presentis_codes_automatisch.py')
with right:
    st.info('**Belangrijk**\n\nStage wordt momenteel in Presentis beheerd en blijft buiten de voorlopige CSV. Voer nog geen productie-import uit.')

with st.expander('Wat is al ontwikkeld?'):
    st.markdown('''- Centrale Excel-invoer en gegevenscontrole
- OR-Tools-proefrooster voor fictieve leerlingen
- Praktijkgroepen, stagedagen, hoofdvakken en HACCP
- Roostercontrole en voorlopige CSV-export
- Vertaling van interne codes naar fictieve Presentis-codes''')
