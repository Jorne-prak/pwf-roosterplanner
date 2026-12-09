import streamlit as st
import pandas as pd
from ortools.sat.python import cp_model
from import_roosters import read_roster, timetable, inspect
from analyse_roosters import analyseer_rooster, voorgestelde_vaste_lessen
from vaste_blokken import read_fixed, blocked
from vaste_avo import read_avo, validate_avo, fixed_rows
from stage_rooster import stage_issues, stage_rows, stage_overview
from groepsstage import read_groups, apply_groups, mark_group_stage
from praktijkgroepen import read_practice, validate_practice, annotate_groups

st.set_page_config(page_title='PWF Roosterplanner', layout='wide')
st.title('PWF Roosterplanner')
st.caption('Versie 0.5 stap 5 | Praktijkgroepen | Alleen fictieve codes')
DAYS=['Ma','Di','Wo','Do','Vr']
BLOCKS=[1,2,3]

@st.cache_data
def examples():
    students=pd.DataFrame([
        {'leerling':'TEST01','leerjaar':3,'stage':'Ma,Di','vakken':'Techniek,Groen','hoofdvak':''},
        {'leerling':'TEST04','leerjaar':3,'stage':'Ma,Di','vakken':'','hoofdvak':''},
        {'leerling':'TEST02','leerjaar':4,'stage':'Ma,Di,Wo','vakken':'Techniek','hoofdvak':'Horeca'},
        {'leerling':'TEST03','leerjaar':5,'stage':'Ma,Di,Wo,Do','vakken':'Groen','hoofdvak':''},
    ])
    teachers=pd.DataFrame([
        {'docent':'DOC01','vakken':'Techniek','beschikbaar':'Wo1,Wo2,Wo3,Do1,Do2,Do3,Vr1,Vr2,Vr3'},
        {'docent':'DOC02','vakken':'Groen','beschikbaar':'Wo1,Wo2,Wo3,Do1,Do2,Do3,Vr1,Vr2,Vr3'},
        {'docent':'DOC03','vakken':'Horeca,HACCP','beschikbaar':'Do1,Do2,Do3,Vr1,Vr2,Vr3'},
    ])
    subjects=pd.DataFrame([
        {'vak':'Techniek','blokken':1,'max_groep':12},
        {'vak':'Groen','blokken':1,'max_groep':12},
        {'vak':'Horeca','blokken':2,'max_groep':12},
        {'vak':'HACCP','blokken':1,'max_groep':12},
    ])
    return students,teachers,subjects

def tokens(v):
    return [x.strip() for x in str(v).split(',') if x.strip() and x.strip().lower()!='nan']

