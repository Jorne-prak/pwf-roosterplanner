"""PWF 0.10D: one CP-SAT entrypoint for canonical inputs.

Limited first integration: strict validation; indiv. lessons, shared class lessons,
fixed moments, stage, rooms, teachers, capacities. Unsupported hard rules fail closed.
"""
from collections import defaultdict
from .input_contract import DAYS,validate,parts,text,positive,demand_total

IMPLEMENTED={'H-DAG-01','H-CONFLICT-01','H-LOKAAL-01','H-STAGE-01','H-K12-01','H-VAK-01','H-ORGB-01','H-VAST-01','H-CAP-01','H-AVO3-01','H-GROEPSSTAGE-01','H-PRAKTIJK-01','H-HOOFD-01','H-HACCP-01','DAG_BLOKKEN','WEEK_BLOKKEN','AVO_3_WEEK','AVO_3_DAG_MAX','STAGE_3_DAGEN','PRAKTIJK_MAX','STAGE_CAP'}

def _naar_export(rows):
 """Translate the actual solver rows, preserving one row per pupil-block."""
 result=[]
 for row in rows:
  request=str(row['Verzoek'])
  if request.startswith('STAGE:'):kind='Stage'
  elif request.startswith('PRAK:') or row.get('Groep'):kind='Praktijkgroep'
  elif request.startswith('KLAS:'):kind='Klasles'
  elif request.startswith('FIX:'):kind='Vaste les'
  else:kind='Flexibel'
  group=row.get('Groep') or (request if kind in ('Praktijkgroep','Klasles','Vaste les') else '')
  result.append({'leerling':row['Leerling'],'klas':row['Klas'],'dag':row['Dag'],
                 'blok':row['Blok'],'vak':row['Vak'],'docent':row['Docent'],
                 'lokaal':row['Lokaal'],'type':kind,'groep':group,'verzoek':request})
 return result

def _puzzel_export(puzzles):
 result=[]
 for p in puzzles:
  for _ in range(int(p['Aantal_blokken'])):
   result.append({'Leerling':p['Leerling'],'Vak':p['Vak'],'Probleem':p['Reden'],
                  'Mogelijk alternatief':'Nog te onderzoeken','Status':'Open',
                  'Prioriteit':'Flexibele wens','Verzoek':p['Verzoek']})
 return result

