"""Maatwerkberekening met behoud van alle harde regels.

De bestaande solver wordt herhaald met een beperkte set flexibele lesverzoeken.
Vaste lessen, stage en hoofdvakken worden nooit automatisch verwijderd.
Geen garantie op globaal optimale selectie: dit is een gecontroleerde heuristiek.
"""
from collections import defaultdict
import pandas as pd
from rooster_met_vaste_lessen_v09 import generate_met_vaste_lessen

COLUMNS=['Leerling','Vak','Probleem','Mogelijk alternatief','Status','Prioriteit']

def _split(v):return [x.strip() for x in str(v or '').split(',') if x.strip()]

def _alternatief(data,sid,vak,rooster=None):
    """Conservatieve kandidaatcheck, geen gegarandeerd vrij rooster."""
    from collections import defaultdict
    student_rows=data['Leerlingen']
    matched=student_rows[student_rows['leerling'].astype(str).eq(str(sid))]
    if matched.empty:return 'Leerling niet gevonden; handmatig onderzoeken'
    pupil=matched.iloc[0]
    stagedays=set(_split(pupil.get('stage','')))
    for row in data['Groepsstage'].to_dict('records'):
        if str(row.get('leerling'))==str(sid):
            stagedays=set(_split(row.get('stagedagen','')))
    vakrows=data['Vakken'][data['Vakken']['vak'].astype(str).eq(str(vak))]
    if vakrows.empty:return 'Vakduur onbekend; handmatig onderzoeken'
    try:duration=int(vakrows.iloc[0]['blokken'])
    except (ValueError,TypeError):return 'Ongeldige vakduur; handmatig onderzoeken'
    if duration not in (1,2,3):return 'Vakduur buiten 1-3 blokken; handmatig onderzoeken'
    rooms=set()
    if 'Lokaalregels' in data:
        for row in data['Lokaalregels'].to_dict('records'):
            if str(row.get('vak'))==vak and str(row.get('toegestaan','')).strip().lower()=='ja':
                rooms.add(str(row.get('lokaal','')).strip())
    if not rooms:return 'Geen geschikt lokaal voor dit vak; overleg over maatwerk'
    fixed_slots=set()
    for tab in ('VasteAVO','VasteBlokken'):
        if tab in data:
            for row in data[tab].to_dict('records'):
                if str(row.get('leerling'))==str(sid):
                    try:fixed_slots.add((str(row.get('dag')),int(row.get('blok'))))
                    except (ValueError,TypeError):pass
    if 'VasteLesmomenten' in data and 'klas' in pupil.index:
        for row in data['VasteLesmomenten'].to_dict('records'):
            if str(row.get('klas'))!=str(pupil['klas']):continue
            try:
                start=int(row.get('startblok'));count=int(row.get('aantal_blokken'))
                fixed_slots.update((str(row.get('dag')),b) for b in range(start,start+count))
            except (ValueError,TypeError):pass
    # Het bestaande deelrooster is de bron voor bezette leerling-, docent- en lokaalblokken.
    occupied_student=set();occupied_teacher=set();occupied_room=set()
    if rooster is not None:
        for row in rooster.to_dict('records'):
            day=str(row.get('dag'));block=int(row.get('blok'))
            if str(row.get('leerling'))==str(sid):occupied_student.add((day,block))
            if str(row.get('docent','')):occupied_teacher.add((str(row['docent']),day,block))
            if str(row.get('lokaal','')):occupied_room.add((str(row['lokaal']),day,block))
    suggestions=[]
    for teacher in data['Docenten'].to_dict('records'):
        if vak not in _split(teacher.get('vakken','')):continue
        available=set(_split(teacher.get('beschikbaar','')))
        for day in ('Ma','Di','Wo','Do','Vr'):
            if day in stagedays:continue
            for first in range(1,5-duration):
                blocks=range(first,first+duration)
                if any(f'{day}{b}' not in available for b in blocks):continue
                if any((day,b) in fixed_slots or (day,b) in occupied_student for b in blocks):continue
                if any((str(teacher['docent']),day,b) in occupied_teacher for b in blocks):continue
                candidate_rooms=[room for room in sorted(rooms) if all((room,day,b) not in occupied_room for b in blocks)]
                if not candidate_rooms:continue
                suggestions.append(f'{day} blok {first}-{first+duration-1} met {teacher["docent"]} in {candidate_rooms[0]}')
    if suggestions:
        return ('Onderzoek '+', '.join(sorted(set(suggestions))[:3])+
                '; docent-, lokaal- en groepsbezetting nog niet bevestigd')
    return ('Geen passend kandidaatmoment buiten stage met '+str(duration)+
            ' aaneengesloten blokken en geschikte lokalen; overleg over maatwerk')

