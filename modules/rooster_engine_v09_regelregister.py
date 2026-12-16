"""PWF 0.9: harde lokalen en zachte aaneengesloten hoofdvakvoorkeur."""
import pandas as pd
from ortools.sat.python import cp_model
from lokaalregels_v09 import controleer as controleer_lokalen
from regelregister_runtime_v09 import controleer_invoer, RegelregisterFout
DAYS=['Ma','Di','Wo','Do','Vr']
def split(v):return [x.strip() for x in str(v or '').split(',') if x.strip()]
def generate(data,seconds=20):
    try:
        register_errors=controleer_invoer(data)
    except RegelregisterFout as exc:
        return None,[str(exc)]
    if register_errors:return None,register_errors
    allowed,errors=controleer_lokalen(data)
    if errors:return None,errors
    pupils=data['Leerlingen'].copy();teachers=data['Docenten'];subjects=data['Vakken']
    stage_groups=data['Groepsstage'];practice=data['Praktijkgroepen'];avo=data['VasteAVO'];fixed=data['VasteBlokken']
    stage={str(r.leerling):set(split(r.stage)) for r in pupils.itertuples(index=False)}
    group_codes={}
    for r in stage_groups.itertuples(index=False):
        stage[str(r.leerling)]=set(split(r.stagedagen));group_codes[str(r.leerling)]=str(r.stagegroep)
    subject_info={str(r.vak):(int(r.blokken),int(r.max_groep)) for r in subjects.itertuples(index=False)}
    teachers_info={str(r.docent):(set(split(r.vakken)),set(split(r.beschikbaar))) for r in teachers.itertuples(index=False)}
    fixed_slots={(str(r.leerling),f'{r.dag}{r.blok}') for r in fixed.itertuples(index=False)}
    fixed_slots|={(str(r.leerling),f'{r.dag}{r.blok}') for r in avo.itertuples(index=False)}
    occupied_teacher={(str(r.docent),f'{r.dag}{r.blok}') for r in avo.itertuples(index=False)}
    occupied_room={(str(r.lokaal),f'{r.dag}{r.blok}') for r in avo.itertuples(index=False)}
    membership={(str(r.leerling),str(r.vak)):str(r.praktijkgroep) for r in practice.itertuples(index=False)}
    heads={}
    for r in pupils.itertuples(index=False):
        sid=str(r.leerling);head=str(r.hoofdvak).strip()
        if not head:continue
        heads[sid]=head
        if head not in subject_info:errors.append(f'{sid}: onbekend hoofdvak {head}.');continue
        if subject_info[head][0]!=2:errors.append(f'{sid}: hoofdvak {head} vereist twee lesblokken.')
        if head in split(r.vakken):errors.append(f'{sid}: hoofdvak staat ook bij gewone vakken.')
        if head=='Horeca' and ('HACCP' not in subject_info or subject_info['HACCP'][0]!=1):errors.append('HACCP moet als vak van een blok bestaan.')
    if errors:return None,errors
    m=cp_model.CpModel();options=[];requests={};student_busy={};group_busy={};grouped={};head_options={}
    for r in pupils.itertuples(index=False):
        sid=str(r.leerling);chosen=split(r.vakken)
        if sid in heads:chosen.append(heads[sid])
        if heads.get(sid)=='Horeca' and 'HACCP' not in chosen:chosen.append('HACCP')
        for subject in chosen:
            if subject not in subject_info:errors.append(f'{sid}: onbekend vak {subject}.');continue
            duration,cap=subject_info[subject]
            if subject.casefold()=='orgb' and duration!=3:errors.append('ORGB moet 3 aaneengesloten blokken hebben.');continue
            if duration not in (1,2,3):errors.append(f'{subject}: ongeldige duur.');continue
            is_head=heads.get(sid)==subject
            # Hoofdvak: 2 losse blokkeuzes. Alle andere vakken behouden de bestaande duur.
            option_duration=1 if is_head else duration
            req=(sid,subject);requests[req]=[]
            for day in DAYS:
                if day in stage.get(sid,set()):continue
                for start in range(1,5-option_duration):
                    slots=[f'{day}{b}' for b in range(start,start+option_duration)]
                    if any((sid,slot) in fixed_slots for slot in slots):continue
                    for teacher,(skills,available) in teachers_info.items():
                        if subject not in skills or any(slot not in available or (teacher,slot) in occupied_teacher for slot in slots):continue
                        for room in sorted(allowed[subject]):
                            if any((room,slot) in occupied_room for slot in slots):continue
                            var=m.NewBoolVar(f'opt{len(options)}')
                            options.append((var,sid,subject,day,start,option_duration,teacher,room))
                            requests[req].append(var)
                            for slot in slots:
                                student_busy.setdefault((sid,slot),[]).append(var)
                                group_busy.setdefault((subject,teacher,room,slot),[]).append(var)
                            if req in membership:grouped.setdefault((subject,membership[req],day,start,teacher,room),[]).append((sid,var))
                            if is_head:head_options.setdefault(sid,[]).append((var,day,start))
            if not requests[req]:errors.append(f'Geen mogelijk moment voor {sid}: {subject}.')
            else:m.Add(sum(requests[req])==2 if is_head else sum(requests[req])==1)
    if errors:return None,errors
    for values in student_busy.values():m.Add(sum(values)<=1)
    active={}
    for (subject,teacher,room,slot),values in group_busy.items():
        flag=m.NewBoolVar(f'group{len(active)}');active[(subject,teacher,room,slot)]=flag
        m.Add(sum(values)<=min(12,subject_info[subject][1])*flag)
        m.Add(sum(values)>=flag)
    for teacher in teachers_info:
        for day in DAYS:
            for block in (1,2,3):
                slot=f'{day}{block}'
                m.Add(sum(flag for (subject,t,room,s),flag in active.items() if t==teacher and s==slot)<=1)
    for room in data['Lokalen']['lokaal']:
        for day in DAYS:
            for block in (1,2,3):
                slot=f'{day}{block}'
                m.Add(sum(flag for (subject,t,rm,s),flag in active.items() if rm==room and s==slot)<=1)
    group_members={}
    for (sid,subject),code in membership.items():group_members.setdefault((subject,code),set()).add(sid)
    for (subject,code),members in group_members.items():
        if len(members)<2:continue
        keys=set(k[2:] for k in grouped if k[0]==subject and k[1]==code)
        first=sorted(members)[0]
        for day,start,teacher,room in keys:
            by_student={sid:[] for sid in members}
            for sid,var in grouped.get((subject,code,day,start,teacher,room),[]):by_student[sid].append(var)
            for sid in members-{first}:m.Add(sum(by_student[first])==sum(by_student[sid]))
    # ZACHT: beloon hoofdvakparen op dezelfde dag, blok 1+2 of 2+3.
    rewards=[]
    for sid,choices in head_options.items():
        for day in DAYS:
            for start in (1,2):
                left=[v for v,d,b in choices if d==day and b==start]
                right=[v for v,d,b in choices if d==day and b==start+1]
                if not left or not right:continue
                l=m.NewBoolVar(f'head_left_{sid}_{day}_{start}')
                rr=m.NewBoolVar(f'head_right_{sid}_{day}_{start}')
                m.Add(sum(left)>=l);m.Add(sum(left)<=l)
                m.Add(sum(right)>=rr);m.Add(sum(right)<=rr)
                pair=m.NewBoolVar(f'head_pair_{sid}_{day}_{start}')
                m.Add(pair<=l);m.Add(pair<=rr);m.Add(pair>=l+rr-1)
                rewards.append(pair)
    if rewards:m.Maximize(sum(rewards))
    solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=seconds
    status=solver.Solve(m)
    if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):return None,['Geen passend rooster met harde voorwaarden gevonden.']
    rows=[]
    for var,sid,subject,day,start,duration,teacher,room in options:
        if solver.Value(var):
            for block in range(start,start+duration):
                typ='Hoofdvak' if heads.get(sid)==subject else ('Verplicht HACCP' if subject=='HACCP' and heads.get(sid)=='Horeca' else 'Flexibel')
                rows.append([sid,day,block,subject,teacher,room,typ,membership.get((sid,subject),'')])
    for r in avo.itertuples(index=False):rows.append([r.leerling,r.dag,int(r.blok),r.vak,r.docent,r.lokaal,'Vast',''])
    for r in fixed.itertuples(index=False):rows.append([r.leerling,r.dag,int(r.blok),r.activiteit,'','','Vast blok',''])
    for r in pupils.itertuples(index=False):
        sid=str(r.leerling)
        for day in DAYS:
            if day in stage.get(sid,set()):
                for block in (1,2,3):rows.append([sid,day,block,'Stage','','','Stage',group_codes.get(sid,'')])
    result=pd.DataFrame(rows,columns=['leerling','dag','blok','vak','docent','lokaal','type','groep'])
    result['dag']=pd.Categorical(result.dag,categories=DAYS,ordered=True)
    return result.sort_values(['leerling','dag','blok']).reset_index(drop=True),[]
