"""Voeg puzzelpunten toe aan bestaande Excel-output zonder sjabloon te wijzigen."""
from io import BytesIO
from openpyxl import load_workbook
from openpyxl.styles import Font,PatternFill
from rooster_excel_export_v09 import maak_rooster_excel

def maak_maatwerk_excel(rooster,leerlingen,sjabloon,puzzelpunten):
    raw,warnings=maak_rooster_excel(rooster,leerlingen,sjabloon)
    wb=load_workbook(BytesIO(raw))
    sheet=wb.create_sheet('Puzzelpunten')
    cols=['Leerling','Vak','Probleem','Mogelijk alternatief','Status','Prioriteit']
    sheet.append(cols)
    for row in puzzelpunten.reindex(columns=cols).itertuples(index=False,name=None):sheet.append(list(row))
    sheet.freeze_panes='A2';sheet.auto_filter.ref=sheet.dimensions
    for i,width in enumerate([17,24,62,85,30,24],1):sheet.column_dimensions[chr(64+i)].width=width
    for cell in sheet[1]:cell.fill=PatternFill('solid',fgColor='17365D');cell.font=Font(color='FFFFFF',bold=True)
    if len(puzzelpunten):warnings.append(f'{len(puzzelpunten)} open puzzelpunten; rooster is niet volledig.')
    out=BytesIO();wb.save(out)
    return out.getvalue(),warnings
