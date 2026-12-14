"""PWF 0.9 stap 3C-1: plan gezamenlijke klas-3-AVO met OR-Tools.

Wraps the existing roster_engine_v06.generate, leaving that engine unchanged.
"""
import pandas as pd
from ortools.sat.python import cp_model
from rooster_engine_v06 import generate

DAYS = ['Ma','Di','Wo','Do','Vr']

def tokens(value):
    return [s.strip() for s in str(value).split(',') if s.strip()]

def plan_avo(data, seconds=15):
    """Return (new_data, messages) with fixed AVO rows for every class-3 pupil."""
    required = {'Leerlingen','Klassen','Docenten','Lokalen','Groepsstage','VasteAVO','VasteBlokken'}
    missing = required-set(data)
    if missing:
        return None,['Ontbrekende tabbladen: '+', '.join(sorted(missing))]
    students = data['Leerlingen'].copy()
    if 'klas' not in students:
        return None,["Tabblad Leerlingen heeft een kolom 'klas' nodig voor gezamenlijke AVO."]
    class_rules = data['Klassen']
    teachers = data['Docenten']
    rooms = data['Lokalen']
    old_avo = data['VasteAVO'].copy()
    fixed = data['VasteBlokken']
    stage = {str(r.leerling):set(tokens(r.stage)) for r in students.itertuples(index=False)}
    for r in data['Groepsstage'].itertuples(index=False):
        stage[str(r.leerling)] = set(tokens(r.stagedagen))
    classes={}
    for r in students.itertuples(index=False):
        try:year=int(r.leerjaar)
        except (ValueError,TypeError):return None,[f'{r.leerling}: ongeldig leerjaar.']
        if year==3:
            code=str(r.klas).strip()
            if not code:return None,[f'{r.leerling}: klascode ontbreekt.']
            classes.setdefault(code,[]).append(str(r.leerling))
    if not classes:
        return data.copy(),[]
    rules={str(r.klas).strip():r for r in class_rules.itertuples(index=False)}
    errors=[]
    for code,members in classes.items():
        if code not in rules:
            errors.append(f'Klas {code} ontbreekt in tabblad Klassen.')
            continue
        rule=rules[code]
        if int(rule.avo_blokken_per_week)!=3 or int(rule.max_avo_per_dag)>2:
            errors.append(f'Klas {code}: verwacht 3 AVO-blokken en maximaal 2 per dag.')
        if len(members)!=len(set(members)):
            errors.append(f'Klas {code}: dubbele leerlingcode.')
    if errors:return None,errors
    # Existing fixed AVO is supported only if already synchronized per class.
    occupied_pupil={(str(r.leerling),str(r.dag),int(r.blok)) for r in fixed.itertuples(index=False)}
    existing={}
    for r in old_avo.itertuples(index=False):
        occupied_pupil.add((str(r.leerling),str(r.dag),int(r.blok)))
        if str(r.vak).strip()=='AVO':
            existing.setdefault(str(r.leerling),set()).add((str(r.dag),int(r.blok),str(r.docent),str(r.lokaal)))
    for code,members in classes.items():
        if any(existing.get(sid) for sid in members):
            return None,[f'Klas {code}: bestaande vaste AVO aanwezig. Verwijder deze eerst uit VasteAVO om dubbele AVO te voorkomen.']
    occupied_teacher={(str(r.docent),str(r.dag),int(r.blok)) for r in old_avo.itertuples(index=False)}
    occupied_room={(str(r.lokaal),str(r.dag),int(r.blok)) for r in old_avo.itertuples(index=False)}
    available_teachers={str(r.docent):set(tokens(r.beschikbaar)) for r in teachers.itertuples(index=False)
                        if 'AVO' in tokens(r.vakken)}
    room_codes=[str(r.lokaal).strip() for r in rooms.itertuples(index=False) if str(r.lokaal).strip()]
    if not available_teachers:return None,['Geen docent met vak AVO gevonden.']
    if not room_codes:return None,['Geen lokaal beschikbaar.']
    model=cp_model.CpModel()
    vars_by_class={};resource_teacher={};resource_room={};choices=[]
    for code,members in classes.items():
        vars_by_class[code]=[]
        for day in DAYS:
            if any(day in stage.get(sid,set()) for sid in members):continue
            for block in (1,2,3):
                if any((sid,day,block) in occupied_pupil for sid in members):continue
                slot=f'{day}{block}'
                for teacher,availability in available_teachers.items():
                    if slot not in availability or (teacher,day,block) in occupied_teacher:continue
                    for room in room_codes:
                        if (room,day,block) in occupied_room:continue
                        var=model.NewBoolVar(f'avo_{len(choices)}')
                        choices.append((var,code,day,block,teacher,room))
                        vars_by_class[code].append(var)
                        resource_teacher.setdefault((teacher,day,block),[]).append(var)
                        resource_room.setdefault((room,day,block),[]).append(var)
        if not vars_by_class[code]:errors.append(f'Klas {code}: geen gezamenlijk AVO-moment beschikbaar.')
    if errors:return None,errors
    for code,vs in vars_by_class.items():
        model.Add(sum(vs)==3)
        for day in DAYS:
            model.Add(sum(v for v,c,d,b,t,r in choices if c==code and d==day)<=2)
    for bucket in list(resource_teacher.values())+list(resource_room.values()):
        model.Add(sum(bucket)<=1)
    solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=seconds
    status=solver.Solve(model)
    if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):
        return None,['Geen haalbare gezamenlijke AVO-indeling voor klas 3 gevonden. Controleer stage, docentbeschikbaarheid en lokalen.']
    rows=[]
    for var,code,day,block,teacher,room in choices:
        if solver.Value(var):
            for sid in classes[code]:
                rows.append({'leerling':sid,'dag':day,'blok':block,'vak':'AVO','docent':teacher,'lokaal':room})
    result=dict(data)
    result['VasteAVO']=pd.concat([old_avo,pd.DataFrame(rows,columns=['leerling','dag','blok','vak','docent','lokaal'])],ignore_index=True)
    return result,[]

def generate_met_avo(data,seconds=30):
    prepared,errors=plan_avo(data)
    if errors:return None,errors
    return generate(prepared,seconds=seconds)
