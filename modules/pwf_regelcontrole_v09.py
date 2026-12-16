"""Fail-closed input validation. The register is the policy source, not free-text parsing."""
import pandas as pd
from pwf_vakkeuzes_v09 import InvoerFout,lees_vakbehoefte,_text

REQUIRED_IDS={'H-K12-01','H-VAK-01','H-HOOFD-01','H-ORGB-01'}
DAYS=('Ma','Di','Wo','Do','Vr')

def validate(data):
    issues=[]
    if 'Regelregister' not in data:return ['Regelregister ontbreekt.']
    reg=data['Regelregister']
    code=next((x for x in ('Regel-ID','Regelcode') if x in reg),None)
    if not code:return ['Regelregister mist Regel-ID.']
    ids=[_text(x) for x in reg[code] if _text(x)]
    if len(ids)!=len(set(ids)):issues.append('Dubbele regelcodes in Regelregister.')
    issues += ['Regel ontbreekt: '+x for x in sorted(REQUIRED_IDS-set(ids))]
    if 'Type' in reg:
        # Do not silently ignore new hard rules. They require explicit engine support.
        known={'H-K12-01','H-VAK-01','H-HOOFD-01','H-ORGB-01'}
        unknown=[_text(r[code]) for r in reg.to_dict('records') if _text(r.get('Type','')).casefold()=='hard' and _text(r[code]) not in known]
        if unknown:issues.append('Nog niet ondersteunde harde regelcodes: '+', '.join(unknown))
    try:people,requirements=lees_vakbehoefte(data)
    except InvoerFout as exc:issues.append(str(exc));return issues
    if not requirements:issues.append('Geen lesblokverzoeken.')
    if 'Vakken' not in data or 'Docenten' not in data or 'Lokaalregels' not in data or 'Lokalen' not in data:
        return issues+['Vakken, Docenten, Lokaalregels en Lokalen zijn verplicht.']
    vakken={_text(r['vak']):r for r in data['Vakken'].to_dict('records')}
    teachers={_text(r['docent']):r for r in data['Docenten'].to_dict('records')}
    rooms={_text(r['lokaal']) for r in data['Lokalen'].to_dict('records')}
    allowed={(_text(r['vak']),_text(r['lokaal'])) for r in data['Lokaalregels'].to_dict('records') if _text(r['toegestaan']).casefold()=='ja'}
    for vak in sorted({v for _,v in requirements}):
        if vak not in vakken:issues.append('Vak ontbreekt in Vakken: '+vak)
        if not any(vak in [_text(x) for x in _text(t.get('vakken','')).split(',')] for t in teachers.values()):issues.append('Geen bevoegde docent voor '+vak)
        if not any(v==vak and room in rooms for v,room in allowed):issues.append('Geen toegestaan bestaand lokaal voor '+vak)
    for sid,person in people.items():
        stage=_text(person.get('stage',''))
        if _text(person.get('leerjaar','')) in ('3','4','5') and not stage:
            issues.append(f'{sid}: stagedagen ontbreken; geen veilige beschikbaarheidsberekening mogelijk.')
    if 'Groepsstage' in data and not data['Groepsstage'].empty:
        for row in data['Groepsstage'].to_dict('records'):
            if _text(row.get('leerling')) not in people:issues.append('Groepsstage bevat onbekende leerlingcode.')
    if 'Praktijkgroepen' in data and not data['Praktijkgroepen'].empty:
        for row in data['Praktijkgroepen'].to_dict('records'):
            if _text(row.get('leerling')) not in people:issues.append('Praktijkgroepen bevat onbekende leerlingcode.')
    # Without full class-3 AVO and stage input, no complete timetable can be claimed.
    for cls in {_text(p['klas']) for p in people.values() if _text(p['leerjaar'])=='3'}:
        if not cls:issues.append('Leerling klas 3 mist klascode.')
    return list(dict.fromkeys(issues))
