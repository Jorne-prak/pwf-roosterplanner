"""JOEP 0.10I: safe adapter between integrated engine and legacy Excel exporter.

No implicit approval. Unknown result structures and missing records are rejected.
"""
from io import BytesIO
import pandas as pd

FIELDS = ('leerling','dag','blok','vak','docent','lokaal','type','groep')
PUZZLE = ('Leerling','Vak','Probleem','Mogelijk alternatief','Status','Prioriteit')

class ExportBlokkade(ValueError):
    pass

def _frame(value, label):
    if isinstance(value, pd.DataFrame):
        return value.copy()
    if isinstance(value, list) and all(isinstance(r,dict) for r in value):
        return pd.DataFrame(value)
    raise ExportBlokkade(f'{label}: onbekend resultaatformaat; export geblokkeerd')

def normaliseer_engine_resultaat(result):
    """Requires explicit status, records and puzzle list from the new engine.

    The caller should pass the actual return from modules.engine.generate().
    """
    if not isinstance(result,dict):
        raise ExportBlokkade('Engine moet een dictionary met Status, Rooster en Puzzelpunten retourneren')
    if not all(key in result for key in ('Status','Rooster','Puzzelpunten')):
        raise ExportBlokkade('Engine-resultaat mist Status, Rooster of Puzzelpunten')
    status=str(result['Status']).strip().casefold()
    if status not in ('volledig','gedeeltelijk'):
        raise ExportBlokkade(f'Roosterstatus niet vrijgegeven: {result["Status"]}')
    roster=_frame(result['Rooster'],'Rooster')
    if roster.empty:raise ExportBlokkade('Rooster is leeg')
    missing=set(FIELDS)-set(roster.columns)
    if missing:raise ExportBlokkade('Rooster mist kolommen: '+', '.join(sorted(missing)))
    if roster[list(FIELDS)].isna().any().any():
        raise ExportBlokkade('Rooster bevat lege verplichte velden (NaN)')
    for _,r in roster.iterrows():
        if not str(r['leerling']).strip() or not str(r['vak']).strip():
            raise ExportBlokkade('Roosterregel zonder leerling of vak')
        if str(r['dag']).strip() not in ('Ma','Di','Wo','Do','Vr'):
            raise ExportBlokkade('Roosterregel met ongeldige dag')
        try: block=int(r['blok'])
        except (TypeError,ValueError):raise ExportBlokkade('Roosterregel met ongeldig blok')
        if block not in (1,2,3):raise ExportBlokkade('Roosterregel buiten blok 1-3')
    puzzles=_frame(result['Puzzelpunten'],'Puzzelpunten')
    if puzzles.empty:
        puzzles=pd.DataFrame(columns=PUZZLE)
    elif set(PUZZLE)-set(puzzles.columns):
        raise ExportBlokkade('Puzzelpunten mist kolommen: '+', '.join(sorted(set(PUZZLE)-set(puzzles.columns))))
    if status=='volledig' and not puzzles.empty:
        raise ExportBlokkade('Status volledig is tegenstrijdig met open puzzelpunten')
    if status=='gedeeltelijk' and puzzles.empty:
        raise ExportBlokkade('Gedeeltelijk rooster zonder geregistreerde puzzelpunten')
    if result.get('HardeConflicten') or result.get('ControleOK') is False:
        raise ExportBlokkade('Harde conflicten of afgekeurde roostercontrole')
    return roster,puzzles,status

def maak_joep_excel(engine_result, leerlingen, sjabloon_bytes, controle_functie):
    """Caller supplies verified hard-rule audit function: audit(rooster)->list errors.

    Never export without a supplied audit. Does not mutate the original template.
    """
    rooster,puzzels,status=normaliseer_engine_resultaat(engine_result)
    if not callable(controle_functie):
        raise ExportBlokkade('Geen onafhankelijke roostercontrole gekoppeld')
    issues=controle_functie(rooster)
    if issues is None:raise ExportBlokkade('Roostercontrole leverde geen oordeel')
    if isinstance(issues,pd.DataFrame):issues=issues.to_dict('records')
    if len(issues):raise ExportBlokkade(f'{len(issues)} harde roosterconflicten: export geblokkeerd')
    from maatwerk_export_v09 import maak_maatwerk_excel
    try:
        content,warnings=maak_maatwerk_excel(rooster,leerlingen,sjabloon_bytes,puzzels)
    except Exception as exc:
        raise ExportBlokkade(f'Bestaande Excel-export mislukt: {exc}') from exc
    if status=='gedeeltelijk':warnings=list(warnings)+['ONVOLLEDIG: er staan open puzzelpunten in het tabblad Puzzelpunten']
    return content,warnings,status
