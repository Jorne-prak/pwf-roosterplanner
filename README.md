# PWF Roosterplanner | schone ontwikkelstart

**Status:** nieuwe ontwikkelbasis, nog geen volledige rooster-engine.

- `main` en `v0.9-opschoning` ongemoeid laten.
- Nieuwe branch: `v0.10-engine-schoon` vanaf `v0.9-opschoning`.
- Dit pakket is een **schone start**, niet een bewezen vervanging van de bestaande app.
- Eén invoercontract, één `generate()`-ingang, geen vakcodevertaling.
- Foutieve invoer en niet-geïmplementeerde harde regels blokkeren een rooster.

## Installatie in GitHub
Een ZIP rechtstreeks uploaden naar GitHub pakt GitHub **niet** uit.
Pak dit ZIP-bestand eerst lokaal uit en upload `app.py`, `requirements.txt`,
`README.md`, de map `pages` en de map `modules` met behoud van de mapstructuur.
Gebruik bij voorkeur GitHub Desktop om de bestanden in één commit op de nieuwe branch te plaatsen.

## Test
Start `streamlit run app.py` en controleer de twee pagina's.
Deze nieuwe branch toont bewust nog geen volledig rooster. De volgende
ontwikkeling is een complete CP-SAT-engine die alle harde regels afhandelt.
