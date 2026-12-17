"""PWF 0.9 stap 4B: roostermaker-Excel met behoud van origineel sjabloon.

Vereist: openpyxl. Alle originele roosterregels blijven behouden op Invoerregels.
"""
from collections import defaultdict
from io import BytesIO
import pandas as pd
from openpyxl import load_workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

DAGEN={'Ma':2,'Di':7,'Wo':12,'Do':17,'Vr':22}
KLASSEN={v:i for i,v in enumerate(['1A','1B','1C','2A','2B','2C','3A','3B','3C'],3)}
BB=[12,13,14,15,17]
VELDEN=['leerling','dag','blok','vak','docent','lokaal','type','groep']

def maak_rooster_excel(rooster,leerlingen,template_bytes):
    if not set(VELDEN).issubset(rooster.columns):
        raise ValueError('Rooster mist verplichte kolommen.')
    if not {'leerling','klas'}.issubset(leerlingen.columns):
        raise ValueError('Leerlingen mist leerling of klas.')
    if rooster.empty:raise ValueError('Rooster is leeg.')
    wb=load_workbook(BytesIO(template_bytes))
    sheet=wb.worksheets[0]
    if sheet['A1'].value!='Maandag' or str(sheet['A2'].value).strip()!='1+2':
        raise ValueError('Onbekend roostermakersjabloon.')
    # Verwijder de oorspronkelijke persoonsnamen uit de sjabloonkoppen.
    for klass,col in KLASSEN.items():sheet.cell(1,col).value=klass
    for col in BB:sheet.cell(1,col).value='BB'
    sheet['S1']='Niet ingepland'
    mapping=dict(zip(leerlingen['leerling'].astype(str),leerlingen['klas'].astype(str)))
    data=[];by_slot=defaultdict(lambda:defaultdict(set));all_grouped=defaultdict(set)
    for row in rooster.to_dict('records'):
        sid=str(row['leerling']);klass=mapping.get(sid,'')
        day=str(row['dag'])
        try:block=int(row['blok'])
        except (ValueError,TypeError):raise ValueError('Ongeldig lesblok voor '+sid)
        if day not in DAGEN or block not in (1,2,3):raise ValueError('Ongeldige dag of blok voor '+sid)
        vak=str(row['vak']);docent=str(row['docent']);lokaal=str(row['lokaal']);typ=str(row['type']);groep=str(row['groep'])
        data.append([sid,klass,day,block,vak,docent,lokaal,typ,groep])
        if typ in ('Stage','Vast blok'):continue
        identity=(vak,docent,lokaal,groep)
        by_slot[(day,block)][identity].add((sid,klass))
        if groep:all_grouped[(day,block,groep,identity)].add(sid)
    warnings=[]
    for (day,block),lessons in by_slot.items():
        row=DAGEN[day]+block-1
        by_class=defaultdict(list);bb=[]
        for (vak,docent,lokaal,groep),members in lessons.items():
            classes={klass for _,klass in members}
            label=f'{vak}\n{docent} | {lokaal}'
            if len(classes)==1 and next(iter(classes)) in KLASSEN and (not groep or next(iter(classes)).startswith('3')):
                klass=next(iter(classes))
                by_class[klass].append(label)
            else:
                groupname=groep or '/'.join(sorted(classes)) or 'Overige klas'
                bb.append((groupname,vak,docent,lokaal,len(members)))
        for klass,labels in by_class.items():
            cell=sheet.cell(row,KLASSEN[klass]);cell.value='\n\n'.join(sorted(set(labels)))
        for idx,(groupname,vak,docent,lokaal,n) in enumerate(sorted(bb)):
            if idx<len(BB):
                sheet.cell(row,BB[idx]).value=f'{groupname} ({n})\n{vak}\n{docent} | {lokaal}'
            else:
                warnings.append(f'{day} blok {block}: meer dan {len(BB)} praktijk-/overige groepen. Zie Invoerregels.')
    for row in [2,3,4,7,8,9,12,13,14,17,18,19,22,23,24]:
        sheet.row_dimensions[row].height=64
        for col in range(3,18):sheet.cell(row,col).alignment=Alignment(vertical='top',wrap_text=True)
    sheet.sheet_view.showGridLines=False
    sheet.freeze_panes='C2'
    sheet.print_options.horizontalCentered=True
    sheet.sheet_properties.pageSetUpPr.fitToPage=True
    sheet.page_setup.fitToWidth=1;sheet.page_setup.fitToHeight=1
    sheet.print_area='A1:S24'
    # Iedere regel exact eenmaal opnemen, ook stage en klassen zonder sjabloonkolom.
    detail=wb.create_sheet('Invoerregels')
    detail.append(['Leerling','Klas','Dag','Blok','Vak','Docent','Lokaal','Type','Groep'])
    for row in sorted(data,key=lambda x:(list(DAGEN).index(x[2]),x[3],x[1],x[0])):detail.append(row)
    detail.freeze_panes='A2';detail.auto_filter.ref=detail.dimensions
    for col,width in enumerate([17,16,13,9,23,19,24,19,21],1):detail.column_dimensions[get_column_letter(col)].width=width
    for cell in detail[1]:cell.fill=PatternFill('solid',fgColor='17365D');cell.font=Font(color='FFFFFF',bold=True)
    # Extra overzicht van individuele roosters voor klas 4 en 5, zonder regels te verliezen.
    individual=wb.create_sheet('Individuele roosters 4-5')
    individual.append(['Leerling','Klas','Ma 1','Ma 2','Ma 3','Di 1','Di 2','Di 3','Wo 1','Wo 2','Wo 3','Do 1','Do 2','Do 3','Vr 1','Vr 2','Vr 3'])
    index=defaultdict(list)
    for sid,klass,day,block,vak,docent,lokaal,typ,groep in data:
        if str(klass).startswith(('4','5')):
            index[(sid,klass,day,block)].append(f'{vak}'+(f' ({docent}, {lokaal})' if docent or lokaal else ''))
    pupils=sorted({(sid,klass) for sid,klass,_,_ in index})
    for sid,klass in pupils:
        line=[sid,klass]
        for day in DAGEN:
            for block in (1,2,3):line.append('\n'.join(sorted(set(index[(sid,klass,day,block)]))))
        individual.append(line)
    individual.freeze_panes='C2';individual.auto_filter.ref=individual.dimensions
    individual.column_dimensions['A'].width=17;individual.column_dimensions['B'].width=13
    for c in range(3,18):individual.column_dimensions[get_column_letter(c)].width=26
    for cell in individual[1]:cell.fill=PatternFill('solid',fgColor='17365D');cell.font=Font(color='FFFFFF',bold=True)
    for row in individual.iter_rows(min_row=2):
        individual.row_dimensions[row[0].row].height=54
        for cell in row[2:]:cell.alignment=Alignment(wrap_text=True,vertical='top')
    individual.sheet_properties.pageSetUpPr.fitToPage=True
    individual.page_setup.fitToWidth=1;individual.page_setup.fitToHeight=0
    individual.print_title_rows='1:1'
    info=wb.create_sheet('Uitleg')
    for key,value in [
        ('Doel','Overzicht voor handmatige invoer in Presentis'),
        ('Weekrooster','Oorspronkelijke opmaak van de roostermaker, met klassen 1A t/m 3C'),
        ('Lesblokken','Blok 1 = 1+2, blok 2 = 3+4, blok 3 = 5+6'),
        ('Praktijkgroepen','Groepscode, aantal leerlingen, vak, docent en lokaal'),
        ('Invoerregels','Alle individuele regels inclusief stage en overige klassen'),
        ('Individuele roosters 4-5','Overzicht per leerling, per dag en lesblok'),
        ('Beperking','Het hoofdrooster heeft vijf BB-kolommen; bij meer groepen staat een waarschuwing'),
        ('Stage','Wordt apart in Presentis beheerd; blijft zichtbaar in detailtabbladen'),
        ('Status','Fictieve testgegevens; niet automatisch geïmporteerd in Presentis'),
    ]:info.append([key,value])
    info.column_dimensions['A'].width=28;info.column_dimensions['B'].width=100
    output=BytesIO();wb.save(output)
    return output.getvalue(),warnings
