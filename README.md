# PWF Roosterplanner 0.5 - stap 5: praktijkgroepen

## Nieuw
- Import van fictieve praktijkgroepindeling via CSV/XLSX (`leerling;vak;praktijkgroep`).
- Leerlingen uit klas 3, 4 en 5 kunnen dezelfde groep volgen.
- Groepsleden worden op **hetzelfde blok en bij dezelfde docent** ingeroosterd; anders meldt de planner dat geen passend rooster bestaat.
- Capaciteitscontrole maximaal 12 en eventuele lagere vaklimiet.
- Praktijkgroepcode zichtbaar in leerlingrooster en downloadbaar groepsoverzicht.
- Vaste AVO, groepsstage, individuele stage en vorige functies blijven bestaan.

## Test via Streamlit
1. Upload alle Python-bestanden en README/requirements naar GitHub. Nieuw: `praktijkgroepen.py`.
2. Open **Proefrooster berekenen**. Laat de andere optionele CSV-uploads leeg.
3. Upload `PWF_praktijkgroepen_test.csv` bij Praktijkgroepen (alleen in Streamlit).
4. Klik **Bereken proefrooster**. Controleer dat TEST01 (klas 3) en TEST02 (klas 4) in PG-T1 samen Techniek volgen, op dezelfde dag/blok en bij dezelfde docent.

## Grenzen
Deze stap ondersteunt expliciet gekoppelde groepen voor vakken van **een blok**. Hoofdvakken van twee aaneengesloten blokken, lokaalplanning van flexibele lessen en gevalideerde Presentis-export volgen later. Test uitsluitend met fictieve gegevens. De planner kan een onhaalbare groep afwijzen.
