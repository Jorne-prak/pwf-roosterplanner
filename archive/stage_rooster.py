"""Stage is derived from the existing fictional student table, not uploaded personal data."""
import pandas as pd
DAYS=['Ma','Di','Wo','Do','Vr']
COLUMNS=['leerling','dag','blok','vak','docent','lokaal','type']

def stage_days(value):
    if pd.isna(value):return []
    return [v.strip() for v in str(value).split(',') if v.strip()]

def stage_issues(students):
    issues=[]
    for r in students.itertuples(index=False):
        sid=str(r.leerling)
        days=stage_days(r.stage)
        if len(days)!=len(set(days)):issues.append(f'{sid}: dubbele stagedag.')
        if any(d not in DAYS for d in days):issues.append(f'{sid}: onbekende stagedag; gebruik Ma,Di,Wo,Do,Vr.')
        try:year=int(r.leerjaar)
        except (ValueError,TypeError):issues.append(f'{sid}: ongeldig leerjaar.');continue
        if year==3 and len(days)!=2:issues.append(f'{sid}: klas 3 vereist 2 stagedagen.')
        elif year in (4,5) and len(days) not in (3,4):issues.append(f'{sid}: klas {year} vereist 3 of 4 stagedagen.')
        elif year not in (3,4,5):issues.append(f'{sid}: deze test ondersteunt leerjaar 3, 4 en 5.')
    return issues

def stage_rows(students):
    rows=[]
    for r in students.itertuples(index=False):
        for day in stage_days(r.stage):
            for block in (1,2,3):
                rows.append({'leerling':str(r.leerling),'dag':day,'blok':block,'vak':'Stage','docent':'','lokaal':'','type':'Stage'})
    return pd.DataFrame(rows,columns=COLUMNS)

def stage_overview(students):
    records=[]
    for r in students.itertuples(index=False):
        for day in stage_days(r.stage):records.append({'leerling':str(r.leerling),'leerjaar':int(r.leerjaar),'dag':day})
    return pd.DataFrame(records,columns=['leerling','leerjaar','dag'])
