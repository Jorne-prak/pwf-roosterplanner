"""Fixed membership of one-block practical groups, using fictional test codes."""
import io
import pandas as pd
COLS=['leerling','vak','praktijkgroep']
def read_practice(upload):
    data=upload.getvalue()
    if len(data)>2_000_000:raise ValueError('Bestand te groot.')
    if upload.name.lower().endswith('.xlsx'):
        df=pd.read_excel(io.BytesIO(data),dtype=str,engine='openpyxl').fillna('')
    else:
        df=pd.read_csv(io.BytesIO(data),dtype=str,sep=None,engine='python',encoding='utf-8-sig').fillna('')
    df.columns=[str(c).strip().lower() for c in df.columns]
    if any(c not in df.columns for c in COLS):raise ValueError('Vereiste kolommen: '+', '.join(COLS))
    df=df[COLS].apply(lambda c:c.astype(str).str.strip())
    if df.empty:raise ValueError('Geen groepen opgegeven.')
    if not df.leerling.str.fullmatch(r'(?:TEST\w+|Leerling\d+)',case=False).all():raise ValueError('Gebruik alleen fictieve leerlingcodes.')
    if not df.praktijkgroep.str.fullmatch(r'[A-Za-z0-9_-]{1,30}').all():raise ValueError('Gebruik korte groepcodes zoals PG-T1.')
    if df.vak.eq('').any():raise ValueError('Vak ontbreekt.')
    if df.duplicated(['leerling','vak']).any():raise ValueError('Leerling staat meermaals bij hetzelfde vak.')
    return df

def validate_practice(df,students,subjects):
    pupil={str(r.leerling):r for r in students.itertuples(index=False)}
    sub={str(r.vak):(int(r.blokken),int(r.max_groep)) for r in subjects.itertuples(index=False)}
    issues=[]
    for r in df.itertuples(index=False):
        if r.leerling not in pupil:issues.append(f'Onbekende leerling: {r.leerling}.');continue
        year=int(pupil[r.leerling].leerjaar)
        if year not in (3,4,5):issues.append(f'{r.leerling}: alleen leerjaar 3, 4 of 5.')
        if r.vak not in sub:issues.append(f'Onbekend vak: {r.vak}.');continue
        if sub[r.vak][0]!=1:issues.append(f'{r.vak}: stap 5 ondersteunt alleen vakken van 1 blok.')
        choices=[x.strip() for x in str(pupil[r.leerling].vakken).split(',') if x.strip()]
        if r.vak not in choices:issues.append(f'{r.leerling} heeft {r.vak} niet gekozen in kolom vakken.')
    for (subject,group),part in df.groupby(['vak','praktijkgroep']):
        if subject in sub and len(part)>min(12,sub[subject][1]):issues.append(f'Groep {group} ({subject}) heeft {len(part)} leerlingen; maximaal {min(12,sub[subject][1])}.')
    if df.groupby('praktijkgroep').vak.nunique().gt(1).any():issues.append('Een praktijkgroepcode mag slechts bij een vak horen.')
    return issues

def annotate_groups(result,df):
    out=result.copy();out['praktijkgroep']=''
    lookup={(r.leerling,r.vak):r.praktijkgroep for r in df.itertuples(index=False)}
    out['praktijkgroep']=[lookup.get((r.leerling,r.vak),'') for r in out.itertuples(index=False)]
    return out