def solve(students,teachers,subjects,fixed=None,avo=None,practice=None):
    fixed = set(fixed) if fixed is not None else set()
    avo = avo if avo is not None else pd.DataFrame(columns=['leerling','dag','blok','vak','docent','lokaal'])
    fixed |= {(r.leerling,f"{r.dag}{r.blok}") for r in avo.itertuples(index=False)}
    occupied_teacher={(r.docent,f"{r.dag}{r.blok}") for r in avo.itertuples(index=False)}
    practice = practice if practice is not None else pd.DataFrame(columns=['leerling','vak','praktijkgroep'])
    problems=validate_practice(practice,students,subjects) if not practice.empty else []
    problems += stage_issues(students)
    subject_info={str(r.vak).strip():(int(r.blokken),int(r.max_groep)) for r in subjects.itertuples(index=False)}
    if any(n<1 or cap<1 or cap>12 for n,cap in subject_info.values()):
        return None,['Vakken moeten minimaal 1 blok hebben en een maximale groepsgrootte van 1 t/m 12.']
    if len(set(students.leerling))!=len(students) or len(set(teachers.docent))!=len(teachers):
        return None,['Leerlingcodes en docentcodes moeten uniek zijn.']
    teacher_info={str(r.docent):(set(tokens(r.vakken)),set(tokens(r.beschikbaar))) for r in teachers.itertuples(index=False)}
    requests=[]
    for r in students.itertuples(index=False):
        sid=str(r.leerling)
        stage=set(tokens(r.stage))
        if any(d not in DAYS for d in stage): problems.append(f'{sid}: onbekende stagedag.')
        head=str(r.hoofdvak).strip()
        if head.lower()=='nan': head=''
        chosen=tokens(r.vakken)
        if head:
            chosen=[v for v in chosen if v!=head]+[head]
            if head=='Horeca' and 'HACCP' not in chosen: chosen.append('HACCP')
        if len(set(chosen))!=len(chosen): problems.append(f'{sid}: dubbel gekozen vak.')
        for subject in chosen:
            if subject not in subject_info: problems.append(f'{sid}: onbekend vak {subject}.')
            else:
                duration=subject_info[subject][0]
                if subject==head and duration!=2: problems.append(f'{sid}: hoofdvak {head} moet 2 blokken hebben.')
                requests.extend([(sid,subject,i) for i in range(duration)])
        if len(requests)>10000: problems.append('Te veel lesaanvragen.')
    if problems: return None,problems
    m=cp_model.CpModel()
    slots=[f'{d}{b}' for d in DAYS for b in BLOCKS]
    choices={}; by_student_slot={}; by_teacher_slot={}; by_group_slot={}
    for idx,(sid,subject,part) in enumerate(requests):
        stage=set(tokens(students.loc[students.leerling==sid,'stage'].iloc[0]))
        options=[]
        for slot in slots:
            if slot[:2] in stage or (sid,slot) in fixed: continue
            for teacher,(subjects_t,available) in teacher_info.items():
                if subject not in subjects_t or slot not in available or (teacher,slot) in occupied_teacher: continue
                var=m.NewBoolVar(f'x_{idx}_{slot}_{teacher}')
                choices[(idx,slot,teacher)]=var;options.append(var)
                by_student_slot.setdefault((sid,slot),[]).append(var)
                by_teacher_slot.setdefault((teacher,slot),[]).append(var)
                by_group_slot.setdefault((subject,teacher,slot),[]).append(var)
        if not options: problems.append(f'{sid}: geen beschikbaar lesmoment/docent voor {subject}.')
        else: m.Add(sum(options)==1)
    if problems: return None,problems
    # Every member of an explicitly defined group must share the same teacher and slot.
    for (subject,group),part in practice.groupby(['vak','praktijkgroep']):
        members=list(part.leerling)
        if len(members)<2:continue
        candidates=sorted({(slot,teacher) for (idx,slot,teacher) in choices if requests[idx][0] in members and requests[idx][1]==subject})
        for slot,teacher in candidates:
            vars_for=[]
            for sid in members:
                matches=[v for (idx,s,t),v in choices.items() if s==slot and t==teacher and requests[idx][0]==sid and requests[idx][1]==subject]
                vars_for.append(sum(matches) if matches else 0)
            for v in vars_for[1:]:m.Add(vars_for[0]==v)
    for values in by_student_slot.values():m.Add(sum(values)<=1)
    # A teacher can run one subject/group per slot. Different students may join the same group.
    group_active={}
    for (subject,teacher,slot),values in by_group_slot.items():
        active=m.NewBoolVar(f'group_{subject}_{teacher}_{slot}')
        group_active[(subject,teacher,slot)]=active
        m.Add(sum(values)<=subject_info[subject][1]*active)
        m.Add(sum(values)>=active)
    for teacher in teacher_info:
        for slot in slots:
            m.Add(sum(active for (subject,t,s),active in group_active.items() if t==teacher and s==slot)<=1)
    solver=cp_model.CpSolver();solver.parameters.max_time_in_seconds=15
    status=solver.Solve(m)
    if status not in (cp_model.OPTIMAL,cp_model.FEASIBLE):return None,['Geen passend rooster gevonden binnen de ingestelde rekentijd. Controleer de beschikbare blokken, stagedagen en groepscapaciteit.']
    rows=[]
    for (idx,slot,teacher),var in choices.items():
        if solver.Value(var):
            sid,subject,part=requests[idx]
            rows.append({'leerling':sid,'dag':slot[:2],'blok':int(slot[2:]),'vak':subject,'docent':teacher,'lokaal':'','type':'Flexibel'})
    result=pd.concat([pd.DataFrame(rows,columns=['leerling','dag','blok','vak','docent','lokaal','type']),fixed_rows(avo),stage_rows(students)],ignore_index=True)
    return result.sort_values(['leerling','dag','blok']).reset_index(drop=True),[]

