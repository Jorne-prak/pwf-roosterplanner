"""Read human-facing planning notes without turning them into solver parameters."""
import pandas as pd

NOTE_SHEETS = ('NotitiesRoostermaker', 'RoostermakerNotities')
NOTE_COLUMNS = ('Leerlingcode', 'Klas', 'Onderwerp', 'Notitie')

def extract_notes(data):
    """Return (notes dataframe, warnings). Never modify input or generate hard rules."""
    records=[];warnings=[]
    for name in NOTE_SHEETS:
        if name not in data:continue
        sheet=data[name].fillna('')
        if 'Notitie' not in sheet.columns:
            warnings.append(f'{name}: kolom Notitie ontbreekt; tabblad niet verwerkt.')
            continue
        for i,row in enumerate(sheet.to_dict('records'),2):
            note=str(row.get('Notitie','')).strip()
            if not note:continue
            records.append({'Bron':name,'Rij':i,'Leerlingcode':str(row.get('Leerlingcode','')).strip(),
                            'Klas':str(row.get('Klas','')).strip(),
                            'Onderwerp':str(row.get('Onderwerp','')).strip(),'Notitie':note})
    return pd.DataFrame(records,columns=['Bron','Rij',*NOTE_COLUMNS]),warnings

def note_fields_are_not_constraints(data):
    """Explicitly classify narrative fields, without guessing their meaning."""
    return {'human_only':list(NOTE_SHEETS)+['Toelichting','Opmerking','Aantekening','Notitie'],
            'solver_inputs':['Leerlingen','Vakken','Docenten','Lokalen','Lokaalregels',
                             'Stagecapaciteit','Groepsstage','Praktijkgroepen','VasteLesmomenten',
                             'Regelregister','OorspronkelijkeVakkeuzes','Lesblokbehoefte']}
