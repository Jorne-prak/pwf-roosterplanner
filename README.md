# PWF Roosterplanner 0.5 - stap 4: groepsstage klas 3

## Nieuw
- Optionele CSV/XLSX met `leerling;stagegroep;stagedagen`.
- Alle klas-3-leerlingen krijgen exact een stagegroep, met twee identieke stagedagen per groep.
- De groepsdagen vervangen voor die berekening de individuele stagedagen van klas 3. Klas 4 en 5 blijven ongewijzigd.
- Iedere stagedag bezet drie lesblokken; de stagegroep verschijnt in het leerlingweekrooster en de export.
- Ongeldige indelingen, conflicterende dagen en overlap met vaste AVO/reserveringen worden afgewezen.
- De roosterweergave blijft behouden bij het wisselen van leerling.

## Test via Streamlit
1. Upload de Python- en configuratiebestanden naar GitHub; nieuw is `groepsstage.py`.
2. In **Proefrooster berekenen** laat je vaste-blokken- en AVO-upload leeg.
3. Upload **PWF_groepsstage_test.csv** bij **Groepsstage-indeling** (niet op GitHub).
4. Klik op **Bereken proefrooster**.
5. TEST01 en TEST04 hebben woensdag en donderdag elk drie blokken **Stage GS-A**. TEST02 en TEST03 behouden hun individuele stage.

## Beperkingen
Groepsstage reserveert leerlingblokken, maar geen stagebegeleider, locatie of vervoer. Een groep is een fictieve testgroep. Er is nog geen Presentis-importexport. Alleen fictieve gegevens gebruiken.
