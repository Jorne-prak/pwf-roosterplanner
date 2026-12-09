# PWF Roosterplanner 0.1

Een lokaal te draaien webapp-prototype met neutrale vormgeving.

## Starten (door ICT of op een ontwikkelcomputer)

1. Installeer Python 3.11 of 3.12.
2. Open een terminal in deze map.
3. Voer uit: `python -m pip install -r requirements.txt`
4. Voer uit: `python -m streamlit run app.py`
5. Open de lokale URL die Streamlit toont.

## Belangrijke beperkingen

- Dit is een experimenteel prototype, geen productierijpe roosterapplicatie.
- Alleen fictieve testcodes gebruiken; niet online publiceren zonder beveiligingsreview.
- Het model roostert losse lesblokken en staat toe dat meerdere leerlingen dezelfde lesgroep bijwonen.
- Hoofdvak Horeca voegt HACCP toe, met voorlopig 1 lesblok voor HACCP.
- Het model verwerkt nog geen vaste AVO-lessen, klas 1/2, lokalen, harde lesvolgordes, bestaande lessen, of import naar Presentis.
- CSV-export is **geen** gevalideerd Presentis-importformaat.
- Controleer ieder resultaat handmatig.
