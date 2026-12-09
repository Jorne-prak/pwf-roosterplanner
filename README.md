# PWF Roosterplanner 0.2

Browserapp met Streamlit, pandas en Google OR-Tools. **Gebruik uitsluitend fictieve leerlingcodes.**

## Nieuw in 0.2
- Visuele weektabellen per leerling, docent en praktijkvak.
- Excel-sjabloon met drie tabbladen en import van `.xlsx`.
- Controle op dubbele leerlingblokken, docenten die meerdere vakken tegelijk geven, stageconflicten en groepsgrootte.
- Aaneengesloten blokken voor vakken van twee of drie lesblokken, waaronder hoofdvak Horeca.
- Proef-CSV met puntkomma als scheidingsteken. **Niet gevalideerd voor Presentis.**

## Zonder installatie werken
1. Open de bestaande GitHub-repository in de browser.
2. Vervang de inhoud van `app.py`, `requirements.txt` en `README.md` door de bestanden uit dit pakket (Commit changes).
3. Open de bestaande Streamlit Community Cloud-app en wacht op herstart, of kies Reboot.
4. Download het Excel-sjabloon, pas uitsluitend fictieve testcodes aan, importeer en bereken.

## Nog niet geïmplementeerd
- Vaste klassen en lessen van leerjaar 1/2.
- Gezamenlijke vaste AVO-blokken en groepsstage-afstemming voor leerjaar 3 (stage wordt wel als niet-beschikbaar gemarkeerd).
- Lokalen, vaste roosterdagen, docentpauzes, optimalisatie van tussenuren.
- Echte Presentis-CSV-indeling en import.
- Inlogbeveiliging, gegevensopslag en privacybeoordeling.

**Belangrijk:** de app slaat gegevens alleen in de lopende Streamlit-sessie op. Een wijziging in invoer vereist opnieuw berekenen; controleer ieder rooster handmatig. Geen echte leerlinggegevens uploaden naar een publiek gehoste testapp.
