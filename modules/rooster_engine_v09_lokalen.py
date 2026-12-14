"""PWF 0.6 experimental workbook-to-OR-Tools solver; fictional data only."""
import pandas as pd
from ortools.sat.python import cp_model
from lokaalregels_v09 import controleer as controleer_lokalen

DAYS=['Ma','Di','Wo','Do','Vr']

def split(v):return [x.strip() for x in str(v).split(',') if x.strip()]

def generate(data,seconds=20):
    allowed,room_errors=controleer_lokalen(data)
    if room_errors:return None,room_errors
    pupils=data['Leerlingen'].copy(); teachers=data['Docenten']; subjects=data['Vakken']
    stage_groups=data['Groepsstage']; practice=data['Praktijkgroepen']; avo=data['VasteAVO']; fixed=data['VasteBlokken']
    errors=[]
    stage={r.leerling:set(split(r.stage)) for r in pupils.itertuples(index=False)}
    group_codes={}
    for r in stage_groups.itertuples(index=False):
        stage[r.leerling]=set(split(r.stagedagen));group_codes[r.leerling]=r.stagegroep
    subject_info={r.vak:(int(r.blokken),int(r.max_groep)) for r in subjects.itertuples(index=False)}
    teachers_info={r.docent:(set(split(r.vakken)),set(split(r.beschikbaar))) for r in teachers.itertuples(index=False)}
    fixed_slots={(r.leerling,f'{r.dag}{r.blok}') for r in fixed.itertuples(index=False)}
    avo_slots={(r.leerling,f'{r.dag}{r.blok}') for r in avo.itertuples(index=False)}
    fixed_slots|=avo_slots
    occupied_teacher={(r.docent,f'{r.dag}{r.blok}') for r in avo.itertuples(index=False)}
    occupied_room={(r.lokaal,f'{r.dag}{r.blok}') for r in avo.itertuples(index=False)}
    rooms={r.lokaal for r in data['Lokalen'].itertuples(index=False)}
    if not rooms:errors.append('Geen lokalen opgegeven.')
    for r in avo.itertuples(index=False):
        if r.lokaal not in rooms:errors.append(f'Onbekend AVO-lokaal {r.lokaal}')
        if r.dag in stage.get(r.leerling,set()):errors.append(f'AVO valt op stage voor {r.leerling}')
    # Hoofdvak: exactly two consecutive blocks; Horeca also requires a separate HACCP block.
    head_by_pupil={}
    for r in pupils.itertuples(index=False):
        head=str(r.hoofdvak).strip()
        if not head:continue
        head_by_pupil[r.leerling]=head
        if head not in subject_info:
            errors.append(f'{r.leerling}: onbekend hoofdvak {head}.')
            continue
        if subject_info[head][0]!=2:
            errors.append(f'{r.leerling}: hoofdvak {head} moet precies 2 aaneengesloten blokken duren.')
        if head in split(r.vakken):
            errors.append(f'{r.leerling}: hoofdvak staat ook bij gewone vakken.')
        if head=='Horeca':
            if 'HACCP' not in subject_info:
                errors.append('HACCP ontbreekt als vak bij hoofdvak Horeca.')
            elif subject_info['HACCP'][0]!=1:
                errors.append('HACCP moet in deze test precies 1 blok duren.')
    if errors:return None,errors
    m=cp_model.CpModel();options=[];reqs={};student_busy={};group_busy={};room_busy={}
    membership={(r.leerling,r.vak):r.praktijkgroep for r in practice.itertuples(index=False)}
    grouped={}
    for r in pupils.itertuples(index=False):
        chosen=split(r.vakken)
        if r.hoofdvak:chosen.append(r.hoofdvak)
        if r.hoofdvak=='Horeca' and 'HACCP' not in chosen:chosen.append('HACCP')
        for subject in chosen:
            if subject not in subject_info:
                errors.append(f'Onbekend vak {subject} voor {r.leerling}');continue
            duration,cap=subject_info[subject]
            if duration not in (1,2,3):errors.append(f'Ongeldige duur {subject}');continue
            req=(r.leerling,subject)
            reqs[req]=[]
            for day in DAYS:
                if day in stage[r.leerling]:continue
                for start in range(1,5-duration):
                    slots=[f'{day}{b}' for b in range(start,start+duration)]
                    if any((r.leerling,s) in fixed_slots for s in slots):continue
                    for teacher,(skills,available) in teachers_info.items():
                        if subject not in skills or any(s not in available or (teacher,s) in occupied_teacher for s in slots):continue
                        for room in sorted(allowed[subject]):
                            if any((room,s) in occupied_room for s in slots):continue
                            var=m.NewBoolVar(f'opt{len(options)}')
                            options.append((var,r.leerling,subject,day,start,duration,teacher,room))
                            reqs[req].append(var)
                            for slot in slots:
                                student_busy.setdefault((r.leerling,slot),[]).append(var)
                                group_busy.setdefault((subject,teacher,room,slot),[]).append(var)
                                room_busy.setdefault((room,slot),[]).append((subject,teacher,var))
                            if (r.leerling,subject) in membership:
                                grouped.setdefault((subject,membership[(r.leerling,subject)],day,start,teacher,room),[]).append((r.leerling,var))
            if not reqs[req]:errors.append(f'Geen mogelijk moment voor {r.leerling}: {subject}')
            else:m.Add(sum(reqs[req])==1)
    if errors:return None,errors
    for vars_ in student_busy.values():m.Add(sum(vars_)<=1)
    # Group active variables permit multiple students in the same class, capped by subject.
    active={}
    for (subject,teacher,room,slot),vars_ in group_busy.items():
        flag=m.NewBoolVar(f'group{len(active)}');active[(subject,teacher,room,slot)]=flag
        m.Add(sum(vars_)<=min(12,subject_info[subject][1])*flag)
        m.Add(sum(vars_)>=flag)
    for teacher in teachers_info:
        for day in DAYS:
            for block in (1,2,3):
                slot=f'{day}{block}'
                m.Add(sum(flag for (subject,t,room,s),flag in active.items() if t==teacher and s==slot)<=1)
    for room in rooms:
        for day in DAYS:
            for block in (1,2,3):
                slot=f'{day}{block}'
                m.Add(sum(flag for (subject,t,rm,s),flag in active.items() if rm==room and s==slot)<=1)
    # Group membership: every pupil assigned to a named group must take identical day/start/teacher/room.
    group_members={}
    for (sid,subject),code in membership.items():group_members.setdefault((subject,code),set()).add(sid)
    for (subject,code),members in group_members.items():
        if len(members)<2:continue
        keys=set(k[2:] for k in grouped if k[0]==subject and k[1]==code)
        for day,start,teacher,room in keys:
            vars_by_student={sid:[] for sid in members}
            for sid,var in grouped.get((subject,code,day,start,teacher,room),[]):vars_by_student[sid].append(var)
            first=members.copy().pop()
            for sid in members-{first}:
                m.Add(sum(vars_by_student[first])==sum(vars_by_student[sid]))
    solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=seconds
    status=solver.Solve(m)
    if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):return None,['Geen passend proefrooster gevonden. Controleer beschikbaarheid, groepen, lokalen en vaste blokken.']
    rows=[]
    for var,sid,subject,day,start,duration,teacher,room in options:
        if solver.Value(var):
            for b in range(start,start+duration):
                lesson_type='Hoofdvak' if head_by_pupil.get(sid)==subject else ('Verplicht HACCP' if subject=='HACCP' and head_by_pupil.get(sid)=='Horeca' else 'Flexibel')
                rows.append([sid,day,b,subject,teacher,room,lesson_type,membership.get((sid,subject),'')])
    for r in avo.itertuples(index=False):rows.append([r.leerling,r.dag,int(r.blok),r.vak,r.docent,r.lokaal,'Vast',''])
    for r in fixed.itertuples(index=False):rows.append([r.leerling,r.dag,int(r.blok),r.activiteit,'','','Vast blok',''])
    for r in pupils.itertuples(index=False):
        for day in DAYS:
            if day in stage[r.leerling]:
                for b in (1,2,3):rows.append([r.leerling,day,b,'Stage','','','Stage',group_codes.get(r.leerling,'')])
    df=pd.DataFrame(rows,columns=['leerling','dag','blok','vak','docent','lokaal','type','groep'])
    df['dag']=pd.Categorical(df.dag,categories=DAYS,ordered=True)
    return df.sort_values(['leerling','dag','blok']).reset_index(drop=True),[]
