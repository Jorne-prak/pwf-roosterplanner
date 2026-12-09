"""Read-only analysis of reference timetables; never modifies solver inputs."""
import pandas as pd

GROUP_KEYS=['dag','lesuur','vak','docent','lokaal']
PRACTICE_EXCLUDE={'AVO','STAGE','GYM','MENTORTIJD','MENTOR','ENTREE','PRE-ENTREE','PRÉ-ENTREE'}
FIXED_CANDIDATES={'AVO','STAGE','MENTORTIJD','MENTOR'}

def analyseer_rooster(df):
    """Return provisional groups and actionable conflicts; pupils sharing a group are not conflicts."""
    if df.empty:
        return pd.DataFrame(),pd.DataFrame(columns=['soort','dag','lesuur','betrokken','toelichting'])
    groups=df.groupby(GROUP_KEYS,observed=True,dropna=False).agg(
        aantal_leerlingen=('leerling','nunique'),
        leerlingen=('leerling',lambda s:', '.join(sorted(set(s))))
    ).reset_index()
    groups['groep_id']=['GRP%04d'%(i+1) for i in range(len(groups))]
    groups['mogelijk_praktijk']=~groups['vak'].str.upper().str.strip().isin(PRACTICE_EXCLUDE)
    groups['groter_dan_12']=groups['mogelijk_praktijk']&(groups['aantal_leerlingen']>12)
    issues=[]
    # Multiple identical rows for one pupil/slot are data duplicates; different lessons are true overlaps.
    for (sid,day,hour),part in df.groupby(['leerling','dag','lesuur'],observed=True):
        if len(part)>1:
            kind='Dubbele registratie' if len(part.drop_duplicates(GROUP_KEYS))==1 else 'Leerlingoverlap'
            issues.append([kind,str(day),int(hour),sid,f'{len(part)} regels op hetzelfde moment'])
    for field,kind in [('docent','Docentoverlap'),('lokaal','Lokaaloverlap')]:
        nonempty=groups[groups[field].ne('')]
        for (day,hour,entity),part in nonempty.groupby(['dag','lesuur',field],observed=True):
            if len(part)>1:
                issues.append([kind,str(day),int(hour),entity,f'{len(part)} verschillende voorlopige groepen'])
    for row in groups[groups['groter_dan_12']].itertuples(index=False):
        issues.append(['Groepsgrootte',str(row.dag),int(row.lesuur),row.groep_id,f'{row.aantal_leerlingen} leerlingen; controleer praktijkvak en groepslimiet'])
    conflicts=pd.DataFrame(issues,columns=['soort','dag','lesuur','betrokken','toelichting'])
    return groups,conflicts

def voorgestelde_vaste_lessen(groups):
    out=groups[['groep_id','dag','lesuur','vak','docent','lokaal','aantal_leerlingen']].copy()
    out['kandidaat_vast']=out['vak'].str.upper().str.strip().isin(FIXED_CANDIDATES)
    out['reden']=out['kandidaat_vast'].map({True:'Type les vaak roostergebonden; bevestigen met roostermaker',False:'Nog niet vastgesteld'})
    out['bevestigd_vast']='Nee - nog te beoordelen'
    return out