def generate(data,seconds=30,maatwerk=False):
 errors=validate(data)
 if errors:return None,errors
 hard={text(r['regelcode']) for r in data['Regelregister'].to_dict('records') if text(r['type']).casefold()=='hard'}
 unknown=hard-IMPLEMENTED
 if unknown:return None,['Nog niet geïmplementeerde harde regels: '+', '.join(sorted(unknown))]
 # Seven legacy rule IDs are implemented as strict preconditions and CP-SAT
 # restrictions below. Never mark a rule implemented without an active check.
 # Three blocks per day and fifteen per week are inherent to the 5x3 grid.
 # Validate stage and capacity using the actual legacy column names.
 from collections import Counter
 stage_rows=data['Stage'].to_dict('records')
 stage_days=defaultdict(set)
 for r in stage_rows:stage_days[text(r['leerling'])].add(text(r['dag']))
 people_pre={text(r['leerling']):r for r in data['Leerlingen'].to_dict('records')}
 if 'STAGE_3_DAGEN' in hard:
  for sid,r in people_pre.items():
   if text(r['leerjaar'])=='3' and len(stage_days[sid])!=2:
    return None,[f'STAGE_3_DAGEN: {sid} heeft {len(stage_days[sid])} stagedagen; vereist 2']
 if 'STAGE_CAP' in hard and not data.get('Stagecapaciteit',None) is None:
  caps={};usage=Counter()
  for r in data['Stagecapaciteit'].to_dict('records'):
   company=text(r.get('stagebedrijf'));day=text(r.get('dag'))
   cap=positive(r.get('max_leerlingen'))
   if not company or day not in DAYS or not cap or (company,day) in caps:
    return None,['STAGE_CAP: ongeldige of dubbele capaciteit']
   caps[company,day]=cap
  if 'Groepsstage' in data:
   for r in data['Groepsstage'].to_dict('records'):
    sid=text(r.get('leerling'))
    for n,day in enumerate(parts(r.get('stagedagen')),1):
     company=text(r.get(f'stagebedrijf_dag{n}'))
     if company:usage[company,day]+=1
  for key,n in usage.items():
   if key not in caps:return None,[f'STAGE_CAP: capaciteit ontbreekt voor {key}']
   if n>caps[key]:return None,[f'STAGE_CAP: {key}: {n} leerlingen, maximum {caps[key]}']
 if 'PRAKTIJK_MAX' in hard and 'Praktijkgroepen' in data:
  counts=defaultdict(set)
  for r in data['Praktijkgroepen'].to_dict('records'):
   counts[text(r.get('praktijkgroep'))].add(text(r.get('leerling')))
  for group,members in counts.items():
   if len(members)>12:return None,[f'PRAKTIJK_MAX: {group} heeft {len(members)} leerlingen; maximum 12']
 try:from ortools.sat.python import cp_model
 except ImportError:return None,['OR-Tools is niet geïnstalleerd in deze omgeving']
 people={text(r['leerling']):r for r in data['Leerlingen'].to_dict('records')}
 classes=defaultdict(set)
 for sid,r in people.items():classes[text(r['klas'])].add(sid)
 subjects={text(r['vak']):positive(r['max_groep']) for r in data['Vakken'].to_dict('records')}
 teachers={text(r['docent']):r for r in data['Docenten'].to_dict('records')}
 rooms={text(r['lokaal']) for r in data['Lokalen'].to_dict('records')}
 allowed=defaultdict(set)
 for r in data['Lokaalregels'].to_dict('records'):
  if text(r['toegestaan']).casefold() in ('ja','yes','true','1'):allowed[text(r['vak'])].add(text(r['lokaal']))
 stage={(text(r['leerling']),text(r['dag'])) for r in data['Stage'].to_dict('records')}
 # Groepsstage: a fixed full-day absence for all members of one declared group.
 # No guessed groups or automatic assignments.
 groupstage=[]
 # Legacy Groepsstage has one row per student, not an event/group roster.
 # Its stagedays are already represented in the canonical Stage sheet.
 # Explicit practice groups: one shared event per block, with confirmed membership.
 # These requests replace matching individual demand blocks, never add duplicate lessons.
 practice=[];consumed=defaultdict(int);practice_ids=set()
 if 'Praktijkgroepen' in data and not data['Praktijkgroepen'].empty and {'groep','leerlingen','aantal_blokken'}.issubset(data['Praktijkgroepen'].columns):
  required={'groep','vak','leerlingen','aantal_blokken'}
  if not required.issubset(data['Praktijkgroepen'].columns):
   return None,['Praktijkgroepen mist: '+', '.join(sorted(required-set(data['Praktijkgroepen'].columns)))]
  for j,r in enumerate(data['Praktijkgroepen'].to_dict('records'),2):
   group=text(r['groep']);vak=text(r['vak']);members=parts(r['leerlingen']);count=positive(r['aantal_blokken'])
   if not group or group in practice_ids or vak not in subjects or not count or not members or len(set(members))!=len(members):
    return None,[f'Praktijkgroepen rij {j}: ongeldige groep, vak, leden of lesduur']
   practice_ids.add(group)
   if not set(members).issubset(people):return None,[f'Praktijkgroepen rij {j}: onbekende leerlingcode']
   if any(text(people[sid]['leerjaar']) not in ('3','4','5') for sid in members):
    return None,[f'Praktijkgroepen rij {j}: alleen leerjaar 3, 4 en 5']
   if len(members)>min(12,subjects[vak]):return None,[f'Praktijkgroepen rij {j}: capaciteit maximaal {min(12,subjects[vak])}']
   for sid in members:consumed[sid,vak]+=count
   for i in range(count):practice.append((f'PRAK:{group}:{vak}:{i}',vak,set(members),None))
 demand=defaultdict(int)
 for r in data['Lesbehoefte'].to_dict('records'):
  demand[text(r['leerling']),text(r['vak'])]+=positive(r['aantal_blokken']) or 0
 for key,count in consumed.items():
  if count>demand[key]:return None,[f'Praktijkgroep vraagt {count} blokken voor {key}, maar lesbehoefte is {demand[key]}']
 if len(demand)!=len(data['Lesbehoefte']):return None,['Dubbele leerling-vakregels: voeg blokken samen in een enkele rij Lesbehoefte']
 # Hoofdvakken are declared explicitly, not guessed from ordinary choices.
 # Their two blocks MUST already exist in Lesbehoefte; no silent extra lessons.
 hoofd=[]
 if 'Hoofdvakken' in data and not data['Hoofdvakken'].empty:
  required={'leerling','vak'}
  if not required.issubset(data['Hoofdvakken'].columns):
   return None,['Hoofdvakken mist kolommen: leerling, vak']
  seen=set()
  for j,r in enumerate(data['Hoofdvakken'].to_dict('records'),2):
   sid=text(r['leerling']);vak=text(r['vak'])
   if not sid or not vak or sid not in people or vak not in subjects:
    return None,[f'Hoofdvakken rij {j}: onbekende leerling of vak']
   if sid in seen:return None,[f'{sid}: maximaal een hoofdvak']
   seen.add(sid)
   if demand[sid,vak]!=2 or consumed[sid,vak]:
    return None,[f'{sid}: hoofdvak {vak} vereist exact 2 afzonderlijke lesblokken in Lesbehoefte']
   if vak.casefold()=='horeca' and demand[sid,'HACCP']<1:
    return None,[f'{sid}: hoofdvak Horeca vereist HACCP in Lesbehoefte']
   hoofd.append((sid,vak))
 # Shared class lesson requests are one event for the full class.
 requests=list(practice)
 for r in data['Lesbehoefte'].to_dict('records'):
  sid=text(r['leerling']);vak=text(r['vak']);count=positive(r['aantal_blokken'])
  for i in range(count-consumed[sid,vak]):requests.append((f'{sid}:{vak}:{i}',vak,{sid},None))
  consumed[sid,vak]=0
 for r in data['Klassenlessen'].to_dict('records'):
  klass=text(r['klas']);vak=text(r['vak']);count=positive(r['aantal_blokken'])
  if not classes[klass]:return None,[f'Klassenlessen: onbekende/lege klas {klass}']
  for i in range(count):requests.append((f'KLAS:{klass}:{vak}:{i}',vak,set(classes[klass]),None))
 # Gezamenlijke AVO leerjaar 3 is een gedeeld lesverzoek per klas.
 # Het aantal is expliciet in Klassenlessen, nooit impliciet toegevoegd.
 for klass,members in classes.items():
  if members and all(text(people[sid]['leerjaar'])=='3' for sid in members):
   avo=[r for r in data['Klassenlessen'].to_dict('records') if text(r['klas'])==klass and text(r['vak']).casefold()=='avo']
   if len(avo)!=1 or positive(avo[0]['aantal_blokken'])!=3:
    return None,[f'Klas {klass}: precies 3 gezamenlijke AVO-blokken in Klassenlessen verplicht']
 fixed=[]
 for j,r in enumerate(data['VasteLesmomenten'].to_dict('records')):
  klass=text(r['klas']);vak=text(r['vak']);day=text(r['dag']);start=positive(r['startblok']);length=positive(r['aantal_blokken'])
  if not classes[klass]:return None,[f'VasteLesmomenten: lege klas {klass}']
  for b in range(start,start+length):
   fixed.append((f'FIX:{j}:{b}',vak,set(classes[klass]),(day,b,text(r['docent']),text(r['lokaal']))))
 requests.extend(fixed)
 if len({r[0] for r in requests})!=len(requests):return None,['Dubbele lesverzoeken: combineer dubbele rijen in Lesbehoefte']
 model=cp_model.CpModel();options={};student_use=defaultdict(list);teacher_use=defaultdict(list);room_use=defaultdict(list)
 optional=set();placed=[]
 if maatwerk:
  # Only ordinary individual requests may become puzzle points.
  # Fixed, shared, practice, ORGB, HACCP and hoofdvak requests stay mandatory.
  hoofd_keys=set(hoofd)
  optional={rid for rid,vak,members,forced in requests if len(members)==1 and not forced
            and not rid.startswith(('FIX:','KLAS:','PRAK:')) and vak.upper() not in ('ORGB','HACCP')
            and (next(iter(members)),vak) not in hoofd_keys}
 # Dynamic shared practice lessons: a single teacher/room event can serve
 # several individual choice requests, without losing individual request IDs.
 groupable={'Techniek','Groen'}
 protected=set(hoofd)
 grouped=defaultdict(list)
 ordinary=[]
 for rid,vak,members,forced in requests:
  sid=next(iter(members)) if len(members)==1 else None
  if (vak in groupable and sid and not forced and (sid,vak) not in protected
      and text(people[sid]['leerjaar']) in ('3','4','5')
      and not rid.startswith(('PRAK:','FIX:','KLAS:'))):
   grouped[vak].append((rid,sid))
  else:ordinary.append((rid,vak,members,forced))
 requests=ordinary
 group_assignments=defaultdict(list);group_events={};group_memberships={}
 for vak,items in grouped.items():
  capacity=min(12,subjects[vak])
  for day in DAYS:
   for b in (1,2,3):
    for teacher,profile in teachers.items():
     if vak not in parts(profile['vakken']) or f'{day}{b}' not in parts(profile['beschikbaar']):continue
     for room in sorted(allowed[vak]):
      event_id=f'AUTOPRAK:{vak}:{day}{b}:{teacher}:{room}'
      event=model.NewBoolVar(event_id)
      group_events[event_id]=(event,day,b,teacher,room,vak)
      teacher_use[teacher,day,b].append(event)
      room_use[room,day,b].append(event)
      members=[]
      for rid,sid in items:
       if (sid,day) in stage:continue
       member=model.NewBoolVar(f'{event_id}:{rid}')
       model.Add(member<=event)
       group_assignments[rid].append((member,event_id,day,b,teacher,room,sid,vak))
       group_memberships[event_id,rid]=member
       student_use[sid,day,b].append(member)
       members.append(member)
      if members:
       model.Add(sum(members)<=capacity*event)
       model.Add(event<=sum(members))
      else:model.Add(event==0)
  for rid,sid in items:
   choices=[x[0] for x in group_assignments[rid]]
   if maatwerk:
    model.Add(sum(choices)<=1)
    placed.extend(choices)
   else:model.Add(sum(choices)==1)
 for rid,vak,members,forced in requests:
  candidates=[]
  for day in DAYS:
   if any((sid,day) in stage for sid in members):continue
   for b in (1,2,3):
    for teacher,profile in teachers.items():
     if vak not in parts(profile['vakken']) or f'{day}{b}' not in parts(profile['beschikbaar']):continue
     for room in allowed[vak]:
      if forced and (day,b,teacher,room)!=forced:continue
      if len(members)>subjects[vak]:continue
      v=model.NewBoolVar(f'{rid}:{day}{b}:{teacher}:{room}')
      candidates.append((v,day,b,teacher,room))
      for sid in members:student_use[(sid,day,b)].append(v)
      teacher_use[(teacher,day,b)].append(v);room_use[(room,day,b)].append(v)
  if not candidates and rid not in optional:return None,[f'Geen geldige plaatsing voor {rid} (docent, lokaal, stage of capaciteit)']
  options[rid]=(vak,members,candidates)
  if rid in optional:
   model.Add(sum(x[0] for x in candidates)<=1)
   placed.extend(x[0] for x in candidates)
  else:model.Add(sum(x[0] for x in candidates)==1)
 for use in (student_use,teacher_use,room_use):
  for variables in use.values():model.Add(sum(variables)<=1)
 # ORGB: exact three consecutive periods on one day, same teacher and room.
 orgb=defaultdict(list)
 for rid,(vak,members,candidates) in options.items():
  if vak.casefold()=='orgb' and not rid.startswith('FIX:'):
   orgb[tuple(sorted(members))].append(rid)
 for group,ids in orgb.items():
  if len(ids)!=3:return None,[f'ORGB voor {group}: precies 3 blokken nodig; ontvangen {len(ids)}']
  choices=[]
  for day in DAYS:
   for teacher in teachers:
    for room in allowed['ORGB'] if 'ORGB' in allowed else []:
     selected=[]
     for b in (1,2,3):
      relevant=[v for rid in ids for v,d,block,t,r in options[rid][2] if (d,block,t,r)==(day,b,teacher,room)]
      if not relevant:break
      selected.append(relevant)
     if len(selected)==3:
      y=model.NewBoolVar(f'orgb:{group}:{day}:{teacher}:{room}')
      for arr in selected:model.Add(sum(arr)>=y)
      choices.append(y)
  if not choices:return None,[f'ORGB voor {group}: geen dag met drie aaneengesloten blokken']
  model.Add(sum(choices)==1)
 # Soft preference: consecutive blocks on the same day. Splitting is legal.
 # Only pair actual individual head-subject requests for the same pupil.
 rewards=[]
 for sid,vak in hoofd:
  ids=[rid for rid,(v,m,c) in options.items() if v==vak and m=={sid} and rid.startswith(f'{sid}:{vak}:')]
  if len(ids)!=2:return None,[f'{sid}: hoofdvak {vak} kon niet als twee individuele verzoeken worden gevonden']
  first,second=(options[i][2] for i in ids)
  for day in DAYS:
   for block in (1,2):
    a=[x for x,d,b,t,r in first if d==day and b==block]
    b=[x for x,d,bb,t,r in second if d==day and bb==block+1]
    c=[x for x,d,bb,t,r in first if d==day and bb==block+1]
    d=[x for x,dd,bb,t,r in second if dd==day and bb==block]
    for left,right in ((a,b),(c,d)):
     if left and right:
      y=model.NewBoolVar(f'head_pref:{sid}:{day}:{block}:{len(rewards)}')
      model.Add(y<=sum(left));model.Add(y<=sum(right))
      rewards.append(y)
 # AVO constraints: per year-3 pupil, three AVO blocks weekly,
 # at most two AVO blocks on a single day. AVO is identified only by
 # an explicit AVO subject, never inferred from a generic lesson.
 if 'AVO_3_WEEK' in hard or 'AVO_3_DAG_MAX' in hard:
  avo_by_student=defaultdict(list)
  avo_by_day=defaultdict(list)
  for rid,(vak,members,candidates) in options.items():
   if text(vak).upper() != 'AVO':continue
   for v,day,b,teacher,room in candidates:
    for sid in members:
     if text(people[sid]['leerjaar'])=='3':
      avo_by_student[sid].append(v)
      avo_by_day[sid,day].append(v)
  for sid,r in people.items():
   if text(r['leerjaar'])!='3':continue
   if 'AVO_3_WEEK' in hard:model.Add(sum(avo_by_student[sid])==3)
   if 'AVO_3_DAG_MAX' in hard:
    for day in DAYS:model.Add(sum(avo_by_day[sid,day])<=2)
 # Prioritize consecutive hoofdvakblokken; only then prefer earlier weekdays.
 # Score scale ensures one additional adjacent pair beats any day tie-break.
 early=[]
 day_rank={day:i for i,day in enumerate(DAYS)}
 for rid,(vak,members,candidates) in options.items():
  for v,day,b,teacher,room in candidates:
   early.append((4-day_rank[day])*v)
 if maatwerk:
  # Placement dominates all soft preferences.
  tie=(len(requests)*5+1)*sum(rewards)+sum(early) if rewards else sum(early)
  model.Maximize((len(requests)*1000+1)*sum(placed)+tie)
 elif rewards:model.Maximize((len(requests)*5+1)*sum(rewards)+sum(early))
 elif early:model.Maximize(sum(early))
 solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=max(1,int(seconds));solver.parameters.num_search_workers=4
 status=solver.Solve(model)
 if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):return None,[f'Geen volledig rooster gevonden (CP-SAT status {solver.StatusName(status)})']
 rows=[]
 for rid,(vak,members,candidates) in options.items():
  for v,day,b,teacher,room in candidates:
   if solver.Value(v):
    for sid in sorted(members):rows.append({'Leerling':sid,'Klas':text(people[sid]['klas']),'Dag':day,'Blok':b,'Vak':vak,'Docent':teacher,'Lokaal':room,'Verzoek':rid})
    break
 # Expand each selected group membership to the original individual request.
 # Resource uniqueness is checked using the common shared event ID.
 shared_request_events={}
 for rid,choices in group_assignments.items():
  for v,event_id,day,b,teacher,room,sid,vak in choices:
   if solver.Value(v):
    rows.append({'Leerling':sid,'Klas':text(people[sid]['klas']),
                 'Dag':day,'Blok':b,'Vak':vak,'Docent':teacher,
                 'Lokaal':room,'Verzoek':rid,'Groep':event_id})
    shared_request_events[rid]=event_id
    break
 # All requests were mandatory; any missing event is a hard error.
 # Stage entries are not solver requests; include them separately in the output.
 for group,day,members in groupstage:
  for sid in sorted(members):
   for block in (1,2,3):
    rows.append({'Leerling':sid,'Klas':text(people[sid]['klas']),'Dag':day,'Blok':block,
                 'Vak':'Groepsstage','Docent':'','Lokaal':'','Verzoek':f'STAGE:{group}:{day}:{block}'})
 # Release gate: each mandatory request exactly once per intended pupil.
 # Shared class and practice requests generate several rows but one event.
 from collections import Counter
 expected=Counter((rid,sid) for rid,vak,members,forced in requests for sid in members)
 expected.update((rid,sid) for items in grouped.values() for rid,sid in items)
 actual=Counter((r['Verzoek'],r['Leerling']) for r in rows if not str(r['Verzoek']).startswith('STAGE:'))
 missing_optional=expected-actual
 if maatwerk:
  required=Counter((rid,sid) for rid,vak,members,forced in requests if rid not in optional for sid in members)
  if required-actual:return None,['Verplichte lessen ontbreken: geen gedeeltelijk rooster vrijgegeven']
  if actual-expected:return None,['Onverwachte roosterregels: geen gedeeltelijk rooster vrijgegeven']
  missing_optional=Counter({key:n for key,n in missing_optional.items() if key[0] in optional or key[0] in group_assignments})
 if expected!=actual and not maatwerk:
  missing=expected-actual;extra=actual-expected
  details=[]
  if missing:details.append(f'{sum(missing.values())} ontbrekende leerlinglesblokken')
  if extra:details.append(f'{sum(extra.values())} dubbele/onverwachte leerlinglesblokken')
  return None,['Roostercontrole afgekeurd: '+', '.join(details)]
 # Detect unexpected double booking, including fixed stage days.
 occupancy=Counter((r['Leerling'],r['Dag'],r['Blok']) for r in rows)
 if any(n>1 for n in occupancy.values()):return None,['Roostercontrole afgekeurd: leerling heeft overlappende lessen']
 # Validate teacher and room uniqueness independently from the solver.
 for resource in ('Docent','Lokaal'):
  # A shared lesson produces one output row per pupil but occupies the
  # teacher/room only ONCE. Different request IDs are real double bookings.
  busy=defaultdict(set)
  for r in rows:
   if r[resource]:busy[(r[resource],r['Dag'],r['Blok'])].add(r.get('Groep') or r['Verzoek'])
  if any(len(requests)>1 for requests in busy.values()):
   return None,[f'Roostercontrole afgekeurd: dubbel geboekte {resource.lower()}']

 if maatwerk:
  lookup={rid:(vak,members) for rid,vak,members,forced in requests}
  lookup.update({rid:(vak,{sid}) for vak,items in grouped.items() for rid,sid in items})
  puzzles=[{'Leerling':sid,'Vak':lookup[rid][0],'Aantal_blokken':n,'Verzoek':rid,
            'Reden':'Niet geplaatst binnen beschikbare docenten, lokalen en tijdsloten'}
           for (rid,sid),n in sorted(missing_optional.items())]
  return {'Status':'Gedeeltelijk' if puzzles else 'Volledig', 'Rooster':_naar_export(rows), 'Puzzelpunten':_puzzel_export(puzzles), 'Volledig':not puzzles, 'BronRooster':rows},[]
 return {'Status':'Volledig','Rooster':_naar_export(rows),'Puzzelpunten':[],'Volledig':True,'BronRooster':rows},[]