def genereer_maatwerk(data,seconds=20,max_pogingen=30):
    """Return (rooster of None, puzzelpunten DataFrame, meldingen).

    Laat uitsluitend gewone vakverzoeken vervallen; vaste lesmomenten, AVO,
    hoofdvakken en stage blijven hard. Groepsleden worden gezamenlijk behandeld.
    """
    current={k:v.copy() for k,v in data.items()}
    pupils=current['Leerlingen'].copy()
    if 'leerling' not in pupils or 'vakken' not in pupils:
        return None,pd.DataFrame(columns=COLUMNS),['Leerlingen mist leerling of vakken.'],None
    # Groepsverzoeken worden als één eenheid weggelaten om groepsintegriteit te behouden.
    membership=defaultdict(set)
    for r in current['Praktijkgroepen'].to_dict('records'):
        membership[(str(r['vak']),str(r['praktijkgroep']))].add(str(r['leerling']))
    requests=[];covered=set()
    for (vak,groep),ids in sorted(membership.items()):
        valid={sid for sid in ids if any(vak in _split(r['vakken']) for r in pupils.to_dict('records') if str(r['leerling'])==sid)}
        if valid:
            requests.append((vak,tuple(sorted(valid)),groep))
            covered.update((sid,vak) for sid in valid)
    for r in pupils.to_dict('records'):
        for vak in _split(r['vakken']):
            if (str(r['leerling']),vak) not in covered:requests.append((vak,(str(r['leerling']),),''))
    # Eerst een strikt rooster proberen.
    roster,errors=generate_met_vaste_lessen(current,seconds=seconds)
    if roster is not None and not errors:return roster,pd.DataFrame(columns=COLUMNS),[],current
    skipped=[]
    # Alleen gewone flexibele vakverzoeken mogen wijken, met expliciete registratie.
    # Bij mislukking wordt een verzoek verwijderd en opnieuw doorgerekend.
    for vak,ids,group in sorted(requests,key=lambda x:(len(x[1]),x[0]))[:max_pogingen]:
        changed=False
        for sid in ids:
            mask=pupils['leerling'].astype(str).eq(sid)
            if not mask.any():continue
            old=str(pupils.loc[mask,'vakken'].iloc[0]);new=','.join(v for v in _split(old) if v!=vak)
            if new!=old:pupils.loc[mask,'vakken']=new;changed=True
        if not changed:continue
        skipped.append((vak,ids,group))
        current['Leerlingen']=pupils.copy()
        roster,errors=generate_met_vaste_lessen(current,seconds=seconds)
        if roster is not None and not errors:break
    if roster is None or errors:
        return None,pd.DataFrame(columns=COLUMNS),['Zelfs met flexibele vakken uitgesteld geen geldig rooster. Harde regels niet versoepeld.']+(errors or []),None
    puzzles=[]
    for vak,ids,group in skipped:
        for sid in ids:
            puzzles.append([sid,vak,'Gewenst vak niet geplaatst; capaciteit, stage of beschikbaarheid onderzoeken',
                            _alternatief(data,sid,vak,roster),'Open - handmatig beoordelen','Gewenst vak'])
    return roster,pd.DataFrame(puzzles,columns=COLUMNS),['Maatwerkrooster is gedeeltelijk; onopgeloste vakken zijn expliciet geregistreerd.'],current
