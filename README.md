# PWF Roosterplanner 0.5 - stap 3: stageblokken

De bestaande 0.5-stap-2-functies blijven beschikbaar. Nieuw: stagedagen uit de kolom `stage` van de fictieve leerlinggegevens worden **zichtbaar** als blok 1, 2 en 3 in het berekende rooster. De solver blokkeerde stagedagen al; nu worden ze ook in het rooster getoond.

## Test via browser
1. Upload alle Python-bestanden en `requirements.txt`/`README.md` naar de bestaande GitHub-repository. `stage_rooster.py` is nieuw.
2. Open Streamlit en ga naar **Proefrooster berekenen**. Laat de optionele uploads leeg voor de eerste test.
3. Controleer de stageoverzichtmelding en klik **Bereken proefrooster**.
4. Selecteer TEST01, TEST02 en TEST03 bij **Bekijk weekrooster van leerling**.
5. Verwacht: TEST01 maandag/dinsdag stage; TEST02 maandag/dinsdag/woensdag; TEST03 maandag t/m donderdag. Elk van die dagen heeft drie stageblokken.

## Controles
- Klas 3: precies twee stagedagen; klas 4/5: drie of vier stagedagen.
- Dubbele of onbekende stagedagen worden afgewezen.
- Vaste AVO-les op stagedag wordt afgewezen via de bestaande AVO-validatie.

## Grenzen
Stage wordt op leerlingniveau weergegeven. Groepsstage, stagebegeleider en stageplek worden nog niet afzonderlijk gepland. De hoofdvakblokken en flexibele lokalen vereisen nog verdere ontwikkeling. CSV is geen gevalideerde Presentis-import. Gebruik uitsluitend fictieve gegevens.
