"""Extra controle voor voorlopige Presentis-export, zonder mutatie van rooster."""
from collections import defaultdict

def split_csv(value):
    return [x.strip() for x in str(value or '').split(',') if x.strip()]

def controleer(rooster, data):
    fouten=[]; waarschuwingen=[]
    vereist={'leerling','dag','blok','vak','docent','lokaal','type','groep'}
    if not vereist.issubset(rooster.columns):
        return ['Ontbrekende roosterkolommen: '+', '.join(sorted(vereist-set(rooster.columns)))],[]
    rows=rooster.to_dict('records')
    leerlingen=data['Leerlingen'].to_dict('records')
    stage={str(p['leerling']):set(split_csv(p.get('stage',''))) for p in leerlingen}
    for p in data['Groepsstage'].to_dict('records'):
        stage[str(p['leerling'])]=set(split_csv(p.get('stagedagen','')))
    pupil_slots=set(); teacher_slots=defaultdict(set); room_slots=defaultdict(set)
    lessons=defaultdict(list)
    for n,r in enumerate(rows,2):
        sid=str(r['leerling']);day=str(r['dag']);block=str(r['blok']);kind=str(r['type'])
        key=(sid,day,block)
        if key in pupil_slots:fouten.append(f'Rij {n}: leerling {sid} dubbel geboekt ({day}, blok {block}).')
        pupil_slots.add(key)
        if kind=='Stage':continue
        if day in stage.get(sid,set()):fouten.append(f'Rij {n}: les voor {sid} tijdens stage ({day}).')
        if kind=='Vast blok':continue
        subject=str(r['vak']);teacher=str(r['docent']);room=str(r['lokaal']);group=str(r['groep'])
        if not teacher or not room:fouten.append(f'Rij {n}: docent of lokaal ontbreekt voor {sid}.')
        identity=(subject,group,teacher,room)
        if teacher:teacher_slots[(day,block,teacher)].add(identity)
        if room:room_slots[(day,block,room)].add(identity)
        lessons[(sid,subject)].append((day,int(block)))
    for (day,block,teacher),ids in teacher_slots.items():
        if len(ids)>1:fouten.append(f'Docent {teacher} heeft meerdere verschillende lessen op {day} blok {block}.')
    for (day,block,room),ids in room_slots.items():
        if len(ids)>1:fouten.append(f'Lokaal {room} heeft meerdere verschillende lessen op {day} blok {block}.')
    subjects={str(r['vak']):int(r['max_groep']) for r in data['Vakken'].to_dict('records')}
    groups=defaultdict(set)
    for r in rows:
        if r['type'] not in ('Stage','Vast blok') and str(r['groep']):
            groups[(r['dag'],r['blok'],r['vak'],r['groep'],r['docent'],r['lokaal'])].add(r['leerling'])
    for (day,block,subject,group,teacher,room),members in groups.items():
        cap=min(12,subjects.get(str(subject),12))
        if len(members)>cap:fouten.append(f'Groep {group} ({subject}) heeft {len(members)} leerlingen, maximum {cap}.')
    for p in leerlingen:
        sid=str(p['leerling']);head=str(p.get('hoofdvak','')).strip()
        required=set(split_csv(p.get('vakken','')))
        if head:required.add(head)
        if head=='Horeca':required.add('HACCP')
        for subject in required:
            if not lessons.get((sid,subject)):
                fouten.append(f'{sid}: verplicht vak {subject} ontbreekt.')
        if head:
            slots=lessons.get((sid,head),[])
            if len(slots)!=2 or slots[0][0]!=slots[1][0] or abs(slots[0][1]-slots[1][1])!=1:
                fouten.append(f'{sid}: hoofdvak {head} is niet twee aaneengesloten blokken.')
    excluded=sum(r['type'] in ('Stage','Vast blok') for r in rows)
    waarschuwingen.append(f'{excluded} stage- en vaste-blokregels worden niet opgenomen in de CSV.')
    waarschuwingen.append('Controleer vóór productie dat Presentis stage behoudt en het CSV-importformaat ondersteunt.')
    return sorted(set(fouten)),waarschuwingen
