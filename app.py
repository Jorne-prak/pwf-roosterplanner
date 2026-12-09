import io
import re
import streamlit as st
import pandas as pd
from ortools.sat.python import cp_model

st.set_page_config(page_title="PWF Roosterplanner 0.2", layout="wide")
DAYS = ["Ma", "Di", "Wo", "Do", "Vr"]
BLOCKS = [1, 2, 3]
STUDENT_COLS = ["leerling", "leerjaar", "stage", "vakken", "hoofdvak"]
TEACHER_COLS = ["docent", "vakken", "beschikbaar"]
SUBJECT_COLS = ["vak", "blokken", "max_groep"]

@st.cache_data
def examples():
    students = pd.DataFrame([
        {"leerling": "TEST01", "leerjaar": 3, "stage": "Ma,Di", "vakken": "Techniek,Groen", "hoofdvak": ""},
        {"leerling": "TEST02", "leerjaar": 4, "stage": "Ma,Di,Wo", "vakken": "Techniek", "hoofdvak": "Horeca"},
        {"leerling": "TEST03", "leerjaar": 5, "stage": "Ma,Di,Wo,Do", "vakken": "Groen", "hoofdvak": ""},
    ])
    teachers = pd.DataFrame([
        {"docent": "DOC01", "vakken": "Techniek", "beschikbaar": "Wo1,Wo2,Wo3,Do1,Do2,Do3,Vr1,Vr2,Vr3"},
        {"docent": "DOC02", "vakken": "Groen", "beschikbaar": "Wo1,Wo2,Wo3,Do1,Do2,Do3,Vr1,Vr2,Vr3"},
        {"docent": "DOC03", "vakken": "Horeca,HACCP", "beschikbaar": "Do1,Do2,Do3,Vr1,Vr2,Vr3"},
    ])
    subjects = pd.DataFrame([
        {"vak": "Techniek", "blokken": 1, "max_groep": 12},
        {"vak": "Groen", "blokken": 1, "max_groep": 12},
        {"vak": "Horeca", "blokken": 2, "max_groep": 12},
        {"vak": "HACCP", "blokken": 1, "max_groep": 12},
    ])
    return students, teachers, subjects

def tokens(value):
    if pd.isna(value):
        return []
    return [s.strip() for s in str(value).split(",") if s.strip()]

def clean(value):
    return "" if pd.isna(value) else str(value).strip()

