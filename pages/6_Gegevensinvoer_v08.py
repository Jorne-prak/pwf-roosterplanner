"""PWF 0.8: overzichtelijke centrale Excel-invoer, uitsluitend fictieve data."""
import io
import re
import pandas as pd
import streamlit as st

SHEETS = {
    'Leerlingen': ['leerling','leerjaar','stage','vakken','hoofdvak'],
    'Docenten': ['docent','vakken','beschikbaar'],
    'Vakken': ['vak','blokken','max_groep'],
    'VasteBlokken': ['leerling','dag','blok','activiteit'],
    'VasteAVO': ['leerling','dag','blok','vak','docent','lokaal'],
    'Groepsstage': ['leerling','stagegroep','stagedagen'],
    'Praktijkgroepen': ['leerling','vak','praktijkgroep'],
    'Lokalen': ['lokaal','type'],
    'PresentisCodes': ['Type','InterneCode','FictieveNaam','PresentisCode','Toelichting'],
}

st.markdown('''<style>
.block-container{max-width:1160px;padding-top:1.7rem}
.pwf-head{background:linear-gradient(110deg,#123456,#215d80);padding:1.65rem 2rem;border-radius:16px;color:white;margin-bottom:1.4rem}
.pwf-head h1{font-size:1.85rem;color:white;margin:0 0 .4rem}
.pwf-head p{color:#e1f2f8;margin:0}
.pwf-label{font-size:.82rem;letter-spacing:.08em;text-transform:uppercase;color:#537f96;font-weight:700}
</style>''',unsafe_allow_html=True)
st.markdown('''<div class="pwf-head"><div class="pwf-label" style="color:#b8e6f5">PWF Roosterplanner · Gegevensbeheer</div>
<h1>Gegevens invoeren</h1><p>Upload één centraal Excel-bestand. Controleer de structuur voordat je een proefrooster berekent.</p></div>''',unsafe_allow_html=True)

st.warning('Gebruik uitsluitend fictieve leerling- en docentcodes. De testapp is niet ingericht voor echte persoonsgegevens.')
with st.expander('Welke negen tabbladen zijn nodig?',expanded=False):
    descriptions = {
        'Leerlingen':'Leerjaar, stagedagen, vakken en hoofdvak',
        'Docenten':'Vaktoewijzing en beschikbaarheid',
        'Vakken':'Lesduur en maximale groepsgrootte',
        'VasteBlokken':'Niet-verplaatsbare reserveringen',
        'VasteAVO':'AVO, docent en lokaal',
        'Groepsstage':'Groepen en vaste stagedagen',
        'Praktijkgroepen':'Leerlingen en praktijkgroepen',
        'Lokalen':'Beschikbare ruimtes',
        'PresentisCodes':'Fictieve koppelingen naar Presentis-codes',
    }
    st.dataframe(pd.DataFrame([{'Tabblad':k,'Inhoud':v} for k,v in descriptions.items()]),hide_index=True,use_container_width=True)

st.subheader('1. Excel-bestand uploaden')
upload=st.file_uploader('Selecteer het centrale Excel-bestand (.xlsx)',type=['xlsx'],key='pwf_v08_input')
if upload is None:
    if 'pwf_v08_excel_bytes' in st.session_state:
        st.success('Er staat al een gecontroleerd Excel-bestand klaar in deze sessie.')
    else:
        st.info('Upload een Excel-bestand om de negen tabbladen te controleren.')
        st.stop()

try:
    raw=upload.getvalue() if upload is not None else st.session_state['pwf_v08_excel_bytes']
    if len(raw)>5_000_000:raise ValueError('Het Excel-bestand is groter dan 5 MB.')
    book=pd.read_excel(io.BytesIO(raw),sheet_name=None,dtype=str,keep_default_na=False,engine='openpyxl')
except Exception as exc:
    st.error(f'Het bestand kon niet worden gelezen: {exc}')
    st.stop()

