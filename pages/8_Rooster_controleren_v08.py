"""JOEP control page for the integrated engine. No silent legacy fallback."""
import io
import sys
from pathlib import Path
import pandas as pd
import streamlit as st
sys.path.insert(0,str(Path(__file__).resolve().parent.parent/'modules'))
from roostercontrole_uitgebreid_v09 import audit_extra

st.title('JOEP | Rooster controleren')
st.session_state['joep_rooster_gecontroleerd']=False
st.session_state['joep_export_vrijgegeven']=False
result=st.session_state.get('joep_v010_engine_resultaat')
raw=st.session_state.get('pwf_v08_excel_bytes')
if not isinstance(result,dict) or raw is None:
 st.info('Upload eerst de centrale Excel en genereer een rooster met de nieuwe engine.')
 st.stop()
try:
 data=pd.read_excel(io.BytesIO(raw),sheet_name=None,dtype=str,keep_default_na=False,engine='openpyxl')
 roster=pd.DataFrame(result.get('Rooster',[]))
 required={'leerling','klas','dag','blok','vak','docent','lokaal','type','groep','verzoek'}
 if roster.empty or not required.issubset(roster.columns):
  raise ValueError('Nieuwe roosteruitvoer is leeg of mist verplichte velden')
 # Independently compare the declared hoofdvak with actual scheduled blocks.
 from collections import Counter
 head_errors=[]
 counts=Counter((str(r['leerling']).strip(),str(r['vak']).strip())
                for r in roster.to_dict('records'))
 for pupil in data['Leerlingen'].to_dict('records'):
  sid=str(pupil['leerling']).strip();vak=str(pupil.get('hoofdvak','')).strip()
  if not vak:continue
  placed=counts[sid,vak]
  if placed!=2:head_errors.append({'Controle':'Hoofdvakblokken','Leerling':sid,
        'Vak':vak,'Probleem':f'Vereist 2 lesblokken; geplaatst {placed}'})
  if vak.casefold()=='horeca' and counts[sid,'HACCP']<1:
   head_errors.append({'Controle':'HACCP','Leerling':sid,'Vak':'HACCP',
        'Probleem':'Hoofdvak Horeca vereist minimaal 1 geplaatst HACCP-blok'})
 issues=audit_extra(roster,data)
 if not isinstance(issues,pd.DataFrame):raise ValueError('Controle leverde geen foutentabel op')
 if head_errors:issues=pd.concat([issues,pd.DataFrame(head_errors)],ignore_index=True)
 puzzles=pd.DataFrame(result.get('Puzzelpunten',[]))
 status=result.get('Status')
 if status not in ('Volledig','Gedeeltelijk'):raise ValueError('Onbekende roosterstatus')
 if (status=='Volledig' and not puzzles.empty) or (status=='Gedeeltelijk' and puzzles.empty):
  raise ValueError('Roosterstatus en puzzelpunten spreken elkaar tegen')
except Exception as exc:
 st.error(f'Onafhankelijke controle kon niet worden afgerond: {exc}')
 st.stop()
if not issues.empty:
 st.error(f'{len(issues)} roosterconflicten gevonden.')
 st.dataframe(issues,hide_index=True,use_container_width=True)
else:
 st.success('Geen overtredingen gevonden in de uitgevoerde uitgebreide controles.')
if not puzzles.empty:
 st.warning(f'{len(puzzles)} puzzelpunten; conceptrooster is onvolledig.')
 st.dataframe(puzzles,hide_index=True,use_container_width=True)
st.warning('Nog geen definitieve vrijgave: volledige lesblokboekhouding, hoofdvakcontrole en stageverificatie zijn niet bewezen in deze koppeling.')
st.session_state['joep_rooster_gecontroleerd']=issues.empty
# Deliberately do not release Excel export without ALL independent checks.
st.session_state['joep_export_vrijgegeven']=False
