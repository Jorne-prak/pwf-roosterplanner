"""PWF 0.9 stap 3C-2B: harde controle op vaste groepsstage en dagcapaciteit.
De stage-indeling wordt nooit door deze module veranderd.
"""
from collections import Counter

DAGEN={'Ma','Di','Wo','Do','Vr'}

def lijst(waarde):
    return [deel.strip() for deel in str(waarde or '').split(',') if deel.strip()]

def controleer_stagecapaciteit(data):
    """Retourneert (fouten, overzicht) met uitsluitend fictieve leerlingcodes."""
    nodig={'Leerlingen','Groepsstage','Stagecapaciteit'}
    if not nodig.issubset(data):
        return ['Ontbrekende tabbladen: '+', '.join(sorted(nodig-set(data)))],[]
    leerlingen=data['Leerlingen']; groepen=data['Groepsstage']; capaciteiten=data['Stagecapaciteit']
    errors=[]; capaciteit={}; telling=Counter(); groepen_dagen={}; ingedeeld=set()
    for n,r in enumerate(capaciteiten.to_dict('records'),2):
        bedrijf=str(r.get('stagebedrijf','')).strip(); dag=str(r.get('dag','')).strip()
        try:
            maximum=int(str(r.get('max_leerlingen','')).strip())
            if maximum<0:raise ValueError()
        except (ValueError,TypeError):
            errors.append(f'Stagecapaciteit rij {n}: maximum moet een niet-negatief geheel getal zijn.');continue
        if not bedrijf or dag not in DAGEN:
            errors.append(f'Stagecapaciteit rij {n}: ongeldig bedrijf of dag.');continue
        if (bedrijf,dag) in capaciteit:
            errors.append(f'Stagecapaciteit rij {n}: dubbele bedrijf-dagcombinatie {bedrijf}/{dag}.')
        capaciteit[(bedrijf,dag)]=maximum
    jaar={str(r.get('leerling','')).strip():str(r.get('leerjaar','')).strip() for r in leerlingen.to_dict('records')}
    for n,r in enumerate(groepen.to_dict('records'),2):
        sid=str(r.get('leerling','')).strip(); group=str(r.get('stagegroep','')).strip()
        days=lijst(r.get('stagedagen',''))
        bedrijven=[str(r.get('stagebedrijf_dag1','')).strip(),str(r.get('stagebedrijf_dag2','')).strip()]
        if sid not in jaar or jaar[sid]!='3':
            errors.append(f'Groepsstage rij {n}: {sid} is geen bekende klas-3-leerling.');continue
        if sid in ingedeeld:errors.append(f'Groepsstage rij {n}: {sid} staat dubbel in de stage-indeling.')
        ingedeeld.add(sid)
        if not group:errors.append(f'Groepsstage rij {n}: stagegroep ontbreekt.')
        if len(days)!=2 or len(set(days))!=2 or not set(days)<=DAGEN:
            errors.append(f'Groepsstage rij {n}: {sid} heeft geen twee verschillende geldige stagedagen.');continue
        if not all(bedrijven):
            errors.append(f'Groepsstage rij {n}: {sid} mist een stagebedrijf op dag 1 of dag 2.');continue
        if group in groepen_dagen and groepen_dagen[group]!=tuple(days):
            errors.append(f'Groepsstage rij {n}: stagegroep {group} heeft verschillende stagedagen.')
        groepen_dagen[group]=tuple(days)
        for dag,bedrijf in zip(days,bedrijven):
            if (bedrijf,dag) not in capaciteit:
                errors.append(f'Groepsstage rij {n}: {bedrijf} heeft geen capaciteit voor {dag}.')
            else:telling[(bedrijf,dag)]+=1
    for sid,year in jaar.items():
        if year=='3' and sid not in ingedeeld:
            errors.append(f'Groepsstage: klas-3-leerling {sid} heeft geen stagekoppeling.')
    overview=[]
    for (bedrijf,dag),maximum in sorted(capaciteit.items()):
        aantal=telling[(bedrijf,dag)]
        overview.append({'stagebedrijf':bedrijf,'dag':dag,'leerlingen':aantal,
                         'maximum':maximum,'resterend':maximum-aantal,
                         'status':'Overschreden' if aantal>maximum else 'Akkoord'})
        if aantal>maximum:
            errors.append(f'Capaciteit overschreden: {bedrijf} op {dag}: {aantal} leerlingen, maximaal {maximum}.')
    return list(dict.fromkeys(errors)),overview
