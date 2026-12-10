"""Adapter van OR-Tools rooster-DataFrame naar voorlopige Presentis CSV.
Geen officieel Presentis-importsjabloon. Alleen testcodes gebruiken.
"""
import csv
import io

DAGEN = {'Ma':'Maandag','Di':'Dinsdag','Wo':'Woensdag','Do':'Donderdag','Vr':'Vrijdag'}
KOLOMMEN = ['Dag','Lesuur','Klas/Groep','Leerling','Vak','Docent','Lokaal','Startdatum','Einddatum']


def maak_export(rooster, leerlingen, startdatum, einddatum, groepscodes=None, vakcodes=None, docentcodes=None, lokaal_codes=None):
    """Geeft (csv_bytes, meldingen, aantal_uitgesloten) terug; bytes=None bij fouten.
    Stages en vaste blokken zonder docent/lokaal worden bewust niet geëxporteerd.
    """
    groepscodes = groepscodes or {}
    vakcodes = vakcodes or {}
    docentcodes = docentcodes or {}
    lokaal_codes = lokaal_codes or {}
    fouten=[]; waarschuwingen=[]; regels=[]; uitgesloten=0
    if startdatum > einddatum:
        return None,['Startdatum ligt na einddatum.'],0
    vereist={'leerling','dag','blok','vak','docent','lokaal','type','groep'}
    if not vereist.issubset(rooster.columns):
        return None,['Rooster mist kolommen: '+', '.join(sorted(vereist-set(rooster.columns)))],0
    leerling_jaar={str(r.leerling):str(r.leerjaar) for r in leerlingen.itertuples(index=False)}
    gezien=set()
    for nr, r in enumerate(rooster.itertuples(index=False),1):
        sid=str(r.leerling).strip(); typ=str(r.type).strip()
        if typ in ('Stage','Vast blok'):
            uitgesloten+=1;continue
        if typ not in ('Flexibel','Hoofdvak','Verplicht HACCP','Vast'):
            fouten.append(f'Roosterregel {nr}: onbekend lestype {typ}.');continue
        dag=DAGEN.get(str(r.dag).strip())
        if not dag:
            fouten.append(f'Roosterregel {nr}: onbekende dag {r.dag}.');continue
        try: blok=int(r.blok)
        except (ValueError,TypeError): blok=0
        if blok not in (1,2,3):
            fouten.append(f'Roosterregel {nr}: ongeldig lesblok.');continue
        if sid not in leerling_jaar:
            fouten.append(f'Roosterregel {nr}: leerling {sid} ontbreekt in tabblad Leerlingen.');continue
        rawgroep=str(r.groep).strip()
        basisgroep=rawgroep if rawgroep else 'PRO'+leerling_jaar[sid]
        groep=groepscodes.get(basisgroep,basisgroep)
        vak=vakcodes.get(str(r.vak).strip(),str(r.vak).strip())
        docent=docentcodes.get(str(r.docent).strip(),str(r.docent).strip())
        lokaal=lokaal_codes.get(str(r.lokaal).strip(),str(r.lokaal).strip())
        if not all([groep,vak,docent,lokaal]):
            fouten.append(f'Roosterregel {nr}: groep/vak/docent/lokaal ontbreekt.');continue
        key=(sid,dag,blok)
        if key in gezien:
            fouten.append(f'Roosterregel {nr}: leerling {sid} dubbel geboekt op {dag} blok {blok}.')
        gezien.add(key)
        regels.append([dag,blok,groep,sid,vak,docent,lokaal,startdatum.strftime('%d-%m-%Y'),einddatum.strftime('%d-%m-%Y')])
    if not regels:fouten.append('Geen exporteerbare lessen gevonden.')
    if fouten:return None,fouten,uitgesloten
    output=io.StringIO(newline='')
    writer=csv.writer(output,delimiter=';',lineterminator='\r\n')
    writer.writerow(KOLOMMEN);writer.writerows(regels)
    waarschuwingen.append(f'{uitgesloten} stage- of vaste-blokregels niet geëxporteerd; controleer apart of Presentis deze nodig heeft.')
    waarschuwingen.append('Groepscodes PRO3/PRO4/PRO5 en overige codes zijn voorlopige waarden; verifieer tegen Presentis.')
    return output.getvalue().encode('utf-8-sig'),waarschuwingen,len(regels)