st.subheader('2. Gegevens controleren')
missing=[name for name in SHEETS if name not in book]
errors=[];tables={};overview=[]
for name,cols in SHEETS.items():
    if name not in book:
        overview.append({'Tabblad':name,'Status':'Ontbreekt','Rijen':0})
        errors.append(f'Tabblad {name} ontbreekt.')
        continue
    frame=book[name].copy()
    # Preserve exact PresentisCodes capitalization, normalize other sheet headers.
    if name!='PresentisCodes':frame.columns=[str(c).strip().lower() for c in frame.columns]
    absent=[c for c in cols if c not in frame.columns]
    if absent:errors.append(f'{name}: ontbrekende kolommen: {", ".join(absent)}')
    else:tables[name]=frame[cols].fillna('').astype(str).apply(lambda c:c.str.strip())
    overview.append({'Tabblad':name,'Status':'Kolommen ontbreken' if absent else 'Aanwezig','Rijen':len(frame)})

if 'Leerlingen' in tables:
    ids=tables['Leerlingen']['leerling']
    if ids.empty or not ids.str.fullmatch(r'(?:TEST\w+|Leerling\d+)',case=False).all():
        errors.append('Leerlingen: gebruik uitsluitend fictieve codes zoals TEST001.')
    if ids.duplicated().any():errors.append('Leerlingen: dubbele leerlingcodes.')
if 'Docenten' in tables:
    ids=tables['Docenten']['docent']
    if ids.empty or not ids.str.fullmatch(r'(?:DOC\w+|Docent\d+)',case=False).all():
        errors.append('Docenten: gebruik uitsluitend fictieve codes zoals DOC01.')
    if ids.duplicated().any():errors.append('Docenten: dubbele docentcodes.')
if 'PresentisCodes' in tables:
    mapping=tables['PresentisCodes']
    if mapping[['Type','InterneCode','PresentisCode']].eq('').any().any():
        errors.append('PresentisCodes: type of code ontbreekt.')
    if mapping.duplicated(['Type','InterneCode']).any():
        errors.append('PresentisCodes: dubbele interne code binnen hetzelfde type.')
    if mapping.duplicated(['Type','PresentisCode']).any():
        errors.append('PresentisCodes: dubbele Presentis-code binnen hetzelfde type.')

c1,c2,c3=st.columns(3)
c1.metric('Tabbladen aanwezig',f'{len(SHEETS)-len(missing)} / {len(SHEETS)}')
c2.metric('Fictieve leerlingen',len(tables['Leerlingen']) if 'Leerlingen' in tables else 0)
c3.metric('Probleemmeldingen',len(errors))
st.dataframe(pd.DataFrame(overview),hide_index=True,use_container_width=True)
if errors:
    st.session_state.pop('pwf_v08_excel_bytes',None)
    st.session_state.pop('pwf_v08_resultaat',None)
    st.error(f'{len(errors)} aandachtspunt(en). Corrigeer het Excel-bestand en upload opnieuw.')
    for err in errors:st.write('• '+err)
    st.stop()

# Bewaar alleen fictieve testinvoer in het geheugen van deze Streamlit-sessie.
if st.session_state.get('pwf_v08_excel_bytes') != raw:
    st.session_state.pop('pwf_v08_resultaat',None)
st.session_state['pwf_v08_excel_bytes']=raw
st.success('Structuurcontrole akkoord: alle negen tabbladen en verplichte kolommen zijn aanwezig.')
st.caption('Dit is een eerste controle. De bestaande uitgebreide gegevenscontrole en roostercontrole blijven noodzakelijk.')
st.subheader('3. Ingelezen gegevens bekijken')
selected=st.selectbox('Kies een tabblad',list(SHEETS))
st.dataframe(tables[selected],hide_index=True,use_container_width=True)
st.info('Het bestand is tijdelijk bewaard in deze browsersessie. Ga naar Rooster genereren zonder opnieuw te uploaden.')
if st.button('Verder naar Rooster genereren',type='primary'):
    st.switch_page('pages/7_Rooster_genereren_v08.py')