def validate(students, teachers, subjects):
    errors = []
    for name, frame, columns in [("Leerlingen", students, STUDENT_COLS), ("Docenten", teachers, TEACHER_COLS), ("Vakken", subjects, SUBJECT_COLS)]:
        missing = set(columns) - set(frame.columns)
        if missing:
            errors.append(f"{name}: ontbrekende kolommen: {', '.join(sorted(missing))}.")
        if frame.empty:
            errors.append(f"{name}: tabel is leeg.")
    if errors:
        return errors
    for frame, col in [(students, "leerling"), (teachers, "docent"), (subjects, "vak")]:
        values = [clean(v) for v in frame[col]]
        if not all(values) or len(set(values)) != len(values):
            errors.append(f"{col}: codes/namen mogen niet leeg of dubbel zijn.")
    subject_info = {}
    for r in subjects.itertuples(index=False):
        try:
            duration, cap = int(r.blokken), int(r.max_groep)
            if duration not in (1, 2, 3) or not 1 <= cap <= 12:
                raise ValueError()
            subject_info[clean(r.vak)] = (duration, cap)
        except (ValueError, TypeError):
            errors.append(f"Vak {clean(r.vak)}: blokken moeten 1 t/m 3 zijn en max_groep 1 t/m 12.")
    for r in teachers.itertuples(index=False):
        for subject in tokens(r.vakken):
            if subject not in subject_info:
                errors.append(f"Docent {clean(r.docent)}: onbekend vak {subject}.")
        for slot in tokens(r.beschikbaar):
            if slot not in [f"{d}{b}" for d in DAYS for b in BLOCKS]:
                errors.append(f"Docent {clean(r.docent)}: ongeldig blok {slot}.")
    for r in students.itertuples(index=False):
        sid = clean(r.leerling)
        try:
            year = int(r.leerjaar)
            if year not in (3, 4, 5):
                errors.append(f"{sid}: versie 0.2 ondersteunt individuele roosters voor leerjaar 3, 4 en 5; klas 1/2 volgt later.")
        except (ValueError, TypeError):
            errors.append(f"{sid}: ongeldig leerjaar.")
            continue
        stage = tokens(r.stage)
        if len(stage) != len(set(stage)) or any(day not in DAYS for day in stage):
            errors.append(f"{sid}: stagedagen moeten uniek zijn en Ma,Di,Wo,Do,Vr gebruiken.")
        if year == 3 and len(stage) != 2:
            errors.append(f"{sid}: leerjaar 3 heeft precies twee stagedagen.")
        if year in (4, 5) and len(stage) not in (3, 4):
            errors.append(f"{sid}: leerjaar 4/5 heeft drie of vier stagedagen.")
        chosen = tokens(r.vakken)
        head = clean(r.hoofdvak)
        if len(chosen) != len(set(chosen)):
            errors.append(f"{sid}: vak dubbel gekozen.")
        for subject in set(chosen + ([head] if head else []) + (["HACCP"] if head == "Horeca" else [])):
            if subject not in subject_info:
                errors.append(f"{sid}: onbekend vak {subject}.")
        if head and head in subject_info and subject_info[head][0] != 2:
            errors.append(f"{sid}: hoofdvak {head} moet twee blokken duren.")
        if head and head in chosen:
            errors.append(f"{sid}: zet het hoofdvak alleen in kolom 'hoofdvak', niet ook bij 'vakken'.")
    return errors

def solve(students, teachers, subjects):
    errors = validate(students, teachers, subjects)
    if errors:
        return None, errors
    subject_info = {clean(r.vak): (int(r.blokken), int(r.max_groep)) for r in subjects.itertuples(index=False)}
    teacher_info = {clean(r.docent): (set(tokens(r.vakken)), set(tokens(r.beschikbaar))) for r in teachers.itertuples(index=False)}
    model = cp_model.CpModel()
    groups = {}
    student_slots = {}
    request_options = []
    options = []
    for r in students.itertuples(index=False):
        sid, stage, head = clean(r.leerling), set(tokens(r.stage)), clean(r.hoofdvak)
        chosen = tokens(r.vakken) + ([head] if head else [])
        if head == "Horeca" and "HACCP" not in chosen:
            chosen.append("HACCP")
        for subject in chosen:
            duration = subject_info[subject][0]
            req = []
            for day in DAYS:
                if day in stage:
                    continue
                for start in range(1, 5 - duration):
                    slots = tuple(f"{day}{b}" for b in range(start, start + duration))
                    for teacher, (skills, availability) in teacher_info.items():
                        if subject not in skills or not all(slot in availability for slot in slots):
                            continue
                        var = model.NewBoolVar(f"opt_{len(options)}")
                        req.append(var)
                        options.append((var, sid, subject, teacher, slots))
                        for slot in slots:
                            student_slots.setdefault((sid, slot), []).append(var)
                            groups.setdefault((subject, teacher, slot), []).append(var)
            if not req:
                errors.append(f"{sid}: geen passend aaneengesloten moment/docent voor {subject}.")
            else:
                model.Add(sum(req) == 1)
            request_options.append(req)
    if errors:
        return None, errors
    for vars_ in student_slots.values():
        model.Add(sum(vars_) <= 1)
    active = {}
    for key, vars_ in groups.items():
        subject, teacher, slot = key
        flag = model.NewBoolVar(f"group_{len(active)}")
        active[key] = flag
        model.Add(sum(vars_) <= subject_info[subject][1] * flag)
        model.Add(sum(vars_) >= flag)
    for teacher in teacher_info:
        for day in DAYS:
            for block in BLOCKS:
                model.Add(sum(flag for (subject, t, slot), flag in active.items() if t == teacher and slot == f"{day}{block}") <= 1)
    solver = cp_model.CpSolver()
    solver.parameters.max_time_in_seconds = 25
    status = solver.Solve(model)
    if status not in (cp_model.OPTIMAL, cp_model.FEASIBLE):
        return None, ["Geen passend rooster gevonden binnen 25 seconden. Controleer stagedagen, docentbeschikbaarheid en groepscapaciteit."]
    rows = []
    for var, sid, subject, teacher, slots in options:
        if solver.Value(var):
            for slot in slots:
                rows.append({"leerling": sid, "dag": slot[:2], "blok": int(slot[2:]), "vak": subject, "docent": teacher})
    result = pd.DataFrame(rows, columns=["leerling", "dag", "blok", "vak", "docent"])
    return result, []

