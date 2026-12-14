"""PWF v0.9 stap 3C-1: roosterberekening met gezamenlijke AVO voor klas 3."""
from pathlib import Path
import io
import sys
import time
import pandas as pd
import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'modules'))
from rooster_engine_v06 import generate
from avo_klas3_v09 import generate_met_avo
from stagecapaciteit_v09 import controleer_stagecapaciteit
from avo_lokalen_v09 import generate_met_avo_en_lokalen
from lokaalregels_v09 import controleer as controleer_lokalen

st.markdown('''<style>
.block-container{max-width:1160px;padding-top:1.7rem}
.pwf-head{background:linear-gradient(110deg,#123456,#215d80);padding:1.65rem 2rem;border-radius:16px;color:white;margin-bottom:1.4rem}
.pwf-head h1{font-size:1.85rem;color:white;margin:0 0 .4rem}
.pwf-head p{color:#e1f2f8;margin:0}
</style>''',unsafe_allow_html=True)
st.markdown('''<div class="pwf-head"><strong>Praktijkschool Westfriesland · Roosterberekening</strong>
<h1>Rooster genereren</h1><p>Drie gezamenlijke AVO-blokken per klas 3, met behoud van de bestaande OR-Tools-engine.</p></div>''',unsafe_allow_html=True)
st.warning('Gebruik alleen fictieve gegevens. Groepsstagecapaciteit en overige nieuwe roosterregels volgen in latere stappen.')
if 'pwf_v08_excel_bytes' not in st.session_state:
 st.info('Upload eerst het Excel-bestand bij Gegevens invoeren.')
 if st.button('Naar Gegevens invoeren'):st.switch_page('pages/6_Gegevensinvoer_v08.py')
 st.stop()
try:
 sheets=pd.read_excel(io.BytesIO(st.session_state['pwf_v08_excel_bytes']),sheet_name=None,dtype=str,keep_default_na=False,engine='openpyxl')
 needed=['Leerlingen','Docenten','Vakken','VasteBlokken','VasteAVO','Groepsstage','Praktijkgroepen','Lokalen','Lokaalregels']
 missing=[n for n in needed if n not in sheets]
 if missing:raise ValueError('Ontbrekende tabbladen: '+', '.join(missing))
 data={k:sheets[k].copy() for k in needed}
 for col in ['blokken','max_groep']:
  data['Vakken'][col]=pd.to_numeric(data['Vakken'][col],errors='raise')
 for name in ['VasteAVO','VasteBlokken']:
  if not data[name].empty:data[name]['blok']=pd.to_numeric(data[name]['blok'],errors='raise')
 use_avo='Klassen' in sheets
 if use_avo:
  data['Klassen']=sheets['Klassen'].copy()
  if 'Stagecapaciteit' in sheets:
   data['Stagecapaciteit']=sheets['Stagecapaciteit'].copy()
  if 'klas' not in data['Leerlingen'].columns:
   raise ValueError('Voor gezamenlijke AVO is de kolom klas op Leerlingen verplicht.')
except Exception as exc:
 st.error(f'Excel kan niet worden voorbereid: {exc}')
 st.stop()

st.subheader('1. Gegevens klaarzetten')
a,b,c=st.columns(3)
a.metric('Leerlingen',len(data['Leerlingen']))
b.metric('Docenten',len(data['Docenten']))
c.metric('Praktijkgroepen',data['Praktijkgroepen']['praktijkgroep'].nunique())
if use_avo:
 active=data['Leerlingen'][pd.to_numeric(data['Leerlingen']['leerjaar'],errors='coerce').eq(3)]
 st.info('Gezamenlijke AVO actief voor klas 3. Klasgroepen in de invoer: '+(', '.join(sorted(active['klas'].unique())) or 'geen')+'.')
 st.caption('Voor iedere aanwezige klas-3-groep plant OR-Tools precies 3 gezamenlijke AVO-blokken, maximaal 2 per dag.')
else:
 st.info('Oud Excel-formaat: de bestaande roosterberekening blijft beschikbaar zonder automatische gezamenlijke AVO.')

