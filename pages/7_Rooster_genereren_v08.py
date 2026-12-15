import io,sys,time
from pathlib import Path
import pandas as pd
import streamlit as st
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'modules'))
from rooster_met_vaste_lessen_v09 import generate_met_vaste_lessen
from maatwerk_v09 import genereer_maatwerk
from stagecapaciteit_v09 import controleer_stagecapaciteit
from lokaalregels_v09 import controleer as controleer_lokalen
from vaste_lesmomenten_v09 import voorbereiden
st.title('PWF Roosterplanner | Rooster genereren')
st.warning('Testfase. Maatwerkrooster is niet automatisch volledig of goedgekeurd.')
if 'pwf_v08_excel_bytes' not in st.session_state:
 st.info('Upload eerst fictieve Excel-invoer bij Gegevens invoeren.');st.stop()
try:
 data=pd.read_excel(io.BytesIO(st.session_state['pwf_v08_excel_bytes']),sheet_name=None,dtype=str,keep_default_na=False,engine='openpyxl')
 for col in ['blokken','max_groep']:data['Vakken'][col]=pd.to_numeric(data['Vakken'][col],errors='raise')
 for name in ['VasteAVO','VasteBlokken']:
  if not data[name].empty:data[name]['blok']=pd.to_numeric(data[name]['blok'],errors='raise')
 stage_errors,_=controleer_stagecapaciteit(data)
 _,room_errors=controleer_lokalen(data)
 _,fixed_errors=voorbereiden(data)
 errors=list(dict.fromkeys(stage_errors+room_errors+fixed_errors))
except Exception as exc:st.error(f'Invoerfout: {exc}');st.stop()
if errors:
 st.error('Harde invoerregels zijn ongeldig; berekenen geblokkeerd.')
 st.dataframe(pd.DataFrame({'Probleem':errors}),hide_index=True);st.stop()
st.success('Harde invoerregels akkoord.')
a,b=st.columns(2)
strict=a.button('Genereer volledig rooster',type='primary',use_container_width=True)
partial=b.button('Genereer maatwerkrooster',use_container_width=True)
if strict or partial:
 st.session_state.pop('pwf_v08_resultaat',None)
 st.session_state.pop('pwf_v09_puzzelpunten',None)
 with st.spinner('Rooster berekenen...'):
  start=time.perf_counter()
  try:
   if strict:
    result,problems=generate_met_vaste_lessen(data,seconds=30)
    check_data=data
    puzzles=pd.DataFrame(columns=['Leerling','Vak','Probleem','Mogelijk alternatief','Status','Prioriteit'])
   else:result,puzzles,problems,check_data=genereer_maatwerk(data,seconds=15,max_pogingen=30)
  except Exception as exc:result,puzzles,problems=None,None,[str(exc)]
  elapsed=time.perf_counter()-start
 if result is None:
  st.error('Geen geldig rooster gevonden.');st.write(problems)
 else:
  st.session_state['pwf_v08_resultaat']=result
  st.session_state['pwf_v09_puzzelpunten']=puzzles
  st.session_state['pwf_v09_mode']='Maatwerk' if partial else 'Volledig'
  st.session_state['pwf_v09_check_data']=check_data
  st.session_state['pwf_v08_berekeningstijd']=elapsed
if 'pwf_v08_resultaat' in st.session_state:
 r=st.session_state['pwf_v08_resultaat'];p=st.session_state['pwf_v09_puzzelpunten']
 st.metric('Roosterregels',len(r));st.metric('Open puzzelpunten',len(p))
 if len(p):st.warning('Gedeeltelijk rooster: niet alle gewenste vakken zijn geplaatst.');st.dataframe(p,hide_index=True,use_container_width=True)
 else:st.success('Geen open puzzelpunten geregistreerd.')
 with st.expander('Roosterregels'):st.dataframe(r,hide_index=True,use_container_width=True)