st.info('Deze stap ondersteunt vaste AVO-groepen inclusief docent en lokaal. Flexibele lessen hebben nog geen lokaalplanning; gekoppelde hoofdvakblokken en Presentis-import volgen later.')
students0,teachers0,subjects0=examples()
t1,t2,t3,t4,t5=st.tabs(['Leerlingen','Docenten','Vakken','Proefrooster berekenen','Bestaand rooster importeren'])
with t1:
    st.write('Stage: Ma,Di,Wo,Do,Vr. Eén hoofdvak per leerling, of leeg. Vakken gescheiden door komma’s.')
    students=st.data_editor(students0,num_rows='dynamic',use_container_width=True,key='students')
with t2:
    st.write('Beschikbare blokken als Wo1,Wo2,Do3; vakken gescheiden door komma’s.')
    teachers=st.data_editor(teachers0,num_rows='dynamic',use_container_width=True,key='teachers')
with t3:
    st.write('Maximaal 12 leerlingen per praktijkgroep.')
    subjects=st.data_editor(subjects0,num_rows='dynamic',use_container_width=True,key='subjects')
with t4:
    st.subheader('Versie 0.5 - stap 1: vaste leerlingblokken')
    st.caption('Optionele fictieve CSV: leerling;dag;blok;activiteit. Reservering blokkeert alleen leerling.')
    fixed_upload=st.file_uploader('Vaste blokken',type=['csv','xlsx'],key='fixed_upload')
    fixed_slots=set()
    fixed_valid=True
    if fixed_upload is not None:
        try:
            fixed_table=read_fixed(fixed_upload)
            fixed_slots=blocked(fixed_table,students)
            st.success(f'{len(fixed_slots)} blokken gereserveerd.')
            st.dataframe(fixed_table,use_container_width=True)
        except Exception as exc:
            fixed_valid=False
            st.error(str(exc))
    st.subheader('Stap 2: vaste AVO-lessen met docent en lokaal')
    st.caption('CSV: leerling;dag;blok;vak;docent;lokaal. Herhaal dezelfde groepsles per deelnemende leerling.')
    avo_upload=st.file_uploader('Vaste AVO-lessen (optioneel)',type=['csv','xlsx'],key='avo_upload')
    avo_table=pd.DataFrame(columns=['leerling','dag','blok','vak','docent','lokaal'])
    avo_valid=True
    if avo_upload is not None:
        try:
            avo_table=read_avo(avo_upload)
            issues=validate_avo(avo_table,students,teachers,fixed_slots)
            if issues:
                avo_valid=False
                for issue in issues:st.error(issue)
            else:
                st.success(f'{len(avo_table)} vaste AVO-plaatsingen voor {avo_table.leerling.nunique()} leerlingen.')
                st.dataframe(avo_table,use_container_width=True)
        except Exception as exc:
            avo_valid=False
            st.error(f'AVO-invoer ongeldig: {exc}')
    if fixed_upload is not None and avo_upload is not None:
        st.caption('Gebruik geen overlappende reserveringen in de twee bestanden.')
    st.subheader('Stap 3: stageblokken')
    st.caption('Stage komt uit de kolom stage bij Leerlingen. Iedere stagedag blokkeert blok 1, 2 en 3.')
    st.subheader('Stap 4: groepsstage klas 3')
    st.caption('Upload optioneel CSV met leerling;stagegroep;stagedagen. Alle klas-3-leerlingen moeten zijn ingedeeld. De groepsdagen vervangen hun individuele stagedagen in deze berekening.')
    group_upload=st.file_uploader('Groepsstage-indeling (optioneel)',type=['csv','xlsx'],key='group_stage_upload')
    group_valid=True
    group_students=students.copy()
    if group_upload is not None:
        try:
            group_table=read_groups(group_upload)
            group_students=apply_groups(students,group_table)
            st.success(f'{group_table.stagegroep.nunique()} stagegroep(en), {len(group_table)} klas-3-leerlingen ingedeeld.')
            st.dataframe(group_table,use_container_width=True)
        except Exception as exc:
            group_valid=False
            st.error(f'Groepsstage ongeldig: {exc}')
    if group_valid and avo_upload is not None:
        effective_avo_issues=validate_avo(avo_table,group_students,teachers,fixed_slots)
        if effective_avo_issues:
            group_valid=False
            for msg in effective_avo_issues:st.error(msg)
    if group_valid and fixed_upload is not None:
        try:
            blocked(fixed_table,group_students)
        except Exception as exc:
            group_valid=False
            st.error(f'Vast blok botst met groepsstage: {exc}')
    stage_errors=stage_issues(group_students)
    if stage_errors:
        for msg in stage_errors:st.error(msg)
    else:
        overview=stage_overview(group_students)
        st.success(f'{len(overview)} fictieve leerling-stagedagen: {len(overview)*3} stageblokken.')
        st.dataframe(overview,use_container_width=True)
    st.subheader('Stap 5: gezamenlijke praktijkgroepen (klas 3, 4 en 5)')
    st.caption('CSV: leerling;vak;praktijkgroep. Leden van dezelfde groep krijgen hetzelfde vak, op hetzelfde moment, bij dezelfde docent.')
    practice_upload=st.file_uploader('Praktijkgroepen (optioneel)',type=['csv','xlsx'],key='practice_upload')
    practice_table=pd.DataFrame(columns=['leerling','vak','praktijkgroep'])
    practice_valid=True
    if practice_upload is not None:
        try:
            practice_table=read_practice(practice_upload)
            problems_practice=validate_practice(practice_table,group_students,subjects)
            if problems_practice:
                practice_valid=False
                for msg in problems_practice:st.error(msg)
            else:
                st.success(f'{practice_table.praktijkgroep.nunique()} praktijkgroep(en) ingelezen.')
                st.dataframe(practice_table,use_container_width=True)
        except Exception as exc:
            practice_valid=False
            st.error(f'Praktijkgroepen ongeldig: {exc}')
    if st.button('Bereken proefrooster',type='primary',disabled=not (fixed_valid and avo_valid and group_valid and practice_valid and not stage_errors)):
        st.session_state.pop('proefrooster_resultaat_v05',None)
        try:
            result,errors=solve(group_students,teachers,subjects,fixed_slots,avo_table,practice_table)
            if errors:
                for err in errors:st.error(err)
            else:
                st.session_state['proefrooster_resultaat_v05']=annotate_groups(mark_group_stage(result,group_students),practice_table)
                st.success('Proefrooster berekend. Controleer de uitkomst altijd handmatig.')
        except Exception as exc:
            st.error(f'Controleer de invoer: {exc}')

    if "proefrooster_resultaat_v05" in st.session_state:
        result=st.session_state["proefrooster_resultaat_v05"]
        st.dataframe(result,use_container_width=True)
        if 'praktijkgroep' in result.columns:
            st.subheader('Geplande praktijkgroepen')
            pgroup=result[result.praktijkgroep.ne('')]
            if not pgroup.empty:
                summary=pgroup.groupby(['praktijkgroep','vak','dag','blok','docent'],as_index=False).agg(aantal_leerlingen=('leerling','nunique'),leerlingen=('leerling',lambda s:', '.join(sorted(set(s)))))
                st.dataframe(summary,use_container_width=True)
                st.download_button('Download praktijkgroepen',summary.to_csv(index=False,sep=';').encode('utf-8-sig'),'PWF_praktijkgroepen_v05.csv',mime='text/csv')
        st.caption('Stage is zichtbaar als drie blokken per stagedag. Groepsstage heeft een stagegroepcode; AVO staat als Vast.')
        sid=st.selectbox('Bekijk weekrooster van leerling',sorted(result.leerling.unique()),key='stage_student')
        week=result[result.leerling==sid].copy()
        week['omschrijving']=week.apply(lambda r:('Stage '+str(r['stagegroep']) if r['type']=='Stage' and r.get('stagegroep','') else r['vak']+(' ['+r['praktijkgroep']+']' if r.get('praktijkgroep','') else ''))+' ('+r['type']+')',axis=1)
        view=week.pivot_table(index='blok',columns='dag',values='omschrijving',aggfunc=lambda x:' / '.join(x))
        st.dataframe(view.reindex(index=[1,2,3],columns=DAYS).fillna(''),use_container_width=True)
        st.download_button('Download rooster (CSV)',result.to_csv(index=False).encode('utf-8-sig'),'proefrooster.csv','text/csv')

