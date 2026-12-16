"""JOEP 0.10M: write approved roster data to a COPY of an existing Excel template.

Only explicitly mapped cells are touched. A full independent audit is mandatory.
"""
from io import BytesIO
from copy import copy
from openpyxl import load_workbook
from .joep_export_bridge_v010 import ExportBlokkade, normaliseer_engine_resultaat
from .joep_niet_kolom_v010l import maak_niet_overzicht


def _check_audit(audit):
    if not isinstance(audit, dict) or audit.get('goedgekeurd') is not True:
        raise ExportBlokkade('Geen expliciet goedgekeurde onafhankelijke roostercontrole')
    if audit.get('harde_conflicten') != []:
        raise ExportBlokkade('Harde conflicten zijn niet expliciet als leeg bevestigd')
    if audit.get('lesblokcontrole_ok') is not True:
        raise ExportBlokkade('Lesblokcontrole is niet expliciet goedgekeurd')


def exporteer_in_bestaand_sjabloon(engine_resultaat, sjabloon_bytes, audit, *,
                                  blad='Blad1', niet_kolom='Niet',
                                  rij_sleutel=None, eerste_gegevensrij=2):
    """Writes ONLY the Niet column to the original weekly sheet.

    rij_sleutel: explicit mapping {studentcode: row number} supplied by the
    human timetabler's verified template contract. No guessing from order.
    Full schedule export remains the responsibility of the existing exporter.
    """
    _check_audit(audit)
    rooster,puzzels,status=normaliseer_engine_resultaat(engine_resultaat)
    if not isinstance(sjabloon_bytes,(bytes,bytearray)) or not sjabloon_bytes:
        raise ExportBlokkade('Origineel Excel-sjabloon ontbreekt')
    if not isinstance(rij_sleutel,dict) or not rij_sleutel:
        raise ExportBlokkade('Geverifieerde leerling-naar-rij-koppeling ontbreekt')
    overzicht=maak_niet_overzicht(engine_resultaat)
    try:book=load_workbook(BytesIO(sjabloon_bytes))
    except Exception as exc:raise ExportBlokkade(f'Sjabloon kan niet worden geopend: {exc}') from exc
    if blad not in book:raise ExportBlokkade(f'Sjabloon mist werkblad {blad}')
    sheet=book[blad]
    headers=[(c.column,str(c.value).strip()) for c in sheet[1] if c.value is not None]
    columns=[i for i,label in headers if label==niet_kolom]
    if len(columns)!=1:raise ExportBlokkade(f'Sjabloon moet precies een kolomkop {niet_kolom} op rij 1 bevatten')
    target=columns[0]
    grouped={}
    for r in overzicht.to_dict('records'):
        key=r['Niet']
        grouped.setdefault(key,[]).append(f"{r['Gewenst vak']}: {r['Reden']} | alternatief: {r['Alternatief'] or 'nog niet bekend'}")
    for leerling in grouped:
        if leerling not in rij_sleutel:raise ExportBlokkade(f'Geen sjabloonrij voor leerling {leerling}')
    rows=list(rij_sleutel.values())
    if len(set(rows))!=len(rows):raise ExportBlokkade('Dubbele doelrijen in sjabloonkoppeling')
    for leerling,row in rij_sleutel.items():
        if not isinstance(row,int) or isinstance(row,bool) or row<eerste_gegevensrij:
            raise ExportBlokkade(f'Ongeldige doelrij voor {leerling}')
        if sheet.cell(row,target).value not in (None,''):
            raise ExportBlokkade(f'Kolom Niet bevat al gegevens op rij {row}; niet overschrijven')
    for leerling,items in grouped.items():
        sheet.cell(rij_sleutel[leerling],target).value='\n'.join(items)
        alignment=copy(sheet.cell(rij_sleutel[leerling],target).alignment)
        alignment.wrap_text=True
        sheet.cell(rij_sleutel[leerling],target).alignment=alignment
    if 'JOEP_Puzzelpunten' in book:
        raise ExportBlokkade('Sjabloon bevat al JOEP_Puzzelpunten; niet overschrijven')
    extra=book.create_sheet('JOEP_Puzzelpunten')
    extra.append(list(overzicht.columns))
    for row in overzicht.itertuples(index=False,name=None):extra.append(list(row))
    extra.freeze_panes='A2'
    extra.auto_filter.ref=extra.dimensions
    out=BytesIO();book.save(out)
    return out.getvalue(),{'status':status,'puzzelpunten':len(overzicht),'leerlingen_met_puzzelpunten':len(grouped),
                           'waarschuwing':'Alleen Niet en JOEP_Puzzelpunten ingevuld; overige roosterindeling niet aangepast'}
