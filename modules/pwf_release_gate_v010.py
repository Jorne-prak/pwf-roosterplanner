"""Regression gate for PWF v0.10: validates a canonical schedule against requests.
Does not replace solver and does not change the legacy Streamlit route.
"""
from collections import Counter, defaultdict
import pandas as pd

class RoosterControleFout(ValueError):
    pass

def _s(x):
    return '' if pd.isna(x) else str(x).strip()

def controleer_dekking(data, rooster):
    """Return diagnostics. No 'complete' status if a request is missing.

    The engine result must contain columns leerling, vak, dag, blok, docent, lokaal.
    Group lessons must be expanded to one record per learner before this gate.
    """
    required={'leerling','vak','dag','blok','docent','lokaal'}
    if not isinstance(rooster,pd.DataFrame) or not required.issubset(rooster.columns):
        raise RoosterControleFout('Rooster mist leerling, vak, dag, blok, docent of lokaal')
    if 'Lesbehoefte' not in data:raise RoosterControleFout('Lesbehoefte ontbreekt')
    expected=Counter()
    for r in data['Lesbehoefte'].to_dict('records'):
        try:n=int(r['aantal_blokken'])
        except (ValueError,TypeError):raise RoosterControleFout('Ongeldig aantal lesblokken')
        if n<=0:raise RoosterControleFout('Aantal lesblokken moet positief zijn')
        expected[(_s(r['leerling']),_s(r['vak']))]+=n
    actual=Counter((_s(r['leerling']),_s(r['vak'])) for r in rooster.to_dict('records'))
    issues=[]
    for key in sorted(set(expected)|set(actual)):
        if expected[key]!=actual[key]:
            issues.append(f'{key[0]} / {key[1]}: gevraagd {expected[key]}, geplaatst {actual[key]}')
    for key,columns in [('leerling',['leerling']),('docent',['docent']),('lokaal',['lokaal'])]:
        seen=defaultdict(set)
        for r in rooster.to_dict('records'):
            slot=(_s(r['dag']),_s(r['blok']))
            for col in columns:
                entity=_s(r[col]);
                if not entity:issues.append(f'Lege {col} bij {slot}');continue
                if slot in seen[entity]:issues.append(f'Dubbele bezetting {col} {entity} op {slot}')
                seen[entity].add(slot)
    return {'gevraagd':sum(expected.values()),'geplaatst':sum(actual.values()),
            'volledig':not issues,'problemen':issues}
