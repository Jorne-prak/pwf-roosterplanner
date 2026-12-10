"""Voorlopige Presentis CSV-export. Geen officieel importsjabloon.

Gebruik: from presentis_export_v07 import exporteer_presentis_csv, controleer_rooster
"""
import csv
import io
from datetime import datetime

VELDEN = ['Dag', 'Lesuur', 'Klas/Groep', 'Leerling', 'Vak', 'Docent', 'Lokaal', 'Startdatum', 'Einddatum']
DAGEN = {'ma': 'Maandag', 'di': 'Dinsdag', 'wo': 'Woensdag', 'do': 'Donderdag', 'vr': 'Vrijdag',
         'maandag': 'Maandag', 'dinsdag': 'Dinsdag', 'woensdag': 'Woensdag',
         'donderdag': 'Donderdag', 'vrijdag': 'Vrijdag'}


def controleer_rooster(regels, startdatum, einddatum):
    """Valideer voorlopige export. Regels zijn dicts met VELDEN behalve datums."""
    fouten = []
    try:
        begin = datetime.strptime(startdatum, '%d-%m-%Y').date()
        einde = datetime.strptime(einddatum, '%d-%m-%Y').date()
        if begin > einde:
            fouten.append('Startdatum ligt na einddatum.')
    except ValueError:
        fouten.append('Datums moeten DD-MM-JJJJ zijn.')
    gezien = set()
    for nr, rij in enumerate(regels, 2):
        for veld in ['Dag', 'Lesuur', 'Klas/Groep', 'Leerling', 'Vak', 'Docent', 'Lokaal']:
            if not str(rij.get(veld, '') or '').strip():
                fouten.append(f'Rij {nr}: {veld} ontbreekt.')
        dag = str(rij.get('Dag', '')).strip().lower()
        if dag not in DAGEN:
            fouten.append(f'Rij {nr}: ongeldige dag.')
        try:
            if int(str(rij.get('Lesuur', '')).strip()) not in (1, 2, 3):
                fouten.append(f'Rij {nr}: lesuur moet 1, 2 of 3 zijn.')
        except ValueError:
            fouten.append(f'Rij {nr}: lesuur is geen getal.')
        sleutel = (dag, str(rij.get('Lesuur', '')).strip(), str(rij.get('Leerling', '')).strip())
        if sleutel in gezien:
            fouten.append(f'Rij {nr}: dubbele leerlingboeking.')
        gezien.add(sleutel)
    return fouten


def exporteer_presentis_csv(regels, startdatum, einddatum):
    """Retourneer UTF-8-SIG bytes voor NL Excel; ; als scheidingsteken."""
    fouten = controleer_rooster(regels, startdatum, einddatum)
    if fouten:
        raise ValueError('\n'.join(fouten))
    uitvoer = io.StringIO(newline='')
    schrijver = csv.DictWriter(uitvoer, fieldnames=VELDEN, delimiter=';', lineterminator='\r\n')
    schrijver.writeheader()
    for rij in regels:
        data = {k: str(rij.get(k, '') or '').strip() for k in VELDEN}
        data['Dag'] = DAGEN[data['Dag'].lower()]
        data['Startdatum'] = startdatum
        data['Einddatum'] = einddatum
        schrijver.writerow(data)
    return uitvoer.getvalue().encode('utf-8-sig')
