import io
import re
import pandas as pd
COLUMNS=['leerling','dag','blok','vak','docent','lokaal']
DAYS=['Ma','Di','Wo','Do','Vr']

def read_avo(upload):
    raw=upload.getvalue()
    if len(raw)>2_000_000:raise ValueError('Bestand te groot.')
    if upload.name.lower().endswith('.xlsx'):
        df=pd.read_excel(io.BytesIO(raw),dtype=str,engine='openpyxl').fillna('')
    else:
        df=pd.read_csv(io.BytesIO(raw),dtype=str,sep=None,engine='python',encoding='utf-8-sig').fillna('')
    df.columns=[str(c).strip().lower() for c in df.columns]
    if any(c not in df.columns for c in COLUMNS):raise ValueError('Vereiste kolommen: '+', '.join(COLUMNS))
    df=df[COLUMNS].apply(lambda c:c.astype(str).str.strip())
    if df.empty:raise ValueError('Bestand is leeg.')
    if not df.leerling.str.fullmatch(r'(?:TEST\w+|Leerling\d+)',case=False).all():raise ValueError('Alleen fictieve leerlingcodes toegestaan.')
    if not df.docent.str.fullmatch(r'(?:DOC\w+|Docent\d+)',case=False).all():raise ValueError('Alleen fictieve docentcodes toegestaan.')
    if not df.dag.isin(DAYS).all() or not df.blok.isin(['1','2','3']).all():raise ValueError('Gebruik Ma-Vr en blok 1-3.')
    if not df.vak.eq('AVO').all():raise ValueError('In stap 2 mogen alleen vaste AVO-lessen worden ingevoerd.')
    if df.lokaal.eq('').any():raise ValueError('Lokaal ontbreekt.')
    if df.duplicated(['leerling','dag','blok']).any():raise ValueError('Een leerling heeft twee vaste lessen in hetzelfde blok.')
    return df

def validate_avo(df,students,teachers,other_fixed):
    students_by_id={str(r.leerling):r for r in students.itertuples(index=False)}
    teacher_by_id={str(r.docent):r for r in teachers.itertuples(index=False)}
    issues=[]; grouped={}; teacher_slots={}; room_slots={}
    for r in df.itertuples(index=False):
        slot=f'{r.dag}{r.blok}'; key=(r.dag,r.blok,r.docent,r.lokaal,r.vak)
        if r.leerling not in students_by_id:issues.append(f'Onbekende leerling: {r.leerling}.')
        else:
            stage={v.strip() for v in str(students_by_id[r.leerling].stage).split(',')}
            if r.dag in stage:issues.append(f'{r.leerling}: AVO valt op stagedag {r.dag}.')
        if (r.leerling,slot) in other_fixed:issues.append(f'{r.leerling}: {slot} is al gereserveerd als vast blok.')
        if r.docent not in teacher_by_id:issues.append(f'Onbekende docent: {r.docent}.')
        else:
            availability={v.strip() for v in str(teacher_by_id[r.docent].beschikbaar).split(',')}
            if slot not in availability:issues.append(f'{r.docent}: niet beschikbaar op {slot}.')
        grouped.setdefault(key,set()).add(r.leerling)
        teacher_slots.setdefault((r.docent,slot),set()).add(key)
        room_slots.setdefault((r.lokaal,slot),set()).add(key)
    for (docent,slot),groups in teacher_slots.items():
        if len(groups)>1:issues.append(f'Docentconflict: {docent} op {slot}.')
    for (room,slot),groups in room_slots.items():
        if len(groups)>1:issues.append(f'Lokaalconflict: {room} op {slot}.')
    # Multiple pupils may share the same fixed group.
    return issues

def fixed_rows(df):
    return pd.DataFrame([{'leerling':r.leerling,'dag':r.dag,'blok':int(r.blok),'vak':r.vak,'docent':r.docent,'lokaal':r.lokaal,'type':'Vast'} for r in df.itertuples(index=False)])
