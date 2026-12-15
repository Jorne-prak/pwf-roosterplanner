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

def _alternatief(data,sid,vak):
    p=data['Leerlingen'].set_index('leerling').loc[sid]
    days=set(_split(p.get('stage','')))
    for r in data['Groepsstage'].to_dict('records'):
        if str(r['leerling'])==sid:days=set(_split(r['stagedagen']))
    candidates=[]
    for t in data['Docenten'].to_dict('records'):
        if vak not in _split(t['vakken']):continue
        for slot in _split(t['beschikbaar']):
            if len(slot)>2 and slot[:2] not in days:
                candidates.append(f'{slot[:2]} blok {slot[2:]} met {t["docent"]}')
    if candidates:return 'Onderzoek '+', '.join(sorted(set(candidates))[:3])+'; controleer groepsruimte en lokaal'
    return 'Geen beschikbaar docentmoment buiten stage; overleg over maatwerk'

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
                            _alternatief(data,sid,vak),'Open - handmatig beoordelen','Gewenst vak'])
    return roster,pd.DataFrame(puzzles,columns=COLUMNS),['Maatwerkrooster is gedeeltelijk; onopgeloste vakken zijn expliciet geregistreerd.'],current
