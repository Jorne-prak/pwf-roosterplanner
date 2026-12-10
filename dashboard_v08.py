"""PWF Dashboard v0.8: knoppen op gelijke hoogte."""
import streamlit as st

st.markdown('''<style>
.block-container{max-width:1160px;padding-top:2rem}
.pwf-hero{background:linear-gradient(115deg,#123456,#215d80);color:white;padding:2rem;border-radius:18px;margin-bottom:1.6rem}
.pwf-hero h1{color:white;font-size:2rem;margin:.3rem 0}
.pwf-hero p{color:#e8f4fa;margin:0}
</style>''',unsafe_allow_html=True)
st.markdown('''<div class="pwf-hero"><strong>Praktijkschool Westfriesland · Stedebroec</strong>
<h1>PWF Roosterplanner</h1><p>Van Excel-invoer naar proefrooster en voorlopige Presentis-export.</p></div>''',unsafe_allow_html=True)
st.info('Versie 0.8 · Testfase met uitsluitend fictieve gegevens. De Presentis-import is nog niet officieel gevalideerd.')
st.subheader('Aan de slag')

# Gelijke hoogte voor de drie inhoudsblokken. De knoppen staan telkens ERONDER.
# Daardoor verschuift de middelste knop niet als de tekst minder regels bevat.
cols=st.columns(3,gap='medium')
items=[
 ('📂 Gegevens invoeren','Upload het centrale Excel-bestand en bekijk de negen tabbladen.',
  'Naar gegevensinvoer','pages/6_Gegevensinvoer_v08.py'),
 ('⚙️ Rooster genereren','Bereken een proefrooster met OR-Tools.',
  'Naar roosterberekening','pages/7_Rooster_genereren_v08.py'),
 ('✅ Rooster controleren','Controleer de roosterregels en de voorlopige export.',
  'Naar roostercontrole','pages/5_Presentis_exportcontrole.py'),
]
for idx,(col,item) in enumerate(zip(cols,items)):
    title,description,label,target=item
    with col:
        with st.container(height=150,border=False):
            st.markdown('### '+title)
            st.write(description)
        if st.button(label,key=f'dashboard_action_{idx}',use_container_width=True,
                     type='primary' if idx==0 else 'secondary'):
            st.switch_page(target)

st.divider()
st.subheader('📥 Exporteren naar Presentis')
st.write('Vertaal fictieve codes en maak een voorlopige CSV-export.')
if st.button('Naar Presentis-codekoppeling'):
    st.switch_page('pages/4_Presentis_codes_automatisch.py')
