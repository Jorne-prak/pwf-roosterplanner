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
 # Complete demand accounting: each individual requested block exactly once.
 from input_contract import validate as validate_input
 input_errors=validate_input(data)
 if input_errors:raise ValueError('Invoer afgekeurd: '+'; '.join(input_errors))
 from collections import defaultdict
 demand=Counter()
 for r in data['Lesbehoefte'].to_dict('records'):
  demand[(str(r['leerling']).strip(),str(r['vak']).strip())]+=int(r['aantal_blokken'])
 placed=Counter((str(r['leerling']).strip(),str(r['vak']).strip()) for r in roster.to_dict('records'))
 accounting=[]
 for (sid,vak),n in demand.items():
  if placed[sid,vak]!=n:
   accounting.append({'Controle':'Lesblokboekhouding','Leerling':sid,'Vak':vak,
     'Probleem':f'Gevraagd {n}, geplaatst {placed[sid,vak]}'})
 # Check class lessons against actual members and all requested blocks.
 pupils_by_class=defaultdict(set)
 for r in data['Leerlingen'].to_dict('records'):
  pupils_by_class[str(r['klas']).strip()].add(str(r['leerling']).strip())
 for r in data['Klassenlessen'].to_dict('records'):
  cls=str(r['klas']).strip();vak=str(r['vak']).strip();n=int(r['aantal_blokken'])
  for sid in pupils_by_class[cls]:
   if placed[sid,vak]!=n:
    accounting.append({'Controle':'Klassenles','Leerling':sid,'Vak':vak,
      'Probleem':f'Klas {cls}: vereist {n}, geplaatst {placed[sid,vak]}'})
 # Verify all stage days from canonical Stage, and class-3 two-day rule.
 stage_days=defaultdict(set)
 for r in data['Stage'].to_dict('records'):
  stage_days[str(r['leerling']).strip()].add(str(r['dag']).strip())
 for r in data['Leerlingen'].to_dict('records'):
  sid=str(r['leerling']).strip()
  if str(r['leerjaar']).strip()=='3' and len(stage_days[sid])!=2:
   accounting.append({'Controle':'Stage','Leerling':sid,'Vak':'Stage',
     'Probleem':f'Vereist 2 stagedagen, gevonden {len(stage_days[sid])}'})
 for r in roster.to_dict('records'):
  if str(r['dag']).strip() in stage_days[str(r['leerling']).strip()] and str(r['type']).strip()!='Stage':
   accounting.append({'Controle':'Stageconflict','Leerling':r['leerling'],'Vak':r['vak'],
      'Probleem':'Schoolles op stagedag'})
 issues=audit_extra(roster,data)
 if not isinstance(issues,pd.DataFrame):raise ValueError('Controle leverde geen foutentabel op')
 if head_errors or accounting:issues=pd.concat([issues,pd.DataFrame(head_errors+accounting)],ignore_index=True)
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
st.info('Lesblokboekhouding, hoofdvakken, klassenlessen en stagedagen zijn gecontroleerd. Andere releasevoorwaarden, waaronder de exportkoppeling, blijven afzonderlijk te testen.')
st.session_state['joep_rooster_gecontroleerd']=issues.empty and puzzles.empty and status=='Volledig'
# Deliberately do not release Excel export without ALL independent checks.
st.session_state['joep_export_vrijgegeven']=False