with t5:
    st.subheader('Bestaande Presentis-roosters bekijken')
    st.warning('Alleen gepseudonimiseerde CSV of Excel uploaden. Geen namen, leerlingnummers of andere herleidbare gegevens. Deze testapp heeft geen privacy- of beveiligingsreview gehad.')
    st.write('Gebruik het lesregelbestand met kolommen: '+', '.join(['leerling','klas','dag','lesuur','vak','start','einde','lokaal','docent']))
    upload=st.file_uploader('Kies een CSV of Excel met fictieve leerling- en docentcodes',type=['csv','xlsx'],key='import_rooster')
    if upload is not None:
        try:
            ref=read_roster(upload)
            st.success(f'{ref.leerling.nunique()} leerlingcodes en {len(ref)} lesregels ingelezen.')
            a,b,c=st.columns(3)
            a.metric('Leerlingen',ref.leerling.nunique())
            b.metric('Vakken',ref.vak.nunique())
            c.metric('Klassen',ref.klas.nunique())
            mode=st.radio('Bekijk rooster van', ['Leerling','Docent','Klas'],horizontal=True)
            field={'Leerling':'leerling','Docent':'docent','Klas':'klas'}[mode]
            choices=sorted(x for x in ref[field].unique() if x)
            if choices:
                selected=st.selectbox('Selecteer '+mode.lower(),choices)
                st.dataframe(timetable(ref,field,selected),use_container_width=True)
            groups,dupes,tconf,rconf,over=inspect(ref)
            with st.expander('Roosteranalyse en controles',expanded=True):
                st.write('Voorlopige lesgroepen (zelfde dag, lesuur, vak, docent en lokaal):',len(groups))
                st.write('Dubbele leerlingbezettingen:',len(dupes),'regels')
                st.write('Mogelijke docentconflicten:',len(tconf))
                st.write('Mogelijke lokaalconflicten:',len(rconf))
                st.write('Mogelijk te grote praktijkgroepen (>12):',len(over))
                st.caption('Dit zijn signalen, geen bewezen fouten. Dezelfde docent kan meerdere leerlingen in één groep lesgeven. Capaciteit en vaktype vereisen schoolcontrole.')
                st.dataframe(groups.head(500),use_container_width=True)
            st.subheader('Versie 0.4: uitgebreide analyse')
            groepen, conflicten = analyseer_rooster(ref)
            st.caption('Groepsidentificatie: dezelfde dag, lesuur, vak, docent en lokaal. Het is een voorstel, geen bevestigde groepsindeling.')
            praktijk=st.checkbox('Toon alleen mogelijke praktijkgroepen',value=True)
            toon=groepen[groepen['mogelijk_praktijk']] if praktijk else groepen
            st.dataframe(toon, use_container_width=True)
            st.download_button('Download groepsoverzicht',groepen.to_csv(index=False,sep=';').encode('utf-8-sig'),'PWF_groepen_v04.csv',mime='text/csv')
            st.subheader('Conflicten per lesuur')
            if conflicten.empty:
                st.success('Geen conflicten gedetecteerd in de aangeleverde testgegevens.')
            else:
                st.warning(f'{len(conflicten)} mogelijke conflicten gevonden; controleer deze handmatig.')
                st.dataframe(conflicten,use_container_width=True)
                st.download_button('Download conflictmeldingen',conflicten.to_csv(index=False,sep=';').encode('utf-8-sig'),'PWF_conflicten_v04.csv',mime='text/csv')
            st.subheader('Vaste lessen: voorstellen ter beoordeling')
            st.caption('De app zet niets automatisch vast. AVO, stage en mentortijd zijn alleen kandidaten; ook andere lessen kunnen vast zijn.')
            voorstellen=voorgestelde_vaste_lessen(groepen)
            st.dataframe(voorstellen,use_container_width=True)
            st.download_button('Download voorstellen vaste lessen',voorstellen.to_csv(index=False,sep=';').encode('utf-8-sig'),'PWF_vaste_lessen_voorstellen_v04.csv',mime='text/csv')
            st.download_button('Download ingelezen lesregels (controle-CSV)',ref.to_csv(index=False,sep=';').encode('utf-8-sig'),'PWF_gecontroleerde_lesregels.csv',mime='text/csv')
            st.info('Dit is een alleen-lezen referentierooster. Het wijzigt de automatische roosterberekening niet en is geen Presentis-importexport.')
        except Exception as exc:
            st.error(f'Import niet mogelijk: {exc}')
