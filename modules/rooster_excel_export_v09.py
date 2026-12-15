"""PWF 0.9: maak handmatig overneembaar Excel-rooster in indeling roostermaker.

De originele werkmap blijft intact. Het rooster heeft 3 blokken per dag;
alle afzonderlijke leerlingregels blijven op tabblad Invoerregels beschikbaar.
"""
from io import BytesIO
from collections import defaultdict
from pathlib import Path
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Font,PatternFill,Alignment

DAGEN={'Ma':(1,2),'Di':(6,7),'Wo':(11,12),'Do':(16,17),'Vr':(21,22)}
KOL={'1A':3,'1B':4,'1C':5,'2A':6,'2B':7,'2C':8,'3A':9,'3B':10,'3C':11}
BB_KOLOMMEN=[12,13,14,15,17]
VERPLICHT={'leerling','dag','blok','vak','docent','lokaal','type','groep'}

def maak_rooster_excel(rooster,leerlingen,template_bytes):
    """Return (xlsx_bytes, waarschuwingen). Werkt zonder wijziging van het bronsjabloon."""
    if not VERPLICHT.issubset(rooster.columns):
        raise ValueError('Rooster mist: '+', '.join(sorted(VERPLICHT-set(rooster.columns))))
    if not {'leerling','klas'}.issubset(leerlingen.columns):
        raise ValueError('Leerlingen mist kolommen leerling en klas.')
    if rooster.empty:raise ValueError('Er is geen berekend rooster.')
    w=load_workbook(BytesIO(template_bytes))
    s=w.worksheets[0]
    if s['A1'].value!='Maandag' or str(s['A2'].value).strip()!='1+2':
        raise ValueError('Onbekende indeling van het Excel-sjabloon.')
    # Verwijder de persoonsnamen uit de koppen van het oorspronkelijke sjabloon.
    for klass,col in KOL.items():s.cell(1,col).value=klass
    s['B1']='Aantekeningen'
    for col in BB_KOLOMMEN:s.cell(1,col).value='Praktijkgroep'
    s['S1']='Niet ingepland'
    classes=dict(zip(leerlingen['leerling'].astype(str),leerlingen['klas'].astype(str)))
    records=[]; grouped=defaultdict(list);warnings=[]
    for r in rooster.to_dict('records'):
        sid=str(r['leerling']);day=str(r['dag']);klass=classes.get(sid,'')
        try:block=int(r['blok'])
        except (TypeError,ValueError):raise ValueError(f'Ongeldig blok bij {sid}.')
        if day not in DAGEN or block not in (1,2,3):raise ValueError(f'Ongeldige dag/blok bij {sid}.')
        vak=str(r['vak']);docent=str(r['docent']);lokaal=str(r['lokaal']);typ=str(r['type']);group=str(r['groep'])
        records.append([sid,klass,day,block,vak,docent,lokaal,typ,group])
        # Stage is zichtbaar in leerlingdetails, maar niet als les voor handmatige invoer.
        if typ in ('Stage','Vast blok'):continue
        key=(day,block,vak,docent,lokaal,group)
        grouped[key].append((sid,klass))
    # Geclusterde lessen: klaslessen in 1A..3C, praktijkgroepen in BB.
    byslot=defaultdict(list)
    for (day,block,vak,docent,lokaal,group),members in grouped.items():
        label=f'{vak}\n{docent} | {lokaal}'
        classset={klass for sid,klass in members}
        if len(classset)==1 and next(iter(classset)) in KOL and not group:
            klass=next(iter(classset))
            byslot[(day,block,KOL[klass])].append(label)
        else:
            name=group or ('Groep '+', '.join(sorted(classset)))
            byslot[(day,block,'BB')].append(f'{name}: {label}')
    for (day,block,col),labels in byslot.items():
        row=DAGEN[day][1]+block-1
        if col=='BB':
            for index,label in enumerate(sorted(set(labels))):
                if index<len(BB_KOLOMMEN):
                    cell=s.cell(row,BB_KOLOMMEN[index]);cell.value=label
                else:warnings.append(f'{day} blok {block}: meer dan {len(BB_KOLOMMEN)} praktijkgroepen. Zie Invoerregels.')
        else:
            cell=s.cell(row,col);cell.value='\n\n'.join(sorted(set(labels)))
    for row in s:
        for cell in row:
            if cell.value is not None and cell.row in [2,3,4,7,8,9,12,13,14,17,18,19,22,23,24] and cell.column>2:
                cell.alignment=Alignment(wrap_text=True,vertical='top')
    for row in [2,3,4,7,8,9,12,13,14,17,18,19,22,23,24]:s.row_dimensions[row].height=56
    # Compleet detailoverzicht, zodat geen leerling/vak onzichtbaar verloren gaat.
    detail=w.create_sheet('Invoerregels')
    detail.append(['Leerling','Klas','Dag','Blok','Vak','Docent','Lokaal','Type','Groep'])
    for record in sorted(records,key=lambda r:(list(DAGEN).index(r[2]),r[3],r[1],r[0])):detail.append(record)
    detail.freeze_panes='A2';detail.auto_filter.ref=detail.dimensions
    for col,width in {'A':17,'B':13,'C':14,'D':10,'E':23,'F':18,'G':23,'H':19,'I':18}.items():detail.column_dimensions[col].width=width
    for cell in detail[1]:cell.fill=PatternFill('solid',fgColor='17365D');cell.font=Font(color='FFFFFF',bold=True)
    info=w.create_sheet('Uitleg')
    for line in [
        ['PWF Roosterplanner','Proefexport voor handmatige invoer in Presentis'],
        ['Bron','Berekend en gecontroleerd rooster uit Streamlit-sessie'],
        ['Weekrooster','Gebaseerd op het aangeleverde sjabloon van de roostermaker'],
        ['Blokken','1 = lesuur 1+2; 2 = 3+4; 3 = 5+6'],
        ['Praktijkgroepen','Maximaal vijf groepslabels per blok zichtbaar; alle regels staan in Invoerregels'],
        ['Stage','Stage blijft apart beheerd in Presentis; zichtbaar in Invoerregels'],
        ['Beperking','Kolommen 1A t/m 3C zijn vaste sjabloonkolommen; overige klassen staan in Invoerregels'],
        ['Privacy','Gebruik uitsluitend fictieve testcodes totdat de school de gegevensverwerking goedkeurt'],
    ]:info.append(line)
    info.column_dimensions['A'].width=25;info.column_dimensions['B'].width=105
    info['A1'].font=Font(bold=True,color='FFFFFF');info['A1'].fill=PatternFill('solid',fgColor='17365D')
    buf=BytesIO();w.save(buf)
    return buf.getvalue(),warnings