def conflicts(result, students, teachers, subjects):
    issues = []
    if result is None or result.empty:
        return ["Er is geen rooster om te controleren."]
    for key, label in [(["leerling", "dag", "blok"], "Leerling dubbel ingeroosterd"), (["docent", "dag", "blok"], "Docent geeft gelijktijdig verschillende vakken")]:
        for values, part in result.groupby(key):
            if label.startswith("Leerling") and len(part) > 1:
                issues.append(f"{label}: {values}.")
            if label.startswith("Docent") and part.vak.nunique() > 1:
                issues.append(f"{label}: {values}.")
    caps = {clean(r.vak): int(r.max_groep) for r in subjects.itertuples(index=False)}
    for (subject, teacher, day, block), part in result.groupby(["vak", "docent", "dag", "blok"]):
        if len(part) > caps.get(subject, 0):
            issues.append(f"Groep te groot: {subject}, {teacher}, {day}{block} ({len(part)} leerlingen).")
    stage_map = {clean(r.leerling): set(tokens(r.stage)) for r in students.itertuples(index=False)}
    availability = {clean(r.docent): set(tokens(r.beschikbaar)) for r in teachers.itertuples(index=False)}
    for r in result.itertuples(index=False):
        if r.dag in stage_map.get(r.leerling, set()):
            issues.append(f"Stageconflict: {r.leerling}, {r.dag}{r.blok}.")
        if f"{r.dag}{r.blok}" not in availability.get(r.docent, set()):
            issues.append(f"Docent niet beschikbaar: {r.docent}, {r.dag}{r.blok}.")
    return list(dict.fromkeys(issues))

def grid(result, filter_column, selected):
    data = result[result[filter_column] == selected]
    cells = []
    for block in BLOCKS:
        row = {"Blok": f"Blok {block}"}
        for day in DAYS:
            match = data[(data.dag == day) & (data.blok == block)]
            if match.empty:
                row[day] = ""
            elif filter_column == "leerling":
                row[day] = " / ".join(f"{r.vak} ({r.docent})" for r in match.itertuples(index=False))
            elif filter_column == "docent":
                row[day] = " / ".join(f"{vak} ({len(part)} ll.)" for vak, part in match.groupby("vak"))
            else:
                row[day] = " / ".join(f"{teacher} ({len(part)} ll.)" for teacher, part in match.groupby("docent"))
        cells.append(row)
    return pd.DataFrame(cells).set_index("Blok")

def excel_template(students, teachers, subjects):
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        students.to_excel(writer, sheet_name="Leerlingen", index=False)
        teachers.to_excel(writer, sheet_name="Docenten", index=False)
        subjects.to_excel(writer, sheet_name="Vakken", index=False)
    return buffer.getvalue()

st.title("PWF Roosterplanner")
st.caption("Versie 0.2 | Browserapp | Uitsluitend fictieve leerlingcodes")
st.warning("Testversie. Nog geen vaste klasroosters voor klas 1/2, gezamenlijke AVO voor klas 3, lokalen of echte Presentis-import. Publiceer geen persoonsgegevens.")
if "students" not in st.session_state:
    st.session_state.students, st.session_state.teachers, st.session_state.subjects = examples()
