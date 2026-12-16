"""Lossless conversion of PWF lesson choices to per-pupil block requirements."""
from collections import Counter, defaultdict
import pandas as pd

class InvoerFout(ValueError): pass

def _text(x):
    return '' if pd.isna(x) else str(x).strip()

def lees_vakbehoefte(data):
    if 'Leerlingen' not in data:raise InvoerFout('Tabblad Leerlingen ontbreekt.')
    pupils=data['Leerlingen']
    if not {'leerling','klas','leerjaar'}.issubset(pupils.columns):raise InvoerFout('Leerlingen mist leerling, klas of leerjaar.')
    codes=[_text(x) for x in pupils['leerling']]
    if not all(codes) or len(set(codes))!=len(codes):raise InvoerFout('Leerlingcodes zijn leeg of dubbel.')
    people={_text(r['leerling']):r for r in pupils.to_dict('records')}
    counts=Counter()
    if 'OorspronkelijkeVakkeuzes' in data and not data['OorspronkelijkeVakkeuzes'].empty:
        tab=data['OorspronkelijkeVakkeuzes']
        if 'Leerlingcode' not in tab:raise InvoerFout('OorspronkelijkeVakkeuzes mist Leerlingcode.')
        cols=[f'Vak {i}' for i in range(1,10)]
        if not set(cols).issubset(tab.columns):raise InvoerFout('Niet alle negen vakkeuzekolommen zijn aanwezig.')
        seen=set()
        for row in tab.to_dict('records'):
            sid=_text(row['Leerlingcode'])
            if sid not in people or sid in seen:raise InvoerFout('Onbekende of dubbele leerlingcode in OorspronkelijkeVakkeuzes: '+sid)
            seen.add(sid)
            for col in cols:
                raw=_text(row[col]).casefold()
                if raw:counts[(sid,raw)]+=1
        if set(people)!=seen:raise InvoerFout('Niet iedere leerling heeft een rij in OorspronkelijkeVakkeuzes.')
        if 'Vakkoppelingen' not in data:raise InvoerFout('Vakkoppelingen ontbreekt.')
        tab=data['Vakkoppelingen']
        source=next((c for c in ('Broncode','Oorspronkelijk vak') if c in tab),None)
        target=next((c for c in ('Roostervak',) if c in tab),None)
        if not source or not target:raise InvoerFout('Vakkoppelingen mist broncode of roostervak.')
        mapping={}
        for row in tab.to_dict('records'):
            key=_text(row[source]).casefold()
            if not key:continue
            if key in mapping:raise InvoerFout('Dubbele vakkoppeling: '+key)
            if 'Status' in row and _text(row['Status']).casefold()!='bevestigd':continue
            mapping[key]=_text(row[target])
        unknown=sorted({raw for _,raw in counts if not mapping.get(raw)})
        if unknown:raise InvoerFout('Onbekende of niet bevestigde vakcodes: '+', '.join(unknown))
        requirements=Counter()
        for (sid,raw),number in counts.items():requirements[(sid,mapping[raw])]+=number
    elif 'Lesblokbehoefte' in data and not data['Lesblokbehoefte'].empty:
        tab=data['Lesblokbehoefte']
        if not {'Leerlingcode','Roostervak','Aantal lesblokken'}.issubset(tab.columns):raise InvoerFout('Lesblokbehoefte mist kolommen.')
        requirements=Counter()
        for row in tab.to_dict('records'):
            sid=_text(row['Leerlingcode']);vak=_text(row['Roostervak'])
            if sid not in people or not vak:raise InvoerFout('Onbekende leerling of ontbrekend roostervak in Lesblokbehoefte.')
            try:n=int(row['Aantal lesblokken'])
            except (TypeError,ValueError):raise InvoerFout('Aantal lesblokken moet een geheel getal zijn.')
            if n<1:raise InvoerFout('Aantal lesblokken moet positief zijn.')
            requirements[(sid,vak)]+=n
    else:raise InvoerFout('OorspronkelijkeVakkeuzes of Lesblokbehoefte ontbreekt.')
    for (sid,vak),n in requirements.items():
        year=_text(people[sid]['leerjaar'])
        if year in ('1','2'):raise InvoerFout(f'{sid}: leerjaar 1/2 mag geen individuele vakkeuzes hebben.')
    return people,requirements
