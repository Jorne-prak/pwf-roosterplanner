"""Fixed student reservations for the experimental 3-block solver."""
import io
import pandas as pd
DAYS={'Ma','Di','Wo','Do','Vr'}
COLS=['leerling','dag','blok','activiteit']

def read_fixed(upload):
    raw=upload.getvalue()
    if len(raw)>2_000_000:raise ValueError('Bestand te groot.')
    if upload.name.lower().endswith('.xlsx'):
        df=pd.read_excel(io.BytesIO(raw),dtype=str,engine='openpyxl').fillna('')
    else:
        df=pd.read_csv(io.BytesIO(raw),sep=None,engine='python',dtype=str,encoding='utf-8-sig').fillna('')
    df.columns=[str(c).strip().lower() for c in df.columns]
    if any(c not in df for c in COLS):raise ValueError('Vereist: leerling, dag, blok, activiteit.')
    df=df[COLS].apply(lambda col:col.astype(str).str.strip())
    if df.empty:raise ValueError('Geen vaste blokken gevonden.')
    if not df.leerling.str.fullmatch(r'(?:TEST\w+|Leerling\d+)',case=False).all():raise ValueError('Gebruik alleen fictieve leerlingcodes.')
    if not df.dag.isin(DAYS).all() or not df.blok.isin(['1','2','3']).all():raise ValueError('Dag Ma-Vr en blok 1-3 verplicht.')
    if df.activiteit.eq('').any():raise ValueError('Vul activiteit in.')
    if df.duplicated(['leerling','dag','blok']).any():raise ValueError('Dubbele vaste reservering voor dezelfde leerling en hetzelfde blok.')
    return df

def blocked(df,students):
    valid=set(students.leerling.astype(str))
    unknown=set(df.leerling)-valid
    if unknown:raise ValueError('Onbekende leerlingcodes: '+', '.join(sorted(unknown)))
    stage={str(r.leerling):set(str(r.stage).split(',')) for r in students.itertuples(index=False)}
    overlaps=df[df.apply(lambda r:r.dag in {x.strip() for x in stage[r.leerling]},axis=1)]
    if not overlaps.empty:raise ValueError('Vast lesblok valt op stagedag; corrigeer eerst de invoer.')
    return {(r.leerling,f'{r.dag}{r.blok}') for r in df.itertuples(index=False)}
