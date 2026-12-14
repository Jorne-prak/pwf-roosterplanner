"""PWF 0.9 stap 3B: 9 of 12 tabbladen, compatibel met bestaande sessierooster."""
import io
import re
import pandas as pd
import streamlit as st

BASIS = {
 'Leerlingen':['leerling','leerjaar','stage','vakken','hoofdvak'],
 'Docenten':['docent','vakken','beschikbaar'],
 'Vakken':['vak','blokken','max_groep'],
 'VasteBlokken':['leerling','dag','blok','activiteit'],
 'VasteAVO':['leerling','dag','blok','vak','docent','lokaal'],
 'Groepsstage':['leerling','stagegroep','stagedagen'],
 'Praktijkgroepen':['leerling','vak','praktijkgroep'],
 'Lokalen':['lokaal','type'],
 'PresentisCodes':['Type','InterneCode','FictieveNaam','PresentisCode','Toelichting'],
}
EXTRA = {
 'Klassen':['klas','leerjaar','avo_blokken_per_week','max_avo_per_dag','groepsstage_dagen','gezamenlijke_avo','status'],
 'Stagecapaciteit':['stagebedrijf','dag','max_leerlingen','status'],
 'Roosterregels':['regelcode','omschrijving','waarde','eenheid','type','toepassing','status'],
 'Lokaalregels':['vak','lokaal','toegestaan'],
}
DAYS={'Ma','Di','Wo','Do','Vr'}

st.markdown('''<style>
.block-container{max-width:1160px;padding-top:1.7rem}
.pwf-head{background:linear-gradient(110deg,#123456,#215d80);padding:1.65rem 2rem;border-radius:16px;color:white;margin-bottom:1.4rem}
.pwf-head h1{font-size:1.85rem;color:white;margin:0 0 .4rem}
.pwf-head p{color:#e1f2f8;margin:0}
</style>''',unsafe_allow_html=True)
st.markdown('''<div class="pwf-head"><strong>Praktijkschool Westfriesland · Gegevensbeheer</strong>
<h1>Gegevens invoeren</h1><p>Upload het centrale Excel-bestand met negen, twaalf of dertien tabbladen.</p></div>''',unsafe_allow_html=True)
st.warning('Gebruik uitsluitend fictieve testgegevens. De drie nieuwe parameterbladen worden nog niet toegepast door OR-Tools.')
with st.expander('Overzicht van de tabbladen'):
 st.dataframe(pd.DataFrame([{'Tabblad':k,'Status':'Verplicht (bestaand)'} for k in BASIS]+[
  {'Tabblad':k,'Status':'Optioneel (nieuwe parameter)'} for k in EXTRA]),hide_index=True,use_container_width=True)

st.subheader('1. Excel uploaden')
upload=st.file_uploader('Selecteer Excel-bestand (.xlsx)',type=['xlsx'],key='pwf_v09_input')
if upload is None and 'pwf_v08_excel_bytes' not in st.session_state:
 st.info('Upload een fictief Excel-bestand om de gegevens te controleren.')
 st.stop()
raw=upload.getvalue() if upload is not None else st.session_state['pwf_v08_excel_bytes']
try:
 if len(raw)>5_000_000:raise ValueError('Het bestand is groter dan 5 MB.')
 book=pd.read_excel(io.BytesIO(raw),sheet_name=None,dtype=str,keep_default_na=False,engine='openpyxl')
except Exception as exc:
 st.error(f'Excel kon niet worden ingelezen: {exc}')
 st.stop()

st.subheader('2. Structuur en parameters controleren')
errors=[];warnings=[];tables={};summary=[]
for name,columns in {**BASIS,**EXTRA}.items():
 if name not in book:
  if name in BASIS:errors.append(f'{name}: verplicht tabblad ontbreekt.')
  summary.append({'Tabblad':name,'Status':'Ontbreekt (optioneel)' if name in EXTRA else 'Ontbreekt (verplicht)','Rijen':0})
  continue
 frame=book[name].copy()
 if name!='PresentisCodes':frame.columns=[str(c).strip().lower() for c in frame.columns]
 missing=[c for c in columns if c not in frame.columns]
 if missing:errors.append(f'{name}: ontbrekende kolommen: {", ".join(missing)}')
 else:tables[name]=frame[columns].fillna('').astype(str).apply(lambda col:col.str.strip())
 summary.append({'Tabblad':name,'Status':'Kolommen ontbreken' if missing else 'Aanwezig','Rijen':len(frame)})

if 'Leerlingen' in tables:
 ids=tables['Leerlingen']['leerling']
 if ids.empty or not ids.str.fullmatch(r'(?:TEST\w+|Leerling\d+)',case=False).all():errors.append('Leerlingen: gebruik fictieve codes, zoals TEST001.')
 if ids.duplicated().any():errors.append('Leerlingen: dubbele codes.')
if 'Docenten' in tables:
 ids=tables['Docenten']['docent']
 if ids.empty or not ids.str.fullmatch(r'(?:DOC\w+|Docent\d+)',case=False).all():errors.append('Docenten: gebruik fictieve codes, zoals DOC01.')
 if ids.duplicated().any():errors.append('Docenten: dubbele codes.')