stage_errors=[]
if use_avo and 'Stagecapaciteit' in data:
 st.subheader('Stagecapaciteit klas 3')
 stage_errors,stage_summary=controleer_stagecapaciteit(data)
 if stage_errors:
  st.error(f'{len(stage_errors)} stagefout(en). Berekenen is geblokkeerd.')
  for error in stage_errors:st.write('• '+error)
 else:
  st.success('Stagecapaciteit akkoord. De bestaande groepsstage-indeling blijft vast.')
 st.dataframe(pd.DataFrame(stage_summary),use_container_width=True,hide_index=True)
elif use_avo:
 stage_errors=['Stagecapaciteit ontbreekt: roosterberekening geblokkeerd totdat de capaciteitscontrole mogelijk is.']
 st.error(stage_errors[0])

lokaal_toegestaan,lokaal_errors=controleer_lokalen(data)
if lokaal_errors:
 st.error('Harde lokaalregels zijn ongeldig; berekenen is geblokkeerd.')
 for error in lokaal_errors:st.write('• '+error)
else:
 st.success('Harde lokaalregels akkoord: alleen toegestane vak-lokaalcombinaties worden gebruikt.')

st.subheader('2. Rooster berekenen')
if st.button('Genereer rooster',type='primary',use_container_width=True,disabled=bool(stage_errors or lokaal_errors)):
 st.session_state.pop('pwf_v08_resultaat',None)
 with st.spinner('Rooster en gezamenlijke AVO berekenen...'):
  start=time.perf_counter()
  try:
   result,errors=generate_met_avo_en_lokalen(data,seconds=30)
  except Exception as exc:
   result,errors=None,[f'Berekening mislukt: {exc}']
  elapsed=time.perf_counter()-start
 if errors or result is None:
  st.error('Er kon geen passend proefrooster worden berekend.')
  for msg in errors or ['Geen resultaat ontvangen.']:st.write('• '+str(msg))
 else:
  st.session_state['pwf_v08_resultaat']=result
  st.session_state['pwf_v08_berekeningstijd']=elapsed
  st.success('Proefrooster berekend. Controleer de AVO-groepen en de overige roosterregels.')

if 'pwf_v08_resultaat' in st.session_state:
 result=st.session_state['pwf_v08_resultaat']
 st.subheader('3. Resultaat')
 x,y,z=st.columns(3)
 x.metric('Berekeningstijd',f"{st.session_state.get('pwf_v08_berekeningstijd',0):.2f} s")
 y.metric('Leerlingen ingeroosterd',f"{result['leerling'].nunique()} / {len(data['Leerlingen'])}")
 z.metric('Roosterregels',len(result))
 selected=st.selectbox('Bekijk leerling',sorted(result['leerling'].astype(str).unique()),key='pwf_v09_leerling')
 subset=result[result['leerling'].astype(str).eq(selected)].copy()
 subset['omschrijving']=subset.apply(lambda r:str(r['vak'])+(' ['+str(r['groep'])+']' if str(r['groep']) else '')+' ('+str(r['type'])+')',axis=1)
 grid=subset.pivot_table(index='blok',columns='dag',values='omschrijving',aggfunc=lambda vals:' / '.join(vals),observed=True)
 st.dataframe(grid.reindex(index=[1,2,3],columns=['Ma','Di','Wo','Do','Vr']).astype('object').fillna(''),use_container_width=True)
 if use_avo:
  st.subheader('Gezamenlijke AVO per klas')
  cls=data['Leerlingen'][['leerling','klas','leerjaar']].copy()
  cls['leerjaar']=pd.to_numeric(cls['leerjaar'],errors='coerce')
  avos=result[result['vak'].astype(str).eq('AVO')].merge(cls,on='leerling',how='inner')
  avos=avos[avos['leerjaar'].eq(3)]
  if not avos.empty:
   overview=avos.groupby(['klas','dag','blok','docent','lokaal'],observed=True,as_index=False).agg(aantal_leerlingen=('leerling','nunique'))
   st.dataframe(overview,use_container_width=True,hide_index=True)
 with st.expander('Alle roosterregels'):
  st.dataframe(result,use_container_width=True,hide_index=True)
 st.info('Ga via het menu naar Rooster controleren. De stagecapaciteitscontrole wordt in stap 3C-2 toegevoegd.')
