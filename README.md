# PWF Roosterplanner 0.3 - import van referentieroosters

## Installatie via browser
Upload/vervang in de bestaande GitHub-repository `app.py`, `import_roosters.py`, `requirements.txt`, `README.md`. Streamlit Community Cloud herstart na een commit.

## Nieuw
Tab **Bestaand rooster importeren** leest CSV (`;` of `,`) of XLSX met kolommen `leerling;klas;dag;lesuur;vak;start;einde;lokaal;docent`.
Kies een leerling, docent of klas voor een zes-lesurenweekrooster, plus voorlopige controles en groepsoverzicht.
De bestaande OR-Tools-proefberekening blijft beschikbaar.

## Privacy
Alleen fictieve codes (zoals Leerling001 en Docent001). Gebruik de publieke app niet voor echte leerlinggegevens. Ook gepseudonimiseerde gegevens kunnen indirect herleidbaar zijn. Laat de ICT/privacyfunctionaris beoordelen of verwerking in Streamlit Community Cloud is toegestaan.

## Beperkingen
De import is alleen-lezen en heeft geen koppeling met de optimalisatie. Geen gevalideerde Presentis-CSV-export. Groepstoewijzing is een hypothese op basis van gelijke vak/docent/lokaal/tijd. Eén week is onvoldoende om alle vaste roosterregels te bevestigen.
