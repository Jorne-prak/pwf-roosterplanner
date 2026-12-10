"""Independent post-solve audit for PWF fictional schedules."""
import pandas as pd

DAYS = ['Ma', 'Di', 'Wo', 'Do', 'Vr']
COLUMNS = ['Controle', 'Leerling/groep', 'Dag', 'Blok', 'Toelichting']

def split(value):
    return [x.strip() for x in str(value).split(',') if x.strip()]

def audit(result, data):
    problems = []
    def add(kind, who, day, block, detail):
        problems.append([kind, str(who), str(day), str(block), detail])
    if result is None or result.empty:
        add('Geen rooster', '', '', '', 'Er zijn geen roosterregels om te controleren.')
        return pd.DataFrame(problems, columns=COLUMNS)
    df = result.copy()
    df['blok'] = pd.to_numeric(df['blok'], errors='coerce')
    for col in ['leerling', 'dag', 'vak', 'docent', 'lokaal', 'type', 'groep']:
        df[col] = df[col].astype('object').fillna('').astype(str).str.strip()
    for (sid, day, block), part in df.groupby(['leerling','dag','blok'], observed=True, dropna=False):
        if len(part) > 1:
            add('Leerling dubbel', sid, day, block, f'{len(part)} boekingen: {", ".join(part.vak)}')
    # A shared teacher/room for many pupils is allowed only if all represent one group.
    for col, label in [('docent','Docent dubbel'), ('lokaal','Lokaal dubbel')]:
        subset = df[df[col].ne('')]
        for (resource, day, block), part in subset.groupby([col,'dag','blok'], observed=True, dropna=False):
            distinct = part[['vak','docent','lokaal','type','groep']].drop_duplicates()
            if len(distinct) > 1:
                add(label, resource, day, block, f'{len(distinct)} verschillende lesgroepen tegelijk')
    pupils = data['Leerlingen']
    subjects = {r.vak: (int(r.blokken), int(r.max_groep)) for r in data['Vakken'].itertuples(index=False)}
    stage = {r.leerling: set(split(r.stage)) for r in pupils.itertuples(index=False)}
    stagegroup = {r.leerling: r.stagegroep for r in data['Groepsstage'].itertuples(index=False)}
    for r in data['Groepsstage'].itertuples(index=False):
        stage[r.leerling] = set(split(r.stagedagen))
    for r in pupils.itertuples(index=False):
        sid = r.leerling
        rows = df[df.leerling.eq(sid)]
        for day in DAYS:
            staged = rows[rows.dag.eq(day) & rows.type.eq('Stage')]
            if day in stage.get(sid, set()):
                if sorted(staged.blok.tolist()) != [1,2,3]:
                    add('Stage ontbreekt', sid, day, '', 'Verwacht stage in blok 1, 2 en 3')
                other = rows[rows.dag.eq(day) & ~rows.type.eq('Stage')]
                if not other.empty:
                    add('Les tijdens stage', sid, day, '', 'Naast stage staat ook een les ingepland')
            elif not staged.empty:
                add('Onverwachte stage', sid, day, '', 'Stage staat niet in de opgegeven stagedagen')
        head = str(r.hoofdvak).strip()
        if head:
            head_rows = rows[rows.vak.eq(head) & rows.type.eq('Hoofdvak')]
            if len(head_rows) != 2 or head_rows.dag.nunique() != 1 or sorted(head_rows.blok.tolist()) not in ([1,2],[2,3]):
                add('Hoofdvak', sid, '', '', f'{head} moet precies twee aaneengesloten blokken op één dag krijgen')
            if head == 'Horeca':
                haccp = rows[rows.vak.eq('HACCP')]
                if len(haccp) != 1:
                    add('HACCP', sid, '', '', 'Horeca vereist precies één HACCP-blok')
        for subject in split(r.vakken):
            duration = subjects.get(subject, (1,12))[0]
            if len(rows[rows.vak.eq(subject)]) != duration:
                add('Vak ontbreekt', sid, '', '', f'{subject}: verwacht {duration} blok(ken)')
    # Group count: a unique class is day/block/subject/teacher/room.
    active = df[df.type.isin(['Flexibel','Hoofdvak','Verplicht HACCP'])]
    for (day, block, subject, teacher, room), part in active.groupby(['dag','blok','vak','docent','lokaal'], observed=True):
        cap = min(12, subjects.get(subject, (1,12))[1])
        if part.leerling.nunique() > cap:
            add('Groepsgrootte', subject, day, block, f'{part.leerling.nunique()} leerlingen, maximum {cap}')
    # Every member of an explicit practice group must share its subject, slot and teacher/room.
    for (subject, group), members in data['Praktijkgroepen'].groupby(['vak','praktijkgroep']):
        expected = set(members.leerling)
        selected = active[(active.vak.eq(subject)) & (active.groep.eq(group))]
        if set(selected.leerling) != expected:
            add('Praktijkgroep', group, '', '', f'{subject}: ontbrekende of extra groepsleden')
        if len(selected[['dag','blok','docent','lokaal']].drop_duplicates()) != 1:
            add('Praktijkgroep', group, '', '', f'{subject}: groepsleden niet tegelijk bij dezelfde docent/lokaal')
    # Fixed lessons must match input, including teacher and room.
    for r in data['VasteAVO'].itertuples(index=False):
        match = df[(df.leerling.eq(r.leerling)) & (df.dag.eq(r.dag)) & (df.blok.eq(int(r.blok))) & (df.vak.eq(r.vak)) & (df.docent.eq(r.docent)) & (df.lokaal.eq(r.lokaal)) & (df.type.eq('Vast'))]
        if len(match) != 1:
            add('Vaste AVO', r.leerling, r.dag, r.blok, 'Vaste AVO-les, docent of lokaal wijkt af')
    for r in data['VasteBlokken'].itertuples(index=False):
        match = df[(df.leerling.eq(r.leerling)) & (df.dag.eq(r.dag)) & (df.blok.eq(int(r.blok))) & (df.vak.eq(r.activiteit)) & (df.type.eq('Vast blok'))]
        if len(match) != 1:
            add('Vast blok', r.leerling, r.dag, r.blok, 'Vaste reservering ontbreekt')
    return pd.DataFrame(problems, columns=COLUMNS)
