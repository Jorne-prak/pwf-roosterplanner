"""PWF v0.9: controle van regelregister voor de aparte test-engine.

Kleine correctie: H-K12-01 accepteert equivalente Nederlandse formuleringen,
maar wordt niet stilzwijgend als geldig aangenomen. Onbekende harde regels
blijven een blokkade. Dit is GEEN volledige dynamische regelengine.
"""
from collections import Counter
import re

class RegelregisterFout(ValueError):
    pass

VERPLICHT = {'H-ORGB-01', 'H-K12-01', 'H-VAK-01', 'H-HOOFD-01'}

def _norm(text):
    return ' '.join(re.sub(r'[^\w]+', ' ', str(text).casefold()).split())

def _herken(code, text, context=""):
    t = _norm(text)
    if code == 'H-K12-01':
        # Accepteert bijvoorbeeld 'Leerjaar 1 en 2 volgen uitsluitend
        # gezamenlijk klassenonderwijs; geen individuele keuzes'.
        scope = _norm(context)
        doelgroep = bool(re.search(r'\b(klas|klassen|leerjaar)\b', scope)) and bool(re.search(r'\b1\b', scope)) and bool(re.search(r'\b2\b', scope))
        samen = any(x in t for x in ('gezamenlijk', 'eigen vaste klas', 'eigen klas', 'vaste klassen', 'klassikaal', 'klassenonderwijs'))
        geen_keuze = any(x in t for x in ('geen individuele', 'zonder individuele', 'geen vakkeuze', 'geen keuze', 'geen individuele vakken'))
        return doelgroep and samen and geen_keuze
    if code == 'H-ORGB-01':
        return all(x in t for x in ('orgb', '3', 'aaneengesloten', 'docent', 'lokaal'))
    if code == 'H-VAK-01':
        return bool(re.search(r'\b1\b', t)) and 'blok' in t
    if code == 'H-HOOFD-01':
        return bool(re.search(r'\b2\b', t)) and 'blok' in t
    return False

def lees_regels(data):
    if 'Regelregister' not in data:
        raise RegelregisterFout('Tabblad Regelregister ontbreekt.')
    df = data['Regelregister'].fillna('')
    idcol = next((c for c in ('Regel-ID','Regelcode','Regelcode / ID') if c in df.columns), None)
    desc = next((c for c in ('Regel / afspraak','Omschrijving','Regel') if c in df.columns), None)
    if not idcol or not desc:
        raise RegelregisterFout('Regelregister mist Regel-ID of omschrijving.')
    ids = [str(v).strip() for v in df[idcol] if str(v).strip()]
    duplicate = [k for k,n in Counter(ids).items() if n > 1]
    if duplicate:
        raise RegelregisterFout('Dubbele regelcodes: ' + ', '.join(duplicate))
    records = {str(r[idcol]).strip(): r for r in df.to_dict('records') if str(r[idcol]).strip()}
    rules = {key: str(row[desc]).strip() for key,row in records.items()}
    for code in sorted(VERPLICHT):
        if code not in rules:
            raise RegelregisterFout('Harde regel ontbreekt: ' + code)
        row = records[code]
        scope = ' '.join(str(row.get(c,'')) for c in ('Leerjaar','Categorie','Toepassing','Bereik','Doelgroep','Onderdeel'))
        if not _herken(code, rules[code], scope):
            raise RegelregisterFout(f'{code}: regelinhoud niet herkend; handmatige controle nodig.')
    return rules

def controleer_invoer(data):
    lees_regels(data)
    fouten = []
    if 'Leerlingen' not in data:
        return ['Tabblad Leerlingen ontbreekt.']
    pupils = data['Leerlingen']
    if not {'leerling','klas','leerjaar'}.issubset(pupils.columns):
        fouten.append('Leerlingen mist leerling, klas of leerjaar.')
    else:
        for r in pupils.to_dict('records'):
            year = str(r['leerjaar']).strip()
            if year in ('1','2') and str(r.get('vakken','')).strip():
                fouten.append(f"{r['leerling']}: klas 1/2 mag geen individuele vakkeuzes hebben.")
    if 'Lesblokbehoefte' in data:
        needs = data['Lesblokbehoefte']
        if not {'Leerlingcode','Roostervak','Aantal lesblokken'}.issubset(needs.columns):
            fouten.append('Lesblokbehoefte mist verplichte kolommen.')
        elif any(not str(r['Roostervak']).strip() for r in needs.to_dict('records')):
            fouten.append('Niet alle vakcodes in Lesblokbehoefte zijn gekoppeld.')
        # Nog niet geïmplementeerd: altijd blokkeren als er lesblokbehoeften zijn.
        if not needs.empty:
            fouten.append('Lesblokbehoefte is nog niet geïntegreerd in de solver: roosterberekening geblokkeerd om verlies van lesblokken te voorkomen.')
    if 'VasteLesmomenten' in data:
        for n,r in enumerate(data['VasteLesmomenten'].to_dict('records'), 2):
            if str(r.get('vak','')).strip().casefold() == 'orgb':
                try:
                    duration = int(r['aantal_blokken']); start = int(r['startblok'])
                except (TypeError,ValueError):
                    duration = start = 0
                if duration != 3 or start != 1:
                    fouten.append(f'VasteLesmomenten rij {n}: ORGB moet blok 1-3 op dezelfde dag gebruiken.')
    return list(dict.fromkeys(fouten))
