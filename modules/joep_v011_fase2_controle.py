"""JOEP 0.11 phase 2: independent accounting and collision checks.

This is a partial, fail-closed audit. It is NOT full school-rule approval.
"""
from collections import Counter, defaultdict
import pandas as pd
from .joep_export_bridge_v010 import ExportBlokkade, normaliseer_engine_resultaat

DAYS={'Ma','Di','Wo','Do','Vr'}

def _as_records(x, name):
    if isinstance(x,pd.DataFrame):return x.to_dict('records')
    if isinstance(x,list) and all(isinstance(r,dict) for r in x):return x
    raise ExportBlokkade(f'{name} moet een lijst met regels of DataFrame zijn')

def controleer_lesblokken(uitkomst, lesbehoefte):
    """Account for every flexible student-block using scheduled + explicitly open.

    The engine must identify each scheduled flexible block with `type=Flexibel`.
    Group lessons/stage are not counted as flexible choices.
    """
    roster,puzzles,status=normaliseer_engine_resultaat(uitkomst)
    needs=_as_records(lesbehoefte,'Lesbehoefte')
    required=Counter()
    errors=[]
    for i,r in enumerate(needs,2):
        try:
            student=str(r['leerling']).strip();subject=str(r['vak']).strip()
            count=int(r['aantal_blokken'])
            if not student or not subject or count<1 or count!=float(r['aantal_blokken']):raise ValueError
        except (KeyError,ValueError,TypeError):
            errors.append(f'Lesbehoefte rij {i}: ongeldige leerling, vak of aantal');continue
        required[(student,subject)]+=count
    scheduled=Counter()
    for r in roster.to_dict('records'):
        if str(r['type']).casefold()=='flexibel':scheduled[(str(r['leerling']).strip(),str(r['vak']).strip())]+=1
    open_blocks=Counter()
    for r in puzzles.to_dict('records'):
        key=(str(r['Leerling']).strip(),str(r['Vak']).strip())
        # One puzzle record represents exactly one unplaced block.
        open_blocks[key]+=1
    for key in sorted(set(required)|set(scheduled)|set(open_blocks)):
        if required[key] != scheduled[key]+open_blocks[key]:
            errors.append(f'{key[0]} / {key[1]}: gevraagd {required[key]}, geplaatst {scheduled[key]}, open {open_blocks[key]}')
    if status=='volledig' and open_blocks:errors.append('Volledig rooster heeft open lesblokken')
    return {'gevraagd':sum(required.values()),'geplaatst':sum(scheduled.values()),'open':sum(open_blocks.values()),
            'fouten':errors,'boekhouding_ok':not errors,'volledige_schoolcontrole_ok':False}

def controleer_conflicten(uitkomst):
    """Detect collisions without treating a shared event as duplicate teacher use.

    Requires a stable group/event identifier for shared lessons. This check is
    necessary, not sufficient, for full PWF school-rule approval.
    """
    roster,_,_=normaliseer_engine_resultaat(uitkomst)
    errors=[];pupils=defaultdict(set);teachers=defaultdict(set);rooms=defaultdict(set)
    for i,r in enumerate(roster.to_dict('records'),2):
        day=str(r['dag']).strip()
        try:block=int(r['blok'])
        except (TypeError,ValueError):errors.append(f'Rij {i}: ongeldig blok');continue
        if day not in DAYS or block not in (1,2,3):errors.append(f'Rij {i}: ongeldige dag of blok');continue
        # Same group lesson is one event even if there is a row per pupil.
        group=str(r['groep']).strip()
        event=(day,block,group,str(r['vak']).strip()) if group else (day,block,'individueel',i)
        student=str(r['leerling']).strip();teacher=str(r['docent']).strip();room=str(r['lokaal']).strip()
        for collection,key,label in ((pupils,(student,day,block),'Leerling'),
                                      (teachers,(teacher,day,block),'Docent'),
                                      (rooms,(room,day,block),'Lokaal')):
            if collection[key] and event not in collection[key]:errors.append(f'{label} dubbel geboekt: {key}')
            collection[key].add(event)
    return sorted(set(errors))

def beoordeel_fase2(uitkomst, lesbehoefte):
    """Explicitly diagnostic; cannot be passed off as independent full approval."""
    counts=controleer_lesblokken(uitkomst,lesbehoefte)
    conflicts=controleer_conflicten(uitkomst)
    return {'lesblokken':counts,'conflicten':conflicts,
            'vrijgave':False,
            'reden':'Nog geen volledige controle van AVO, stagecapaciteit, vaste lesmomenten, ORGB, hoofdvakken en klas 1/2.'}
