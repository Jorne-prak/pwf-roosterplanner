"""Group stage for year 3. Only fictional student codes; no persistence."""
import io
import re
import pandas as pd
from stage_rooster import stage_days

COLUMNS=['leerling','stagegroep','stagedagen']
VALID={'Ma','Di','Wo','Do','Vr'}

def read_groups(upload):
    data=upload.getvalue()
    if len(data)>2_000_000:raise ValueError('Bestand groter dan 2 MB.')
    if upload.name.lower().endswith('.xlsx'):
        df=pd.read_excel(io.BytesIO(data),dtype=str,engine='openpyxl').fillna('')
    else:
        df=pd.read_csv(io.BytesIO(data),dtype=str,sep=None,engine='python',encoding='utf-8-sig').fillna('')
    df.columns=[str(c).strip().lower() for c in df.columns]
    missing=[c for c in COLUMNS if c not in df]
    if missing:raise ValueError('Ontbrekende kolommen: '+', '.join(missing))
    df=df[COLUMNS].apply(lambda s:s.astype(str).str.strip())
    if df.empty:raise ValueError('Geen stagegroepen gevonden.')
    if not df.leerling.str.fullmatch(r'(?:TEST\w+|Leerling\d+)',case=False).all():raise ValueError('Gebruik uitsluitend fictieve leerlingcodes.')
    if not df.stagegroep.str.fullmatch(r'[A-Za-z0-9_-]{1,30}').all():raise ValueError('Stagegroep moet een korte code zijn, zoals GS-A.')
    if df.leerling.duplicated().any():raise ValueError('Een leerling kan maar bij één stagegroep horen.')
    for r in df.itertuples(index=False):
        days=stage_days(r.stagedagen)
        if len(days)!=2 or len(set(days))!=2 or not set(days)<=VALID:
            raise ValueError(f'{r.leerling}: groepsstage vereist twee verschillende dagen (Ma,Di,Wo,Do,Vr).')
    return df

def apply_groups(students,groups):
    result=students.copy()
    result['leerling']=result['leerling'].astype(str).str.strip()
    if result.leerling.duplicated().any():raise ValueError('Dubbele leerlingcode in de leerlingtabel.')
    years=pd.to_numeric(result.leerjaar,errors='coerce')
    class3=set(result.loc[years.eq(3),'leerling'])
    assigned=set(groups.leerling)
    if assigned!=class3:
        missing=class3-assigned; extra=assigned-class3
        parts=[]
        if missing:parts.append('Niet ingedeelde klas-3-leerlingen: '+', '.join(sorted(missing)))
        if extra:parts.append('Onbekende of niet-klas-3-leerlingen: '+', '.join(sorted(extra)))
        raise ValueError('; '.join(parts))
    canonical={}
    for r in groups.itertuples(index=False):
        days=tuple(sorted(stage_days(r.stagedagen),key=['Ma','Di','Wo','Do','Vr'].index))
        if r.stagegroep in canonical and canonical[r.stagegroep]!=days:
            raise ValueError(f'Stagegroep {r.stagegroep} heeft verschillende stagedagen.')
        canonical[r.stagegroep]=days
    mapping={r.leerling:(r.stagegroep,canonical[r.stagegroep]) for r in groups.itertuples(index=False)}
    result['stagegroep']=''
    for i,row in result.iterrows():
        if row.leerling in mapping:
            group,days=mapping[row.leerling]
            result.at[i,'stage']=','.join(days)
            result.at[i,'stagegroep']=group
    return result

def mark_group_stage(result,students):
    result=result.copy()
    mapping=dict(zip(students.leerling.astype(str),students.get('stagegroep',pd.Series(['']*len(students))).astype(str)))
    if 'stagegroep' not in result.columns:result['stagegroep']=''
    stage=result['type'].eq('Stage')
    result.loc[stage,'stagegroep']=result.loc[stage,'leerling'].map(mapping).fillna('')
    return result
