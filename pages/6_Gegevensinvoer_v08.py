"""PWF 0.9 stap 6: keuzelijst-import naast bestaande 14-bladen-invoer."""
import io,sys
from pathlib import Path
import pandas as pd
import streamlit as st
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'modules'))
from keuzelijst_import_v09 import read_keuzelijst,choice_inventory,convert,to_excel,norm

st.title('PWF Roosterplanner | Gegevens invoeren')
st.caption('Keuzelijst-import (proef) of bestaande centrale Excel-invoer')
st.warning('Gebruik uitsluitend gepseudonimiseerde testgegevens. Keuzelijstnamen worden niet overgenomen.')
mode=st.radio('Invoermethode',['Centrale Excel (14 tabbladen)','Keuzelijst + roosterinstellingen'],horizontal=True)
if mode.startswith('Centrale'):
    upload=st.file_uploader('Centrale Excel met 14 tabbladen',type='xlsx',key='pwf_central14')
    if upload:
        raw=upload.getvalue()
        try:
            data=pd.read_excel(io.BytesIO(raw),sheet_name=None,dtype=str,keep_default_na=False,engine='openpyxl')
            needed=['Leerlingen','Docenten','Vakken','VasteBlokken','VasteAVO','Groepsstage','Praktijkgroepen','Lokalen','PresentisCodes','Klassen','Stagecapaciteit','Roosterregels','Lokaalregels','VasteLesmomenten']
            missing=[x for x in needed if x not in data]
            if missing:raise ValueError('Ontbrekende tabbladen: '+', '.join(missing))
            if st.session_state.get('pwf_v08_excel_bytes')!=raw:
                for key in ['pwf_v08_resultaat','pwf_v09_puzzelpunten','pwf_v09_check_data','pwf_v09_mode']:st.session_state.pop(key,None)
            st.session_state['pwf_v08_excel_bytes']=raw
            st.success('Centrale invoer beschikbaar voor roosterberekening.')
            if st.button('Verder naar Rooster genereren',type='primary'):st.switch_page('pages/7_Rooster_genereren_v08.py')
        except Exception as exc:st.error(str(exc))
    st.stop()

choice=st.file_uploader('1. Keuzelijst (gepseudonimiseerd)',type='xlsx',key='pwf_keuzelijst')
settings=st.file_uploader('2. Roosterinstellingen (bestaande 14-tabbladen-Excel)',type='xlsx',key='pwf_settings')
st.caption('Docenten, lokalen, groepsstage, vaste lessen en capaciteit blijven in de instellingen. De keuzelijst alleen is daarvoor niet voldoende.')
if not choice or not settings:st.stop()
try:
    frame=read_keuzelijst(choice.getvalue())
    base=pd.read_excel(io.BytesIO(settings.getvalue()),sheet_name=None,dtype=str,keep_default_na=False,engine='openpyxl')
    inv=choice_inventory(frame)
    available=set(base['Vakken']['vak'].astype(str))
except Exception as exc:st.error(f'Bestanden kunnen niet worden gelezen: {exc}');st.stop()
st.subheader('3. Vakken koppelen')
st.info('Koppel iedere keuzelijstterm expliciet. Lege koppelingen worden als puzzelpunt geregistreerd. Dubbele vermeldingen worden niet stilzwijgend als extra lessen ingepland.')
inv['Interne vakcode']=inv['Keuzelijstvak'].map(lambda x:next((v for v in available if norm(v)==x),''))
options=['']+sorted(available)
inv['Interne vakcode']=inv['Interne vakcode'].where(inv['Interne vakcode'].isin(options),'')
editor=st.data_editor(inv,hide_index=True,use_container_width=True,num_rows='fixed',disabled=['Keuzelijstvak','Aantal vermeldingen','Status'],column_config={'Interne vakcode':st.column_config.SelectboxColumn('Interne vakcode',options=options,required=False)},key='pwf_mapping_editor')
mapping={norm(r['Keuzelijstvak']):str(r['Interne vakcode']).strip() for _,r in editor.iterrows()}
try:
    sheets,issues,overview=convert(frame,base,mapping)
except Exception as exc:st.error(f'Omzetten mislukt: {exc}');st.stop()
a,b,c=st.columns(3)
a.metric('Leerlingen',overview['leerlingen']);b.metric('Keuzelijstvakken',overview['unieke_keuzes']);c.metric('Aandachtspunten',overview['aandachtspunten'])
if len(issues):
    st.warning('Nog niet geschikt voor roosterberekening. Los de openstaande koppelingen en instellingen eerst op.')
    st.dataframe(issues,hide_index=True,use_container_width=True)
else:st.success('Alle importcontroles akkoord. Gegevens kunnen worden gebruikt.')
converted=to_excel(sheets,issues)
st.download_button('Download omgezette Excel met Importcontrole',converted,'PWF_Keuzelijst_omgezet_CONTROLE.xlsx',mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
if not issues.empty:st.stop()
if st.button('Gebruik deze invoer voor roosterberekening',type='primary'):
    for key in ['pwf_v08_resultaat','pwf_v09_puzzelpunten','pwf_v09_check_data','pwf_v09_mode']:st.session_state.pop(key,None)
    st.session_state['pwf_v08_excel_bytes']=converted
    st.switch_page('pages/7_Rooster_genereren_v08.py')
