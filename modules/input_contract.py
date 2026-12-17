"""PWF 0.10B: strict, canonical input. No automatic code translation."""
from collections import Counter
DAYS=('Ma','Di','Wo','Do','Vr')
REQUIRED={
 'Leerlingen':{'leerling','leerjaar','klas'},
 'Vakken':{'vak','max_groep'},
 'Lesbehoefte':{'leerling','vak','aantal_blokken'},
 'Docenten':{'docent','vakken','beschikbaar'},
 'Lokalen':{'lokaal'},
 'Lokaalregels':{'vak','lokaal','toegestaan'},
 'Stage':{'leerling','dag'},
 'Klassenlessen':{'klas','vak','aantal_blokken'},
 'VasteLesmomenten':{'klas','vak','dag','startblok','aantal_blokken','docent','lokaal'},
 'Regelregister':{'regelcode','type','status'},
}
def text(v):return str(v if v is not None else '').strip()
def parts(v):return [s.strip() for s in text(v).split(',') if s.strip()]
def positive(v):
 try:
  n=int(text(v));return n if n>0 else None
 except (ValueError,TypeError):return None

def validate(data):
 errors=[]
 for name,cols in REQUIRED.items():
  if name not in data:errors.append(f'Tabblad ontbreekt: {name}')
  else:
   missing=cols-set(data[name].columns)
   if missing:errors.append(f'{name}: kolommen ontbreken: {", ".join(sorted(missing))}')
 if errors:return errors
 pupils=data['Leerlingen'].to_dict('records');ids=[text(r['leerling']) for r in pupils]
 if not ids or any(not x for x in ids) or len(set(ids))!=len(ids):errors.append('Leerlingcodes ontbreken of zijn dubbel')
 people={text(r['leerling']):r for r in pupils}
 subjects={text(r['vak']) for r in data['Vakken'].to_dict('records')}
 teachers={text(r['docent']) for r in data['Docenten'].to_dict('records')}
 rooms={text(r['lokaal']) for r in data['Lokalen'].to_dict('records')}
 if not subjects or not teachers or not rooms:errors.append('Vakken, docenten en lokalen mogen niet leeg zijn')
 for row in data['Vakken'].to_dict('records'):
  if not positive(row['max_groep']):errors.append(f'{row["vak"]}: ongeldige groepscapaciteit')
 for row in data['Lesbehoefte'].to_dict('records'):
  sid=text(row['leerling']);vak=text(row['vak'])
  if sid not in people:errors.append(f'Lesbehoefte: onbekende leerling {sid}')
  elif text(people[sid]['leerjaar']) in ('1','2'):errors.append(f'{sid}: leerjaar 1/2 heeft geen individuele vakkeuzes')
  if vak not in subjects:errors.append(f'Lesbehoefte: onbekend vak {vak}')
  if not positive(row['aantal_blokken']):errors.append(f'{sid}/{vak}: ongeldig aantal blokken')
 # Check the independent hoofdvak field against explicit demand.
   # A single hoofdvak requires exactly two blocks; Horeca also needs HACCP.
 from collections import Counter
 requested=Counter()
 for row in data['Lesbehoefte'].to_dict('records'):
    sid=text(row['leerling']);vak=text(row['vak']);n=positive(row['aantal_blokken'])
    if n:requested[sid,vak]+=n
 for pupil in pupils:
    sid=text(pupil['leerling']);vak=text(pupil.get('hoofdvak'))
    if not vak:continue
    if vak not in subjects:
     errors.append(f'{sid}: onbekend hoofdvak {vak}')
     continue
    count=requested[sid,vak]
    if count!=2:errors.append(f'{sid}: hoofdvak {vak} vereist 2 lesblokken. Gevonden: {count}.')
    if vak.casefold()=='horeca' and requested[sid,'HACCP']<1:
     errors.append(f'{sid}: hoofdvak Horeca vereist minimaal 1 HACCP-lesblok. Gevonden: {requested[sid,"HACCP"]}.')
 for row in data['Klassenlessen'].to_dict('records'):
  if text(row['vak']) not in subjects or not positive(row['aantal_blokken']):errors.append('Klassenlessen: ongeldig vak of aantal blokken')
 for row in data['Stage'].to_dict('records'):
  if text(row['leerling']) not in people or text(row['dag']) not in DAYS:errors.append('Stage: onbekende leerling of dag')
 for row in data['Lokaalregels'].to_dict('records'):
  if text(row['vak']) not in subjects or text(row['lokaal']) not in rooms:errors.append('Lokaalregels: onbekend vak/lokaal')
 for row in data['VasteLesmomenten'].to_dict('records'):
  day=text(row['dag']);start=positive(row['startblok']);length=positive(row['aantal_blokken'])
  if day not in DAYS or not start or not length or start+length>4:errors.append('VasteLesmomenten: dag of blokken ongeldig')
  if text(row['vak']) not in subjects or text(row['docent']) not in teachers or text(row['lokaal']) not in rooms:errors.append('VasteLesmomenten: vak/docent/lokaal onbekend')
 # The register is the only editorial authority; do not silently ignore unknown hard rules.
 hard=[text(r['regelcode']) for r in data['Regelregister'].to_dict('records') if text(r['type']).casefold()=='hard']
 if len(set(hard))!=len(hard):errors.append('Regelregister: dubbele harde regelcodes')
 return list(dict.fromkeys(errors))

def demand_total(data):return sum(positive(r['aantal_blokken']) or 0 for r in data['Lesbehoefte'].to_dict('records'))
