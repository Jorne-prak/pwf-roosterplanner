"""PWF 0.6 step 3: deterministic validation of the central fictional workbook."""
import re
import pandas as pd

DAYS = {'Ma','Di','Wo','Do','Vr'}
DAY_ORDER = ['Ma','Di','Wo','Do','Vr']
COLUMNS = {
    'Leerlingen':['leerling','leerjaar','stage','vakken','hoofdvak'],
    'Docenten':['docent','vakken','beschikbaar'],
    'Vakken':['vak','blokken','max_groep'],
    'VasteBlokken':['leerling','dag','blok','activiteit'],
    'VasteAVO':['leerling','dag','blok','vak','docent','lokaal'],
    'Groepsstage':['leerling','stagegroep','stagedagen'],
    'Praktijkgroepen':['leerling','vak','praktijkgroep'],
    'Lokalen':['lokaal','type'],
}

def tokens(value):
    return [s.strip() for s in str(value).split(',') if s.strip()]

def check(data):
    issues=[]
    def report(sheet,row,field,message):
        issues.append({'Tabblad':sheet,'Excel-rij':row,'Kolom':field,'Probleem':message})
    if any(k not in data for k in COLUMNS):
        for k in COLUMNS:
            if k not in data:report(k,1,'Tabblad','Ontbrekend tabblad')
        return pd.DataFrame(issues)
    for sheet,cols in COLUMNS.items():
        for col in cols:
            if col not in data[sheet].columns:report(sheet,1,col,'Verplichte kolom ontbreekt')
    if issues:return pd.DataFrame(issues)
    students=data['Leerlingen']; teachers=data['Docenten']; subjects=data['Vakken']; rooms=data['Lokalen']
    student_ids=set(students.leerling); teacher_ids=set(teachers.docent); subject_ids=set(subjects.vak); room_ids=set(rooms.lokaal)
    for sheet,col in [('Leerlingen','leerling'),('Docenten','docent'),('Vakken','vak'),('Lokalen','lokaal')]:
        df=data[sheet]
        if df.empty and sheet!='Lokalen':report(sheet,1,col,'Tabel is leeg')
        for i,r in df.iterrows():
            v=r[col]
            if not v:report(sheet,i+2,col,'Verplichte code ontbreekt')
            if v and df[col].duplicated(keep=False).loc[i]:report(sheet,i+2,col,'Dubbele code')
    for i,r in students.iterrows():
        row=i+2;sid=r.leerling
        if not re.fullmatch(r'(?:TEST\w+|Leerling\d+)',sid,re.I):report('Leerlingen',row,'leerling','Gebruik een fictieve leerlingcode')
        try:year=int(r.leerjaar)
        except ValueError:year=0
        if year not in (3,4,5):report('Leerlingen',row,'leerjaar','Test ondersteunt leerjaar 3, 4 of 5')
        days=tokens(r.stage)
        if len(days)!=len(set(days)) or not set(days)<=DAYS:report('Leerlingen',row,'stage','Stagedagen ongeldig of dubbel')
        if year==3 and len(days)!=2:report('Leerlingen',row,'stage','Leerjaar 3 heeft 2 stagedagen')
        if year in (4,5) and len(days) not in (3,4):report('Leerlingen',row,'stage','Leerjaar 4/5 heeft 3 of 4 stagedagen')
        chosen=tokens(r.vakken)
        if len(chosen)!=len(set(chosen)):report('Leerlingen',row,'vakken','Dubbele vakkeuze')
        for v in chosen+([r.hoofdvak] if r.hoofdvak else []):
            if v not in subject_ids:report('Leerlingen',row,'vakken','Onbekend vak: '+v)
        if r.hoofdvak and r.hoofdvak in chosen:report('Leerlingen',row,'hoofdvak','Hoofdvak ook bij vakken ingevuld')
        if r.hoofdvak=='Horeca' and 'HACCP' not in subject_ids:report('Vakken',1,'vak','HACCP ontbreekt terwijl Horeca als hoofdvak is gekozen')
        if r.hoofdvak and r.hoofdvak in subject_ids:
            try:duration=int(subjects.loc[subjects.vak==r.hoofdvak,'blokken'].iloc[0])
            except (ValueError,TypeError):duration=0
            if duration!=2:report('Leerlingen',row,'hoofdvak','Een hoofdvak moet precies twee aaneengesloten blokken duren')
        if r.hoofdvak=='Horeca' and 'HACCP' in subject_ids:
            try:haccp_duration=int(subjects.loc[subjects.vak=='HACCP','blokken'].iloc[0])
            except (ValueError,TypeError):haccp_duration=0
            if haccp_duration!=1:report('Vakken',1,'blokken','HACCP moet één blok duren')
    for i,r in teachers.iterrows():
        row=i+2
        if not re.fullmatch(r'(?:DOC\w+|Docent\d+)',r.docent,re.I):report('Docenten',row,'docent','Gebruik een fictieve docentcode')
        for v in tokens(r.vakken):
            if v not in subject_ids:report('Docenten',row,'vakken','Onbekend vak: '+v)
        for slot in tokens(r.beschikbaar):
            if not re.fullmatch(r'(Ma|Di|Wo|Do|Vr)[123]',slot):report('Docenten',row,'beschikbaar','Ongeldig tijdslot: '+slot)
    for i,r in subjects.iterrows():
        try:duration=int(r.blokken);cap=int(r.max_groep)
        except ValueError:duration=cap=0
        if duration not in (1,2,3):report('Vakken',i+2,'blokken','Lesduur moet 1, 2 of 3 zijn')
        if not 1<=cap<=12:report('Vakken',i+2,'max_groep','Groepsgrootte moet 1 t/m 12 zijn')
    group_days={};group_members={};effective_stage={r.leerling:set(tokens(r.stage)) for r in students.itertuples(index=False)}
    for i,r in data['Groepsstage'].iterrows():
        row=i+2
        if r.leerling not in student_ids:report('Groepsstage',row,'leerling','Onbekende leerling');continue
        year=students.loc[students.leerling==r.leerling,'leerjaar'].iloc[0]
        if year!='3':report('Groepsstage',row,'leerling','Alleen klas 3 mag in een groepsstage')
        days=tokens(r.stagedagen)
        if len(days)!=2 or len(set(days))!=2 or not set(days)<=DAYS:report('Groepsstage',row,'stagedagen','Twee verschillende geldige stagedagen vereist')
        if not r.stagegroep:report('Groepsstage',row,'stagegroep','Groepscode ontbreekt')
        if r.stagegroep in group_days and set(days)!=group_days[r.stagegroep]:report('Groepsstage',row,'stagedagen','Verschillende dagen binnen dezelfde stagegroep')
        group_days[r.stagegroep]=set(days)
        group_members.setdefault(r.leerling,[]).append(row)
        effective_stage[r.leerling]=set(days)
    for sid,rows in group_members.items():
        if len(rows)>1:report('Groepsstage',rows[-1],'leerling','Leerling staat in meerdere stagegroepen')
    if not data['Groepsstage'].empty:
        for i,r in students.iterrows():
            if r.leerjaar=='3' and r.leerling not in group_members:report('Groepsstage',1,'leerling',f'{r.leerling} ontbreekt in groepsstage')
    fixed_student={};fixed_teacher={};fixed_room={}
    def place(sheet,row,sid,day,block,activity,teacher='',room=''):
        slot=(day,block)
        if sid not in student_ids:report(sheet,row,'leerling','Onbekende leerling')
        if day not in DAYS or block not in ('1','2','3'):report(sheet,row,'dag/blok','Ongeldige dag of blok');return
        if day in effective_stage.get(sid,set()):report(sheet,row,'dag','Vaste les valt op stagedag')
        if (sid,slot) in fixed_student:report(sheet,row,'leerling',f'Dubbele vaste reservering met {fixed_student[(sid,slot)]}')
        fixed_student[(sid,slot)]=f'{sheet} rij {row}'
        group=(day,block,activity,teacher,room)
        if teacher:
            if teacher not in teacher_ids:report(sheet,row,'docent','Onbekende docent')
            else:
                teacher_row=teachers.loc[teachers.docent==teacher].iloc[0]
                if f'{day}{block}' not in tokens(teacher_row.beschikbaar):report(sheet,row,'docent','Docent niet beschikbaar')
                if activity not in tokens(teacher_row.vakken):report(sheet,row,'docent','Docent niet gekoppeld aan dit vak')
            key=(teacher,slot)
            if key in fixed_teacher and fixed_teacher[key]!=group:report(sheet,row,'docent','Docent tegelijkertijd in andere vaste groep')
            fixed_teacher[key]=group
        if room:
            if room not in room_ids:report(sheet,row,'lokaal','Onbekend lokaal')
            key=(room,slot)
            if key in fixed_room and fixed_room[key]!=group:report(sheet,row,'lokaal','Lokaal tegelijkertijd in andere vaste groep')
            fixed_room[key]=group
    for i,r in data['VasteBlokken'].iterrows():place('VasteBlokken',i+2,r.leerling,r.dag,r.blok,r.activiteit)
    for i,r in data['VasteAVO'].iterrows():
        if r.vak!='AVO':report('VasteAVO',i+2,'vak','Alleen AVO in dit tabblad')
        place('VasteAVO',i+2,r.leerling,r.dag,r.blok,r.vak,r.docent,r.lokaal)
    group_info={};assignments=set()
    for i,r in data['Praktijkgroepen'].iterrows():
        row=i+2
        if r.leerling not in student_ids:report('Praktijkgroepen',row,'leerling','Onbekende leerling')
        if r.vak not in subject_ids:report('Praktijkgroepen',row,'vak','Onbekend vak')
        if not r.praktijkgroep:report('Praktijkgroepen',row,'praktijkgroep','Groepscode ontbreekt')
        if (r.leerling,r.vak) in assignments:report('Praktijkgroepen',row,'leerling','Leerling dubbel ingedeeld bij vak')
        assignments.add((r.leerling,r.vak))
        if r.leerling in student_ids and r.vak not in tokens(students.loc[students.leerling==r.leerling,'vakken'].iloc[0]):report('Praktijkgroepen',row,'vak','Leerling heeft dit vak niet gekozen')
        group_info.setdefault(r.praktijkgroep,[]).append((r.vak,row))
    for code,items in group_info.items():
        if len({v for v,_ in items})>1:report('Praktijkgroepen',items[-1][1],'praktijkgroep','Groepcode gebruikt voor verschillende vakken')
        if len(items)>12:report('Praktijkgroepen',items[-1][1],'praktijkgroep',f'Groep {code} heeft meer dan 12 leerlingen')
        vak=items[0][0]
        if vak in subject_ids:
            try:cap=int(subjects.loc[subjects.vak==vak,'max_groep'].iloc[0])
            except ValueError:cap=0
            if len(items)>cap:report('Praktijkgroepen',items[-1][1],'praktijkgroep','Groep groter dan vakcapaciteit')
    return pd.DataFrame(issues,columns=['Tabblad','Excel-rij','Kolom','Probleem'])