if 'PresentisCodes' in tables:
 m=tables['PresentisCodes']
 if m[['Type','InterneCode','PresentisCode']].eq('').any().any():errors.append('PresentisCodes: een type of code ontbreekt.')
 for col in ['InterneCode','PresentisCode']:
  if m.duplicated(['Type',col]).any():errors.append(f'PresentisCodes: dubbele {col} binnen een type.')

if 'Klassen' in tables:
 classes=tables['Klassen']
 if classes['klas'].duplicated().any():errors.append('Klassen: dubbele klascode.')
 for idx,r in classes.iterrows():
  try:
   year=int(r['leerjaar']);weekly=int(r['avo_blokken_per_week']);daily=int(r['max_avo_per_dag']);days=int(r['groepsstage_dagen'])
   if min(weekly,daily,days)<0 or weekly>15 or daily>3 or days>5:raise ValueError()
   if year==3 and (weekly!=3 or daily>2 or days!=2):
    errors.append(f'Klassen rij {idx+2}: klas 3 vereist 3 AVO-blokken, maximaal 2 per dag en 2 stagedagen.')
  except ValueError:errors.append(f'Klassen rij {idx+2}: ongeldige numerieke parameter.')
if 'Stagecapaciteit' in tables:
 caps=tables['Stagecapaciteit']
 if caps.duplicated(['stagebedrijf','dag']).any():errors.append('Stagecapaciteit: dubbele combinatie van bedrijf en dag.')
 for idx,r in caps.iterrows():
  try:
   capacity=int(r['max_leerlingen'])
   if capacity<0:raise ValueError()
  except ValueError:errors.append(f'Stagecapaciteit rij {idx+2}: maximum moet een niet-negatief geheel getal zijn.')
  if r['dag'] not in DAYS:errors.append(f'Stagecapaciteit rij {idx+2}: gebruik Ma, Di, Wo, Do of Vr.')
  if not r['stagebedrijf']:errors.append(f'Stagecapaciteit rij {idx+2}: stagebedrijf ontbreekt.')
if 'Lokaalregels' in tables:
 rooms=tables['Lokaalregels']
 if rooms.duplicated(['vak','lokaal']).any():errors.append('Lokaalregels: dubbele vak-lokaalcombinatie.')
 if not rooms['toegestaan'].str.lower().isin(['ja','nee']).all():errors.append('Lokaalregels: gebruik Ja of Nee.')
 if 'Vakken' in tables and 'Lokalen' in tables:
  for _,row in rooms.iterrows():
   if row['vak'] not in set(tables['Vakken']['vak']):errors.append('Lokaalregels: onbekend vak '+row['vak'])
   if row['lokaal'] not in set(tables['Lokalen']['lokaal']):errors.append('Lokaalregels: onbekend lokaal '+row['lokaal'])
if 'Roosterregels' in tables:
 rules=tables['Roosterregels']
 if rules['regelcode'].eq('').any() or rules['regelcode'].duplicated().any():errors.append('Roosterregels: regelcode ontbreekt of is dubbel.')
 for idx,r in rules.iterrows():
  if r['type'] not in ('Hard','Zacht','Hard voorlopig'):
   errors.append(f'Roosterregels rij {idx+2}: type moet Hard, Zacht of Hard voorlopig zijn.')
  if not r['waarde']:errors.append(f'Roosterregels rij {idx+2}: waarde ontbreekt.')

present=sum(k in tables for k in BASIS)+sum(k in tables for k in EXTRA)
c1,c2,c3=st.columns(3)
c1.metric('Tabbladen aanwezig',f'{present} / 13')
c2.metric('Fictieve leerlingen',len(tables['Leerlingen']) if 'Leerlingen' in tables else 0)
c3.metric('Probleemmeldingen',len(errors))
st.dataframe(pd.DataFrame(summary),use_container_width=True,hide_index=True)
if errors:
 st.session_state.pop('pwf_v08_excel_bytes',None)
 st.session_state.pop('pwf_v08_resultaat',None)
 st.error(f'{len(errors)} fout(en) gevonden. Pas het Excel-bestand aan en upload opnieuw.')
 for e in errors:st.write('• '+e)
 st.stop()

if st.session_state.get('pwf_v08_excel_bytes')!=raw:
 st.session_state.pop('pwf_v08_resultaat',None)
st.session_state['pwf_v08_excel_bytes']=raw
if all(k in tables for k in EXTRA):
 st.success(f'Structuur- en parametercontrole akkoord: {present} tabbladen ingelezen.')
else:
 st.success('Structuurcontrole akkoord: bestaande negen tabbladen ingelezen.')
 st.info('De drie extra parameterbladen ontbreken. Dat is toegestaan voor oudere testbestanden.')
st.caption('Deze controle beoordeelt de nieuwe parameterstructuur, niet de haalbaarheid van een rooster. OR-Tools gebruikt voorlopig de bestaande acht rekenbladen.')
st.subheader('3. Gegevens bekijken')
selected=st.selectbox('Kies een tabblad',list(tables))
st.dataframe(tables[selected],use_container_width=True,hide_index=True)
if st.button('Verder naar Rooster genereren',type='primary'):
 st.switch_page('pages/7_Rooster_genereren_v08.py')
