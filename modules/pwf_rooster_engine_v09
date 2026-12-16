"""One CP-SAT entrypoint for PWF v0.9 (isolated test mode).

Every individual choice is represented by an event-block; none is dropped.
A fully verified school timetable also requires class, stage and fixed lessons.
Unsupported input is rejected, never silently ignored.
"""
from collections import Counter,defaultdict
import pandas as pd
from pwf_vakkeuzes_v09 import lees_vakbehoefte,_text
from pwf_regelcontrole_v09 import validate,DAYS

BLOCKS=(1,2,3)

def _split(x):return [v.strip() for v in _text(x).split(',') if v.strip()]

def _slots(teacher):
    out=set()
    for token in _split(teacher):
        if len(token)>=3 and token[:2] in DAYS and token[2:].isdigit() and int(token[2:]) in BLOCKS:
            out.add((token[:2],int(token[2:])))
    return out

def _stage_days(person,data):
    stage=set(_split(person.get('stage','')))
    if 'Groepsstage' in data:
        for row in data['Groepsstage'].to_dict('records'):
            if _text(row.get('leerling'))==_text(person['leerling']):stage.update(_split(row.get('stagedagen','')))
    return stage

def generate(data,seconds=30):
    """Returns (DataFrame|None, issues). No schedule if any required input is missing."""
    errors=validate(data)
    if errors:return None,errors
    people,needs=lees_vakbehoefte(data)
    # AVO and classes 1/2 must be modeled as events, not individual requests.
    if any(_text(p['leerjaar'])=='3' for p in people.values()):
        if 'VasteAVO' not in data or data['VasteAVO'].empty:
            return None,['Gezamenlijke AVO voor leerjaar 3 is nog niet vastgelegd; geen volledig rooster vrijgegeven.']
        return None,['AVO-klasgebeurtenissen zijn nog niet geïntegreerd in deze CP-SAT-kern. Geen rooster vrijgegeven.']
    if any(_text(p['leerjaar']) in ('1','2') for p in people.values()):
        return None,['Klassenlessen 1/2 zijn nog niet geïntegreerd; geen volledig rooster vrijgegeven.']
    if 'VasteLesmomenten' in data and not data['VasteLesmomenten'].empty:
        return None,['VasteLesmomenten moeten nog als harde boekingen worden toegevoegd; geen rooster vrijgegeven.']
    if 'VasteBlokken' in data and not data['VasteBlokken'].empty:
        return None,['VasteBlokken moeten nog als harde boekingen worden toegevoegd; geen rooster vrijgegeven.']
    if 'Praktijkgroepen' in data and not data['Praktijkgroepen'].empty:
        return None,['Bestaande praktijkgroepen moeten nog als gedeelde lesgebeurtenissen worden verwerkt; geen rooster vrijgegeven.']
    if 'Groepsstage' in data and not data['Groepsstage'].empty:
        return None,['Groepsstage en stagecapaciteit vereisen groepsvalidatie; geen rooster vrijgegeven.']
    if any(_text(p.get('hoofdvak','')) for p in people.values()):
        return None,['Hoofdvak/HACCP-afspraken vereisen afzonderlijke validatie; geen rooster vrijgegeven.']
    if any(vak.casefold()=='orgb' for _,vak in needs):
        return None,['ORGB vereist drie aaneengesloten blokken met dezelfde docent en hetzelfde lokaal; model nog niet vrijgegeven.']
    try:
        from ortools.sat.python import cp_model
    except ImportError:
        return None,['OR-Tools ontbreekt. Controleer requirements.txt.']
    teachers={_text(r['docent']):r for r in data['Docenten'].to_dict('records')}
    rooms={_text(r['lokaal']) for r in data['Lokalen'].to_dict('records')}
    allowed={(_text(r['vak']),_text(r['lokaal'])) for r in data['Lokaalregels'].to_dict('records') if _text(r['toegestaan']).casefold()=='ja'}
    maxgroup={_text(r['vak']):int(r['max_groep']) for r in data['Vakken'].to_dict('records')}
    model=cp_model.CpModel()
    pupil_busy=defaultdict(list);teacher_busy=defaultdict(list);room_busy=defaultdict(list)
    events=[]
    # A single-student event is intentionally used only for an isolated test.
    # It must not be advertised as a realistic practice-group school timetable.
    for (sid,vak),count in sorted(needs.items()):
        for ordinal in range(count):
            candidates=[]
            for teacher,t in teachers.items():
                if vak not in _split(t.get('vakken','')):continue
                for day,block in sorted(_slots(t.get('beschikbaar',''))):
                    if day in _stage_days(people[sid],data):continue
                    for room in sorted(rooms):
                        if (vak,room) not in allowed:continue
                        var=model.NewBoolVar(f'choice_{len(events)}_{len(candidates)}')
                        candidates.append((var,day,block,teacher,room))
                        pupil_busy[(sid,day,block)].append(var)
                        teacher_busy[(teacher,day,block)].append(var)
                        room_busy[(room,day,block)].append(var)
            if not candidates:return None,[f'{sid}: geen haalbare kandidaat voor {vak} (blok {ordinal+1}).']
            model.AddExactlyOne([c[0] for c in candidates])
            events.append((sid,vak,ordinal,candidates))
    for groups in (pupil_busy,teacher_busy,room_busy):
        for vars_ in groups.values():model.AddAtMostOne(vars_)
    solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=float(seconds)
    status=solver.Solve(model)
    if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):return None,['Geen volledig conflictvrij proefrooster gevonden.']
    rows=[]
    for sid,vak,ordinal,candidates in events:
        selected=[(day,block,teacher,room) for var,day,block,teacher,room in candidates if solver.Value(var)]
        if len(selected)!=1:return None,['Interne fout: onvolledige lesboekingen.']
        day,block,teacher,room=selected[0]
        rows.append([sid,day,block,vak,teacher,room,'Keuze',''])
    out=pd.DataFrame(rows,columns=['leerling','dag','blok','vak','docent','lokaal','type','groep'])
    observed=Counter((r['leerling'],r['vak']) for r in out.to_dict('records'))
    if observed!=needs:return None,['Lesblokcontrole mislukt: ingeplande blokken wijken af van de vakkeuzes.']
    return out,[]
