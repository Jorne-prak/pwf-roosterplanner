# PWF Roosterplanner 0.5 - stap 2

Nieuw: vaste AVO-plaatsingen worden ingelezen en verschijnen als **Vast** in het proefrooster. Docent en lokaal worden voor die vaste AVO-groep gereserveerd. De flexibele solver kan dezelfde docent in hetzelfde blok niet gebruiken; leerlingen kunnen niet dubbel worden ingepland.

## Test via Streamlit
1. Gebruik de standaard fictieve leerlingen/docenten.
2. Open **Proefrooster berekenen**.
3. Laat het bestand **Vaste blokken** leeg. (De eerdere testreserveringen overlappen de nieuwe AVO-test.)
4. Upload `PWF_vaste_AVO_test.csv` bij **Vaste AVO-lessen**.
5. Klik **Bereken proefrooster** en controleer de rijen met `type=Vast`.

## GitHub
Vervang `app.py`, `README.md`, en voeg `vaste_avo.py` toe. De ZIP bevat ook de overige bestaande modules voor een complete installatie. De CSV is alleen bedoeld voor upload in Streamlit, niet naar GitHub.

## Grenzen
Flexibele praktijklessen hebben nog geen lokaaltoewijzing. Deze versie voorkomt daarom alleen dubbele lokaalboekingen **tussen vaste AVO-groepen**. Vaste AVO wordt per leerling aangeleverd, niet automatisch uit de 167 roosters afgeleid. Hoofdvakblokken zijn nog niet gegarandeerd aaneengesloten. Geen gevalideerde Presentis-export. Uitsluitend fictieve gegevens gebruiken.
