"""JOEP 0.10L: lossless puzzle-point mapping for the human timetabler.

This module does not modify the existing workbook or authorize export.
"""
import pandas as pd
from .joep_export_bridge_v010 import ExportBlokkade, normaliseer_engine_resultaat

REQUIRED = ('Leerling','Vak','Probleem','Mogelijk alternatief','Status','Prioriteit')

def maak_niet_overzicht(engine_resultaat):
    """Create one explicit row per open puzzle point, preserving duplicates."""
    _, puzzles, status = normaliseer_engine_resultaat(engine_resultaat)
    rows=[]
    for idx, record in enumerate(puzzles.to_dict('records'),1):
        leerling=str(record['Leerling']).strip()
        vak=str(record['Vak']).strip()
        reden=str(record['Probleem']).strip()
        if not leerling or not vak or not reden or any(x.lower()=='nan' for x in (leerling,vak,reden)):
            raise ExportBlokkade(f'Puzzelpunt {idx} mist leerling, vak of reden')
        rows.append({'Niet':leerling,'Gewenst vak':vak,'Reden':reden,
                     'Alternatief':str(record['Mogelijk alternatief']).strip(),
                     'Status':str(record['Status']).strip(),
                     'Prioriteit':str(record['Prioriteit']).strip(),
                     'Puzzelpunt':idx})
    if status=='gedeeltelijk' and not rows:
        raise ExportBlokkade('Gedeeltelijk rooster zonder puzzelpunten')
    return pd.DataFrame(rows,columns=['Niet','Gewenst vak','Reden','Alternatief','Status','Prioriteit','Puzzelpunt'])
