"""PWF 0.9 stap 6: veilige vertaling keuzelijst naar bestaand 14-bladig gegevensmodel.
Geen impliciete vakvertaling, stagedag-inferentie of automatische vervanging van leerlingcodes.
"""
from collections import Counter
from io import BytesIO
import re
import pandas as pd

DAGEN=['ma','di','wo','do','vr']
CHOICES=[f'Vak {i}' for i in range(1,10)]
REQUIRED=['Stamnr','Klas']+CHOICES
BASE=['Leerlingen','Docenten','Vakken','VasteBlokken','VasteAVO','Groepsstage',
      'Praktijkgroepen','Lokalen','PresentisCodes','Klassen','Stagecapaciteit',
      'Roosterregels','Lokaalregels','VasteLesmomenten']

def norm(s):return ' '.join(str(s or '').strip().casefold().split())
def read_keuzelijst(source):
    frame=pd.read_excel(BytesIO(source),sheet_name=0,dtype=str,keep_default_na=False,engine='openpyxl')
    missing=[c for c in REQUIRED if c not in frame.columns]
    if missing:raise ValueError('Keuzelijst mist kolommen: '+', '.join(missing))
    frame=frame.loc[frame['Stamnr'].astype(str).str.strip().ne('')].copy()
    frame['Stamnr']=frame['Stamnr'].astype(str).str.strip()
    frame['Klas']=frame['Klas'].astype(str).str.strip()
    if frame['Stamnr'].duplicated().any():raise ValueError('Dubbele leerlingcodes in keuzelijst.')
    if frame['Klas'].eq('').any():raise ValueError('Klas ontbreekt bij een leerling.')
    return frame

def choice_inventory(frame):
    c=Counter(norm(v) for col in CHOICES for v in frame[col] if norm(v))
    return pd.DataFrame([{'Keuzelijstvak':k,'Aantal vermeldingen':n,'Interne vakcode':'','Status':'Nog koppelen'} for k,n in sorted(c.items())])

def convert(frame,settings,mapping,confirmed_days=False):
    """Return (new_sheets, issues DataFrame, overview).
    Invoer met onduidelijkheden wordt NIET klaargezet voor de solver.
    """
    missing=[s for s in BASE if s not in settings]
    if missing:raise ValueError('Instellingen missen tabbladen: '+', '.join(missing))
    vakken=set(settings['Vakken']['vak'].astype(str).str.strip())
    rows=[];issues=[];duplicates=[]
    def issue(sid,category,detail):issues.append({'Leerling':sid,'Onderdeel':category,'Probleem':detail})
    # Base sheets are copied, never modified in-place.
    sheets={k:v.copy() for k,v in settings.items()}
    for _,r in frame.iterrows():
        sid=str(r['Stamnr']).strip();klass=str(r['Klas']).strip()
        # Only explicitly approved mapping, exact internal subject codes.
        raw=[norm(r[c]) for c in CHOICES if norm(r[c])]
        counts=Counter(raw);chosen=[]
        for label,n in counts.items():
            code=str(mapping.get(label,'')).strip()
            if not code or code not in vakken:
                issue(sid,'Vakkoppeling',f'Onbekende of niet bevestigde keuze: {label} ({n}x)')
                continue
            if n>1:duplicates.append((sid,label,n))
            if code not in chosen:chosen.append(code)
        # No assumptions about head subject or stage days from free-text flags.
        rows.append({'leerling':sid,'leerjaar':re.match(r'^\d+',klass).group(0) if re.match(r'^\d+',klass) else '',
                     'stage':'','vakken':','.join(chosen),'hoofdvak':'','klas':klass})
        if not rows[-1]['leerjaar']:issue(sid,'Klas',f'Leerjaar niet af te leiden uit {klass}')
        if norm(r.get('Bijzonder','')) or norm(r.get('Notities','')):
            issue(sid,'Maatwerk','Bijzonder/Notities bevat informatie: handmatig beoordelen')
        if any(norm(r.get(day,'')) for day in DAGEN):
            issue(sid,'Beschikbaarheid','Dagmarkeringen aanwezig: betekenis eerst bevestigen')
        if any(code in chosen for code in ('Horeca','Pre-Entree')):
            # No inference of main subject or two-block repetition.
            pass
    for sid,label,n in duplicates:issue(sid,'Herhaalde keuze',f'{label} staat {n}x: lesduur of meerdere keuzemomenten bevestigen')
    students=pd.DataFrame(rows,columns=['leerling','leerjaar','stage','vakken','hoofdvak','klas'])
    sheets['Leerlingen']=students
    known=set(students['leerling'])
    # Cross-references in settings must use the SAME anonymized student IDs.
    for tab in ('Groepsstage','Praktijkgroepen','VasteAVO','VasteBlokken'):
        if 'leerling' in sheets[tab]:
            foreign=set(sheets[tab]['leerling'].astype(str))-known
            if foreign:issue('','Instellingen',f'{tab} verwijst naar {len(foreign)} niet-herkende leerlingcodes')
    for r in students.itertuples(index=False):
        if str(r.leerjaar)=='3':
            if r.leerling not in set(sheets['Groepsstage']['leerling'].astype(str)):
                issue(r.leerling,'Groepsstage','Vaste stagedagen en stagebedrijven ontbreken in instellingen')
    for r in students.itertuples(index=False):
        if not r.vakken:issue(r.leerling,'Vakken','Geen bevestigde, bruikbare vakkeuze')
    # Stage and fixed moments remain settings, not inferred from choice list.
    overview={'leerlingen':len(students),'unieke_keuzes':len(choice_inventory(frame)),
              'herhaalde_keuzes':len(duplicates),'aandachtspunten':len(issues)}
    return sheets,pd.DataFrame(issues,columns=['Leerling','Onderdeel','Probleem']),overview

def to_excel(sheets,issues):
    output=BytesIO()
    with pd.ExcelWriter(output,engine='openpyxl') as writer:
        for name,frame in sheets.items():frame.to_excel(writer,sheet_name=name,index=False)
        issues.to_excel(writer,sheet_name='Importcontrole',index=False)
    return output.getvalue()