if "result" not in st.session_state:
    st.session_state.result = None

with st.expander("Stap 1: Excel-sjabloon downloaden of Excel-bestand importeren", expanded=True):
    st.download_button("Download Excel-sjabloon", excel_template(*examples()), "PWF_testgegevens_v02.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    uploaded = st.file_uploader("Importeer Excel met tabbladen Leerlingen, Docenten en Vakken", type=["xlsx"])
    if uploaded is not None and st.button("Neem Excel-gegevens over"):
        try:
            sheets = pd.read_excel(uploaded, sheet_name=None, engine="openpyxl")
            needed = {"Leerlingen": STUDENT_COLS, "Docenten": TEACHER_COLS, "Vakken": SUBJECT_COLS}
            missing = [name for name in needed if name not in sheets]
            if missing:
                st.error("Ontbrekende tabbladen: " + ", ".join(missing))
            else:
                candidate = [sheets[name].fillna("") for name in needed]
                errors = validate(*candidate)
                if errors:
                    for err in errors:
                        st.error(err)
                else:
                    st.session_state.students, st.session_state.teachers, st.session_state.subjects = candidate
                    st.session_state.result = None
                    st.success("Excel-gegevens overgenomen. Klik daarna op 'Bereken rooster'.")
        except Exception as exc:
            st.error(f"Excel kon niet worden ingelezen: {exc}")

t1, t2, t3, t4 = st.tabs(["Leerlingen", "Docenten", "Vakken", "Roosters en export"])
with t1:
    st.write("Stage en vakken: komma-gescheiden. Hoofdvak apart invullen. Gebruik alleen TEST-codes.")
    st.session_state.students = st.data_editor(st.session_state.students, num_rows="dynamic", use_container_width=True, key="student_editor")
with t2:
    st.write("Beschikbaarheid bijvoorbeeld: Wo1,Wo2,Do3. Een docent kan per blok één vakgroep begeleiden.")
    st.session_state.teachers = st.data_editor(st.session_state.teachers, num_rows="dynamic", use_container_width=True, key="teacher_editor")
with t3:
    st.write("Maximale groepsgrootte is 12. Vakken met meerdere blokken worden aaneengesloten ingepland.")
    st.session_state.subjects = st.data_editor(st.session_state.subjects, num_rows="dynamic", use_container_width=True, key="subject_editor")
with t4:
    if st.button("Bereken rooster", type="primary"):
        with st.spinner("Rooster berekenen..."):
            result, errors = solve(st.session_state.students, st.session_state.teachers, st.session_state.subjects)
        st.session_state.result = result
        if errors:
            for error in errors:
                st.error(error)
        else:
            st.success("Proefrooster berekend.")
    result = st.session_state.result
    if result is not None:
        issues = conflicts(result, st.session_state.students, st.session_state.teachers, st.session_state.subjects)
        if issues:
            for issue in issues:
                st.error(issue)
        else:
            st.success("Automatische controles: geen dubbele leerlingblokken, docent-vakconflicten, stageconflicten of te grote groepen gevonden.")
        v1, v2, v3, v4 = st.tabs(["Per leerling", "Per docent", "Per praktijkvak", "Tabel en CSV"])
        for tab, column, label in [(v1, "leerling", "leerling"), (v2, "docent", "docent"), (v3, "vak", "praktijkvak")]:
            with tab:
                selected = st.selectbox(f"Kies {label}", sorted(result[column].unique()), key=f"select_{column}")
                st.dataframe(grid(result, column, selected), use_container_width=True)
        with v4:
            st.dataframe(result, use_container_width=True)
            st.download_button("Download proef-CSV (NIET voor directe Presentis-import)", result.to_csv(index=False, sep=";").encode("utf-8-sig"), "PWF_proefrooster_v02.csv", mime="text/csv")
            st.info("Het importformaat van Presentis is nog onbekend. Gebruik deze CSV alleen voor controle, niet als gevalideerde Presentis-import.")
