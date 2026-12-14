"""Harde vak-lokaaltoewijzing. Zonder expliciete Ja geen toegang."""
def controleer(data):
    errors=[]
    if 'Lokaalregels' not in data:return {},['Tabblad Lokaalregels ontbreekt.']
    frame=data['Lokaalregels'];required={'vak','lokaal','toegestaan'}
    if not required.issubset(frame.columns):return {},['Ontbrekende kolommen in Lokaalregels.']
    subjects=set(data['Vakken']['vak'].astype(str));rooms=set(data['Lokalen']['lokaal'].astype(str))
    mapping={v:set() for v in subjects};seen=set()
    for i,r in enumerate(frame.to_dict('records'),2):
        vak=str(r['vak']).strip();room=str(r['lokaal']).strip();flag=str(r['toegestaan']).strip().lower()
        if vak not in subjects:errors.append(f'Lokaalregels rij {i}: onbekend vak {vak}.')
        if room not in rooms:errors.append(f'Lokaalregels rij {i}: onbekend lokaal {room}.')
        if flag not in ('ja','nee'):errors.append(f'Lokaalregels rij {i}: gebruik Ja of Nee.')
        if (vak,room) in seen:errors.append(f'Lokaalregels rij {i}: dubbele combinatie.')
        seen.add((vak,room))
        if vak in mapping and room in rooms and flag=='ja':mapping[vak].add(room)
    for vak,rs in mapping.items():
        if not rs:errors.append(f'Vak {vak} heeft geen toegestaan lokaal.')
    for i,r in enumerate(data['VasteAVO'].to_dict('records'),2):
        if str(r['lokaal']) not in mapping.get(str(r['vak']),set()):
            errors.append(f'VasteAVO rij {i}: lokaal {r["lokaal"]} is niet geschikt voor {r["vak"]}.')
    return mapping,errors
