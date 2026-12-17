"""Aanvullende onafhankelijke controles voor PWF 0.9, bovenop roostercontrole_v06."""
from collections import Counter, defaultdict
import pandas as pd

DAGEN={'Ma','Di','Wo','Do','Vr'}
KOLOMMEN=['Controle','Leerling/groep','Dag','Blok','Toelichting']

def splits(x):return [v.strip() for v in str(x or '').split(',') if v.strip()]

def audit_extra(rooster, data):
    fouten=[]
    def meld(soort,wie,dag,blok,tekst):fouten.append([soort,str(wie),str(dag),str(blok),tekst])
    if rooster is None or rooster.empty:
        meld('Leeg rooster','','','','Geen rooster beschikbaar')
        return pd.DataFrame(fouten,columns=KOLOMMEN)
    rows=rooster.copy()
    rows['blok']=pd.to_numeric(rows['blok'],errors='coerce')
    students=data['Leerlingen'].copy()
    if 'klas' not in students:
        meld('Invoer','','','','Leerlingen mist kolom klas')
        return pd.DataFrame(fouten,columns=KOLOMMEN)
    students['leerjaar']=pd.to_numeric(students['leerjaar'],errors='coerce')
    for cls,part in students[students['leerjaar'].eq(3)].groupby('klas'):
        ids=set(part['leerling'].astype(str))
        avos=rows[rows['leerling'].astype(str).isin(ids)&rows['vak'].astype(str).eq('AVO')]
        slots=avos[['dag','blok','docent','lokaal']].drop_duplicates()
        if len(slots)!=3:
            meld('AVO klas 3',cls,'','',f'Verwacht precies 3 gezamenlijke AVO-blokken; gevonden {len(slots)}')
        for day,dayrows in slots.groupby('dag',observed=True):
            if len(dayrows)>2:meld('AVO per dag',cls,day,'',f'{len(dayrows)} AVO-blokken; maximaal 2')
        for _,slot in slots.iterrows():
            members=set(avos[(avos['dag']==slot['dag'])&(avos['blok']==slot['blok'])&(avos['docent']==slot['docent'])&(avos['lokaal']==slot['lokaal'])]['leerling'].astype(str))
            if members!=ids:meld('Gezamenlijke AVO',cls,slot['dag'],slot['blok'],f'{len(members)} van {len(ids)} leerlingen in dezelfde AVO-les')
    stage={str(r.leerling):set(splits(r.stage)) for r in students.itertuples(index=False)}
    if 'Groepsstage' in data:
        for r in data['Groepsstage'].itertuples(index=False):stage[str(r.leerling)]=set(splits(r.stagedagen))
    for r in students[students['leerjaar'].eq(3)].itertuples(index=False):
        days=stage.get(str(r.leerling),set())
        if len(days)!=2 or not days<=DAGEN:meld('Groepsstage',r.leerling,'','','Klas 3 moet precies twee geldige stagedagen hebben')
        for day in days:
            # In JOEP stage is a full-day block, not three explicit roster rows.
            # Any school lesson on a stage day is a hard conflict.
            dayrows=rows[(rows['leerling'].astype(str)==str(r.leerling)) &
                         (rows['dag'].astype(str)==day)]
            school=dayrows[~dayrows['type'].astype(str).eq('Stage')]
            if not school.empty:
                meld('Les tijdens stage',r.leerling,day,'',
                     f'{len(school)} schoolles(sen) op een verplichte stagedag')
            explicit=dayrows[dayrows['type'].astype(str).eq('Stage')]
            if not explicit.empty and sorted(explicit['blok'].dropna().astype(int).tolist())!=[1,2,3]:
                meld('Onvolledige stageweergave',r.leerling,day,'',
                     'Aanwezige stageregels moeten blok 1, 2 en 3 bevatten')
    if 'Lokaalregels' in data:
        valid={(str(r.vak),str(r.lokaal)) for r in data['Lokaalregels'].itertuples(index=False) if str(r.toegestaan).strip().lower()=='ja'}
        for i,r in rows.iterrows():
            if str(r['type']) not in ('Stage','Vast blok') and (str(r['vak']),str(r['lokaal'])) not in valid:
                meld('Ongeschikt lokaal',r['leerling'],r['dag'],r['blok'],f"{r['vak']} mag niet in {r['lokaal']}")
    if 'VasteLesmomenten' in data:
        for n,r in enumerate(data['VasteLesmomenten'].to_dict('records'),2):
            cls=str(r['klas']);members=set(students.loc[students['klas'].astype(str)==cls,'leerling'].astype(str))
            try:start=int(r['startblok']);count=int(r['aantal_blokken'])
            except (ValueError,TypeError):meld('Vast lesmoment',cls,'','','Ongeldige start of duur');continue
            if not members:meld('Vast lesmoment',cls,r['dag'],start,'Geen leerlingen in deze klas');continue
            for block in range(start,start+count):
                matching=rows[(rows['leerling'].astype(str).isin(members))&(rows['dag'].astype(str)==str(r['dag']))&(rows['blok']==block)&(rows['vak'].astype(str)==str(r['vak']))&(rows['docent'].astype(str)==str(r['docent']))&(rows['lokaal'].astype(str)==str(r['lokaal']))]
                if set(matching['leerling'].astype(str))!=members:
                    meld('Vast lesmoment',cls,r['dag'],block,f"{r['vak']}: niet alle {len(members)} leerlingen correct ingeroosterd")
    if 'Stagecapaciteit' in data and 'Groepsstage' in data:
        caps={};usage=Counter()
        for r in data['Stagecapaciteit'].to_dict('records'):
            try:caps[(str(r['stagebedrijf']),str(r['dag']))]=int(r['max_leerlingen'])
            except (ValueError,TypeError):meld('Stagecapaciteit',r.get('stagebedrijf',''),'','','Ongeldige capaciteit')
        for r in data['Groepsstage'].to_dict('records'):
            days=splits(r.get('stagedagen',''))
            for j,day in enumerate(days[:2],1):
                company=str(r.get(f'stagebedrijf_dag{j}','')).strip()
                if not company or (company,day) not in caps:meld('Stagekoppeling',r.get('leerling',''),day,'','Ontbrekende of onbekende stagebedrijf-dagkoppeling')
                else:usage[(company,day)]+=1
        for (company,day),number in usage.items():
            if number>caps[(company,day)]:meld('Stagecapaciteit',company,day,'',f'{number} leerlingen, maximum {caps[(company,day)]}')
    return pd.DataFrame(fouten,columns=KOLOMMEN)
