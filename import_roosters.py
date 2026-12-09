"""Read-only import and inspection of pseudonymized lesson-level reference rosters."""
import io
import re
import pandas as pd

DAYS = ['Ma','Di','Wo','Do','Vr']
REQUIRED = ['leerling','klas','dag','lesuur','vak','start','einde','lokaal','docent']

def read_roster(uploaded):
    data = uploaded.getvalue() if hasattr(uploaded,'getvalue') else uploaded.read()
    if len(data)>12_000_000:
        raise ValueError('Bestand groter dan 12 MB. Splits het bestand op.')
    if getattr(uploaded,'name','').lower().endswith('.xlsx'):
        df = pd.read_excel(io.BytesIO(data),dtype=str,engine='openpyxl')
    else:
        df = pd.read_csv(io.BytesIO(data),dtype=str,sep=None,engine='python',encoding='utf-8-sig',keep_default_na=False)
    df.columns=[str(c).strip().lower() for c in df.columns]
    missing=[c for c in REQUIRED if c not in df.columns]
    if missing:raise ValueError('Ontbrekende kolommen: '+', '.join(missing))
    df=df[REQUIRED].fillna('').astype(str)
    for c in REQUIRED:df[c]=df[c].str.strip()
    if df.empty:raise ValueError('Geen lesregels gevonden.')
    if not df['leerling'].str.fullmatch(r'(?:Leerling\d+|TEST\w+)',case=False).all():
        raise ValueError('Alleen fictieve codes zoals Leerling001 of TEST01 toegestaan. Verwijder echte namen vóór upload.')
    if not df['docent'].eq('').where(df['docent'].eq(''),df['docent'].str.fullmatch(r'(?:Docent\d+|DOC\w+)',case=False)).all():
        raise ValueError('Docentnamen aangetroffen. Gebruik Docent001 of DOC01; geen echte namen.')
    if not df['dag'].isin(DAYS).all():raise ValueError('Dag moet Ma, Di, Wo, Do of Vr zijn.')
    if not df['lesuur'].str.fullmatch('[1-6]').all():raise ValueError('Lesuur moet 1 t/m 6 zijn.')
    for col in ['start','einde']:
        if not df[col].str.fullmatch(r'(?:\d{2}:\d{2})?').all():raise ValueError(f'Ongeldige tijd in {col}. Gebruik UU:MM.')
    df['lesuur']=df['lesuur'].astype(int)
    df['blok']=(df['lesuur']+1)//2
    df['dag']=pd.Categorical(df['dag'],categories=DAYS,ordered=True)
    return df.sort_values(['leerling','dag','lesuur']).reset_index(drop=True)

def timetable(df,field,value):
    rows=[]; sub=df[df[field]==value]
    for hour in range(1,7):
        row={'Lesuur':hour,'Blok':(hour+1)//2}
        for day in DAYS:
            a=sub[(sub.dag==day)&(sub.lesuur==hour)]
            if field=='leerling':row[day]=' | '.join(f'{x.vak} · {x.docent} · {x.lokaal}' for x in a.itertuples())
            elif field=='docent':row[day]=' | '.join(f'{vak} ({len(gr)} leerlingen)' for vak,gr in a.groupby('vak',sort=False))
            else:row[day]=' | '.join(f'{x.vak} · {x.docent}' for x in a.drop_duplicates(['vak','docent']).itertuples())
        rows.append(row)
    return pd.DataFrame(rows).set_index('Lesuur')

def inspect(df):
    # A group is defined provisionally by a day/hour/subject/teacher/room combination.
    groups=df.groupby(['dag','lesuur','vak','docent','lokaal'],observed=True).agg(aantal=('leerling','nunique')).reset_index()
    duplicates=df[df.duplicated(['leerling','dag','lesuur'],keep=False)]
    room_conflicts=groups[groups['lokaal'].ne('')].groupby(['dag','lesuur','lokaal'],observed=True).size().reset_index(name='groepen')
    room_conflicts=room_conflicts[room_conflicts.groepen>1]
    teacher_conflicts=groups[groups['docent'].ne('')].groupby(['dag','lesuur','docent'],observed=True).size().reset_index(name='groepen')
    teacher_conflicts=teacher_conflicts[teacher_conflicts.groepen>1]
    over=groups[(groups.aantal>12)&(~groups.vak.str.contains('AVO|Stage|Gym|Mentor',case=False,regex=True))]
    return groups,duplicates,teacher_conflicts,room_conflicts,over
