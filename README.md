# PWF Roosterplanner 0.4

## Nieuw
- Import van bestaande CSV/XLSX-referentieroosters (zoals 0.3).
- Voorlopige herkenning van praktijkgroepen, inclusief leerlingen per groep en signalering bij >12 leerlingen.
- Conflicten op leerling, docent en lokaal per lesuur. Leerlingen die samen één les volgen zijn geen conflict.
- Voorstellen voor vaste lessen, **niet automatisch vastgezet**. Roostermaker moet beslissen.
- Downloadbare analyse-CSV's.

## Bijwerken via GitHub (browser)
Vervang `app.py`, `import_roosters.py`, `requirements.txt` en `README.md` en voeg `analyse_roosters.py` toe. De Streamlit-app herstart doorgaans automatisch. De bestaande OR-Tools-proefberekening blijft beschikbaar.

## Veiligheid
Test uitsluitend met fictieve gegevens. Niet met echte of herleidbare leerlinggegevens in een publieke Streamlit-app. Geen gevalideerde Presentis-importexport. De analyse wijzigt de automatische berekening niet. Controleer de uitkomsten met de roostermaker.
