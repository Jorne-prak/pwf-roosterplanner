"""Hoofdvakcontrole: twee blokken verplicht, aansluitend niet verplicht."""
import pandas as pd
from roostercontrole_v06 import audit as basis_audit

def aandachtspunten(rooster,data):
    result=[]
    for row in data['Leerlingen'].to_dict('records'):
        sid=str(row['leerling']);subject=str(row.get('hoofdvak','')).strip()
        if not subject:continue
        lessons=rooster[(rooster.leerling.astype(str)==sid)&(rooster.vak.astype(str)==subject)]
        if len(lessons)!=2:continue
        slots=[(str(r.dag),int(r.blok)) for r in lessons.itertuples(index=False)]
        if not (slots[0][0]==slots[1][0] and abs(slots[0][1]-slots[1][1])==1):
            result.append({'Leerling':sid,'Hoofdvak':subject,'Status':'Aandachtspunt', 'Toelichting':'Twee losse hoofdvakblokken.'})
    return pd.DataFrame(result,columns=['Leerling','Hoofdvak','Status','Toelichting'])

def audit(rooster,data):
    adapted=dict(data);students=data['Leerlingen'].copy()
    heads=[(str(r['leerling']),str(r.get('hoofdvak','')).strip()) for r in students.to_dict('records')]
    students['hoofdvak']='';adapted['Leerlingen']=students
    issues=basis_audit(rooster,adapted)
    problems=[]
    for sid,subject in heads:
        if not subject:continue
        rows=rooster[(rooster.leerling.astype(str)==sid)&(rooster.vak.astype(str)==subject)]
        if len(rows)!=2:problems.append({'Controle':'Hoofdvak lesduur','Leerling/groep':sid,'Dag':'','Blok':'','Toelichting':f'{subject}: verwacht 2 blokken, gevonden {len(rows)}'})
        if subject=='Horeca' and not ((rooster.leerling.astype(str)==sid)&(rooster.vak.astype(str)=='HACCP')).any():
            problems.append({'Controle':'HACCP verplicht','Leerling/groep':sid,'Dag':'','Blok':'','Toelichting':'Horeca vereist HACCP'})
    return pd.concat([issues,pd.DataFrame(problems)],ignore_index=True) if problems else issues
