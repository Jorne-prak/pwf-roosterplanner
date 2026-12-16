"""Fail-closed register bridge for PWF v0.9.
Reads only the Excel register; never substitutes legacy Roosterregels.
"""
from collections import Counter

class RegelregisterFout(ValueError):pass

RULES={'H-ORGB-01':('orgb','3','aaneengesloten'),
       'H-K12-01':('klas','1','2'),
       'H-VAK-01':('1','lesblok'),
       'H-HOOFD-01':('2','blok')}

def lees_regels(data):
    if 'Regelregister' not in data:raise RegelregisterFout('Tabblad Regelregister ontbreekt.')
    df=data['Regelregister'].fillna('')
    columns=list(df.columns)
    idcol=next((x for x in ('Regel-ID','Regelcode','Regelcode / ID') if x in columns),None)
    if idcol is None:raise RegelregisterFout('Regelregister mist Regel-ID.')
    description=next((x for x in ('Regel / afspraak','Omschrijving','Regel') if x in columns),None)
    if description is None:raise RegelregisterFout('Regelregister mist een omschrijvingskolom.')
    ids=[str(x).strip() for x in df[idcol] if str(x).strip()]
    dup=[x for x,n in Counter(ids).items() if n>1]
    if dup:raise RegelregisterFout('Dubbele regelcodes: '+', '.join(dup))
    rules={str(r[idcol]).strip():str(r[description]).strip() for r in df.to_dict('records') if str(r[idcol]).strip()}
    for code,words in RULES.items():
        if code not in rules:raise RegelregisterFout('Harde regel ontbreekt: '+code)
        text=rules[code].casefold()
        if not all(word in text for word in words):raise RegelregisterFout(f'{code}: regelinhoud is gewijzigd; handmatige controle nodig.')
    return rules

def controleer_invoer(data):
    rules=lees_regels(data)
    errors=[]
    pupils=data['Leerlingen']
    if 'klas' not in pupils or 'leerjaar' not in pupils:errors.append('Leerlingen mist klas/leerjaar.')
    else:
        for r in pupils.to_dict('records'):
            year=str(r['leerjaar']).strip()
            if year in ('1','2') and str(r.get('vakken','')).strip():
                errors.append(f"{r['leerling']}: klas 1/2 mag geen individuele vakkeuzes hebben.")
    if 'Lesblokbehoefte' in data:
        needs=data['Lesblokbehoefte']
        if not {'Leerlingcode','Roostervak','Aantal lesblokken'}.issubset(needs.columns):
            errors.append('Lesblokbehoefte mist verplichte kolommen.')
        elif any(not str(r['Roostervak']).strip() for r in needs.to_dict('records')):
            errors.append('Niet alle vakcodes in Lesblokbehoefte zijn gekoppeld.')
        else:
            errors.append('Lesblokbehoefte is nog niet geïntegreerd in de solver: roosterberekening geblokkeerd om verlies van lesblokken te voorkomen.')
    if 'VasteLesmomenten' in data:
        fixed=data['VasteLesmomenten']
        for n,r in enumerate(fixed.to_dict('records'),2):
            if str(r.get('vak','')).strip().casefold()=='orgb':
                try:duration=int(r['aantal_blokken']);start=int(r['startblok'])
                except (TypeError,ValueError):duration=0;start=0
                if duration!=3 or start!=1:errors.append(f'VasteLesmomenten rij {n}: ORGB moet blok 1-3 op dezelfde dag gebruiken.')
    return errors
