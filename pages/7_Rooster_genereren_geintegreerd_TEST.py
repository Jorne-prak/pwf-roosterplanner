"""Parallel test page. Never replaces the existing generator."""
import io,sys
from pathlib import Path
import pandas as pd
import streamlit as st
module_path=str(Path(__file__).resolve().parent.parent/'modules')
if module_path not in sys.path:sys.path.insert(0,module_path)
from pwf_regelcontrole_v09 import validate
from pwf_vakkeuzes_v09 import lees_vakbehoefte,InvoerFout
from pwf_rooster_engine_v09 import generate
from pwf_notities_v09 import extract_notes
from pwf_vakcode_audit_v09 import audit_codes
st.title('Geïntegreerde rooster-engine 0.9 | TEST')
st.warning('Experimentele testpagina. Geen rooster vrijgegeven zonder volledige harde-regelcontrole.')
file=st.file_uploader('Centrale Excel-invoer met regelregister en vakkeuzes',type=['xlsx'],key='pwf_integrated_v09')
seconds=st.number_input('Rekentijd (seconden)',5,120,30,5)
if file:
 try:
  data=pd.read_excel(io.BytesIO(file.getvalue()),sheet_name=None,dtype=str,keep_default_na=False,engine='openpyxl')
  notes,note_warnings=extract_notes(data)
  if len(notes):
   st.info(f'{len(notes)} notities voor de menselijke roostermaker. Deze sturen OR-Tools niet aan.')
   with st.expander('Notities bekijken'):
    st.dataframe(notes,hide_index=True,use_container_width=True)
  for msg in note_warnings:st.warning(msg)
  audit,total=audit_codes(data)
  st.subheader('Vakcodecontrole')
  st.metric('Oorspronkelijke vakvermeldingen',total)
  st.dataframe(audit,hide_index=True,use_container_width=True)
  unresolved=audit[~audit['Status'].eq('Bevestigd in Excel')]
  if len(unresolved):
   st.warning(f'{len(unresolved)} broncodes moeten nog worden verwerkt of beoordeeld. Er wordt geen rooster vrijgegeven.')
   st.download_button('Download vakcodecontrole (CSV)',audit.to_csv(index=False,sep=';').encode('utf-8-sig'),
                      'PWF_vakcodecontrole.csv',mime='text/csv')
   st.stop()
  people,needs=lees_vakbehoefte(data)
  st.metric('Leerlingen',len(people));st.metric('Lesblokverzoeken',sum(needs.values()))
  if 'OorspronkelijkeVakkeuzes' in data and sum(needs.values())!=528:
   st.warning('Dit bestand bevat niet precies 528 keuzes. Controleer of het dezelfde bronlijst is.')
  issues=validate(data)
  if issues:
   st.error(f'{len(issues)} invoerblokkades. Er wordt geen rooster gegenereerd.')
   st.dataframe(pd.DataFrame({'Blokkade':issues}),hide_index=True,use_container_width=True)
  elif st.button('Bereken geïntegreerd proefrooster',type='primary'):
   result,problems=generate(data,int(seconds))
   if problems:
    st.error('Geen rooster vrijgegeven: '+ '; '.join(problems[:5]))
   elif result is not None:
    st.success('Isolatieproef geslaagd; niet automatisch een volledig schoolrooster.')
    st.dataframe(result,use_container_width=True,hide_index=True)
 except (ValueError,KeyError,InvoerFout) as exc:st.error(f'Invoer afgekeurd: {exc}')
