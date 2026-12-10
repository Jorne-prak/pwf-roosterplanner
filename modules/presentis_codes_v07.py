"""Strict code translation for provisional Presentis CSV; fictional data only."""
import csv
import io
from datetime import date

DAYS = {'Ma':'Maandag','Di':'Dinsdag','Wo':'Woensdag','Do':'Donderdag','Vr':'Vrijdag'}
HEADERS = ['Dag','Lesuur','Klas/Groep','Leerling','Vak','Docent','Lokaal','Startdatum','Einddatum']
TYPES = {'Leerling','Docent','Vak','Groep','Lokaal'}


def read_mapping(table):
    required = {'Type','InterneCode','PresentisCode'}
    if not required.issubset(table.columns):
        return {}, ['PresentisCodes mist kolommen: '+', '.join(sorted(required-set(table.columns)))]
    mapping = {}; errors=[]; reverse={}
    for n, row in enumerate(table.to_dict('records'), 2):
        kind = str(row['Type']).strip(); internal = str(row['InterneCode']).strip(); external = str(row['PresentisCode']).strip()
        if not kind and not internal and not external:continue
        if kind not in TYPES or not internal or not external:
            errors.append(f'PresentisCodes rij {n}: ongeldig type of lege code.');continue
        key=(kind,internal); other=(kind,external)
        if key in mapping:errors.append(f'PresentisCodes rij {n}: dubbele interne code {kind}/{internal}.')
        if other in reverse:errors.append(f'PresentisCodes rij {n}: dubbele Presentis-code {kind}/{external}.')
        mapping[key]=external;reverse[other]=internal
    return mapping,errors


def build_csv(rooster, leerlingen, codes, start, end):
    """Returns (bytes or None, errors, warnings, exported_count).
    Stage and fixed blocks are intentionally excluded, not mapped.
    """
    mapping,errors=read_mapping(codes)
    warnings=[]; output_rows=[]; seen=set(); excluded=0
    if not isinstance(start,date) or not isinstance(end,date) or start>end:
        errors.append('Ongeldige roosterperiode.')
    needed={'leerling','dag','blok','vak','docent','lokaal','type','groep'}
    if not needed.issubset(rooster.columns):
        errors.append('Rooster mist kolommen: '+', '.join(sorted(needed-set(rooster.columns))))
    if not {'leerling','leerjaar'}.issubset(leerlingen.columns):
        errors.append('Leerlingen mist leerling/leerjaar.')
    if errors:return None,errors,warnings,0
    years={str(row['leerling']).strip():str(row['leerjaar']).strip() for row in leerlingen.to_dict('records')}
    for n,r in enumerate(rooster.to_dict('records'),2):
        typ=str(r['type']).strip()
        if typ in ('Stage','Vast blok'):
            excluded+=1;continue
        if typ not in ('Flexibel','Hoofdvak','Verplicht HACCP','Vast'):
            errors.append(f'Rooster rij {n}: onbekend type {typ}.');continue
        pupil=str(r['leerling']).strip()
        if pupil not in years:
            errors.append(f'Rooster rij {n}: onbekende leerling {pupil}.');continue
        day=DAYS.get(str(r['dag']).strip())
        try:block=int(r['blok'])
        except (ValueError,TypeError):block=0
        if not day or block not in (1,2,3):
            errors.append(f'Rooster rij {n}: ongeldige dag of blok.');continue
        group=str(r['groep']).strip() or 'PRO'+years[pupil]
        source={'Leerling':pupil,'Groep':group,'Vak':str(r['vak']).strip(),
                'Docent':str(r['docent']).strip(),'Lokaal':str(r['lokaal']).strip()}
        converted={}
        for kind,code in source.items():
            value=mapping.get((kind,code))
            if not value:errors.append(f'Rooster rij {n}: koppeling ontbreekt voor {kind} / {code or "(leeg)"}.')
            converted[kind]=value
        key=(pupil,day,block)
        if key in seen:errors.append(f'Rooster rij {n}: dubbele leerlingboeking {pupil}, {day}, blok {block}.')
        seen.add(key)
        if all(converted.values()):
            output_rows.append([day,block,converted['Groep'],converted['Leerling'],converted['Vak'],
                                converted['Docent'],converted['Lokaal'],start.strftime('%d-%m-%Y'),end.strftime('%d-%m-%Y')])
    if not output_rows:errors.append('Geen exporteerbare lessen gevonden.')
    if errors:return None,errors,warnings,0
    buf=io.StringIO(newline='');writer=csv.writer(buf,delimiter=';',lineterminator='\r\n')
    writer.writerow(HEADERS);writer.writerows(output_rows)
    warnings.append(f'{excluded} stage- en vaste-blokregels overgeslagen. Stage blijft in Presentis.')
    warnings.append('De CSV-indeling is voorlopig en nog niet officieel door Presentis bevestigd.')
    return buf.getvalue().encode('utf-8-sig'),[],warnings,len(output_rows)
