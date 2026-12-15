"""PWF 0.9 stap 3C-3B: reserveer vaste lesmomenten vóór OR-Tools.

Invoer: tabblad VasteLesmomenten met klas,vak,dag,startblok,aantal_blokken,docent,lokaal.
Dit is een harde reservering: alle leerlingen van de klas krijgen dezelfde les.
"""
import pandas as pd

DAGEN={'Ma','Di','Wo','Do','Vr'}
KOLOMMEN=['klas','vak','dag','startblok','aantal_blokken','docent','lokaal']

def _lijst(value):
    return [s.strip() for s in str(value).split(',') if s.strip()]

def voorbereiden(data):
    if 'VasteLesmomenten' not in data:
        return None,['Tabblad VasteLesmomenten ontbreekt.']
    missing=[c for c in KOLOMMEN if c not in data['VasteLesmomenten'].columns]
    if missing:return None,['VasteLesmomenten mist kolommen: '+', '.join(missing)]
    required=['Leerlingen','Vakken','Docenten','Lokalen','VasteAVO','VasteBlokken','Groepsstage']
    absent=[k for k in required if k not in data]
    if absent:return None,['Ontbrekende tabbladen: '+', '.join(absent)]
    pupils=data['Leerlingen'].copy()
    if 'klas' not in pupils.columns:return None,['Leerlingen mist kolom klas.']
    pupils['leerling']=pupils['leerling'].astype(str).str.strip()
    pupils['klas']=pupils['klas'].astype(str).str.strip()
    teachers={str(r.docent):(set(_lijst(r.vakken)),set(_lijst(r.beschikbaar))) for r in data['Docenten'].itertuples(index=False)}
    durations={str(r.vak):int(r.blokken) for r in data['Vakken'].itertuples(index=False)}
    caps={str(r.vak):int(r.max_groep) for r in data['Vakken'].itertuples(index=False)}
    rooms=set(data['Lokalen']['lokaal'].astype(str))
    stage={str(r.leerling):set(_lijst(r.stage)) for r in pupils.itertuples(index=False)}
    for r in data['Groepsstage'].itertuples(index=False):stage[str(r.leerling)]=set(_lijst(r.stagedagen))
    occupied_pupil=set();occupied_teacher={};occupied_room={}
    for tab in ('VasteAVO','VasteBlokken'):
        for r in data[tab].itertuples(index=False):
            key=(str(r.leerling),str(r.dag),int(r.blok))
            occupied_pupil.add(key)
            if tab=='VasteAVO':
                occupied_teacher[(str(r.docent),str(r.dag),int(r.blok))]=(str(r.vak),str(r.lokaal))
                occupied_room[(str(r.lokaal),str(r.dag),int(r.blok))]=(str(r.vak),str(r.docent))
    errors=[];add=[];assigned=set()
    for i,r in enumerate(data['VasteLesmomenten'].to_dict('records'),2):
        cls=str(r['klas']).strip();vak=str(r['vak']).strip();day=str(r['dag']).strip()
        teacher=str(r['docent']).strip();room=str(r['lokaal']).strip()
        members=pupils[pupils.klas.eq(cls)]
        if members.empty:errors.append(f'Rij {i}: klas {cls} heeft geen leerlingen.');continue
        try:start=int(r['startblok']);count=int(r['aantal_blokken'])
        except (ValueError,TypeError):errors.append(f'Rij {i}: startblok/aantal_blokken moet een getal zijn.');continue
        if day not in DAGEN or start not in (1,2,3) or count not in (1,2,3) or start+count>4:
            errors.append(f'Rij {i}: lesblokken moeten aaneengesloten binnen één schooldag vallen.');continue
        if vak not in durations:errors.append(f'Rij {i}: onbekend vak {vak}.');continue
        if durations[vak]!=count:errors.append(f'Rij {i}: {vak} duurt volgens Vakken {durations[vak]} blok(ken), niet {count}.')
        if len(members)>min(12,caps[vak]):errors.append(f'Rij {i}: klas {cls} heeft {len(members)} leerlingen, maximum {min(12,caps[vak])} voor {vak}.')
        if teacher not in teachers:errors.append(f'Rij {i}: onbekende docent {teacher}.')
        elif vak not in teachers[teacher][0]:errors.append(f'Rij {i}: {teacher} mag {vak} niet geven volgens Docenten.')
        if room not in rooms:errors.append(f'Rij {i}: onbekend lokaal {room}.')
        if 'Lokaalregels' in data:
            allowed=data['Lokaalregels']
            yes=allowed[(allowed['vak'].astype(str)==vak)&(allowed['lokaal'].astype(str)==room)&(allowed['toegestaan'].astype(str).str.lower()=='ja')]
            if yes.empty:errors.append(f'Rij {i}: lokaal {room} is niet toegestaan voor {vak}.')
        for block in range(start,start+count):
            slot=f'{day}{block}'
            if teacher in teachers and slot not in teachers[teacher][1]:errors.append(f'Rij {i}: {teacher} niet beschikbaar op {slot}.')
            if (teacher,day,block) in occupied_teacher:errors.append(f'Rij {i}: docent {teacher} dubbel op {slot}.')
            if (room,day,block) in occupied_room:errors.append(f'Rij {i}: lokaal {room} dubbel op {slot}.')
            occupied_teacher[(teacher,day,block)]=(vak,room)
            occupied_room[(room,day,block)]=(vak,teacher)
            for sid in members['leerling']:
                if day in stage.get(sid,set()):errors.append(f'Rij {i}: {sid} heeft stage op {day}.')
                if (sid,day,block) in occupied_pupil:errors.append(f'Rij {i}: {sid} dubbel geboekt op {slot}.')
                occupied_pupil.add((sid,day,block))
                add.append({'leerling':sid,'dag':day,'blok':block,'vak':vak,'docent':teacher,'lokaal':room})
        for sid in members['leerling']:
            if (sid,vak) in assigned:errors.append(f'Rij {i}: {sid} heeft {vak} meerdere keren als vast vak.')
            assigned.add((sid,vak))
            row=pupils[pupils.leerling.eq(sid)].iloc[0]
            if vak in _lijst(row.vakken):
                pupils.loc[pupils.leerling.eq(sid),'vakken']=','.join(x for x in _lijst(row.vakken) if x!=vak)
            elif str(row.hoofdvak).strip()==vak:
                errors.append(f'Rij {i}: hoofdvak {vak} kan niet als vast lesmoment worden verwerkt; hoofdvakregeling behouden.')
            else:
                # AVO and other class subjects may be mandatory even when not listed in vakken.
                pass
    if errors:return None,list(dict.fromkeys(errors))
    result=dict(data)
    result['Leerlingen']=pupils
    result['VasteAVO']=pd.concat([data['VasteAVO'],pd.DataFrame(add,columns=['leerling','dag','blok','vak','docent','lokaal'])],ignore_index=True)
    return result,[]
