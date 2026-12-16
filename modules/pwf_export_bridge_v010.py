"""Adapter from v0.10H engine results to a review-only Excel workbook.
Does not replace the established v0.9 exporter or claim exact template parity.
"""
from io import BytesIO
from collections import Counter
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

COLUMNS=('Leerling','Klas','Dag','Blok','Vak','Docent','Lokaal','Verzoek')
PUZZLE_COLUMNS=('Leerling','Vak','Aantal_blokken','Verzoek','Reden')

def normalize_result(result, issues=()):
    if issues:raise ValueError('Engine heeft blokkades: '+'; '.join(map(str,issues)))
    if isinstance(result,list):
        rows=result;puzzles=[];complete=True
    elif isinstance(result,dict) and {'Rooster','Puzzelpunten','Volledig'}<=result.keys():
        rows=result['Rooster'];puzzles=result['Puzzelpunten'];complete=result['Volledig']
    else:raise ValueError('Onbekend engine-resultaat; export geweigerd')
    if not isinstance(rows,list) or not isinstance(puzzles,list):raise ValueError('Ongeldige roosterstructuur')
    if not isinstance(complete,bool) or complete != (len(puzzles)==0):
        raise ValueError('Status Volledig komt niet overeen met puzzelpunten')
    for i,row in enumerate(rows,1):
        if not isinstance(row,dict) or any(k not in row for k in COLUMNS):raise ValueError(f'Roosterregel {i} mist velden')
    for i,row in enumerate(puzzles,1):
        if not isinstance(row,dict) or any(k not in row for k in PUZZLE_COLUMNS):raise ValueError(f'Puzzelpunt {i} mist velden')
        try:
            n=int(row['Aantal_blokken']);assert n>0
        except (TypeError,ValueError,AssertionError):raise ValueError(f'Puzzelpunt {i} heeft ongeldig aantal blokken')
    return rows,puzzles,complete

def workbook_bytes(result,issues=()):
    rows,puzzles,complete=normalize_result(result,issues)
    book=Workbook();summary=book.active;summary.title='Status'
    summary.append(['PWF Roosterplanner 0.10I','Concept voor roostermaker'])
    summary.append(['Status','VOLLEDIG CONCEPT' if complete else 'ONVOLLEDIG - PUZZELPUNTEN'])
    summary.append(['Geplaatste leerlingregels',len(rows)])
    summary.append(['Niet geplaatste lesblokken',sum(int(p['Aantal_blokken']) for p in puzzles)])
    summary.append(['Gebruik','Controle vereist; niet automatisch geschikt voor Presentis'])
    def sheet(name,columns,items):
        ws=book.create_sheet(name);ws.append(columns)
        for item in items:ws.append([str(item.get(c,'')) for c in columns])
        ws.freeze_panes='A2';ws.auto_filter.ref=ws.dimensions
        for cell in ws[1]:cell.font=Font(color='FFFFFF',bold=True);cell.fill=PatternFill('solid',fgColor='17365D')
        for col in ws.columns:
            ws.column_dimensions[col[0].column_letter].width=min(48,max(14,max(len(str(c.value or '')) for c in col[:100])+2))
    sorted_rows=sorted(rows,key=lambda r:(str(r['Dag']),str(r['Blok']),str(r['Klas']),str(r['Leerling'])))
    sheet('Weekrooster',COLUMNS,sorted_rows)
    sheet('Individuele_roosters',COLUMNS,sorted(rows,key=lambda r:(str(r['Leerling']),str(r['Dag']),str(r['Blok']))))
    sheet('Puzzelpunten',PUZZLE_COLUMNS,puzzles)
    out=BytesIO();book.save(out);return out.getvalue()
