# PROJECTKOMPAS.md
# PWF Roosterplanner

Versie: 1.0
Bijgewerkt: 16 december 2026
Project: PWF Roosterplanner
School: Praktijkschool Westfriesland
Projectbeheer: Jorne Verweij

---

# 1. DOEL VAN DIT DOCUMENT

Dit document is het centrale geheugen van de PWF Roosterplanner.

Het beschrijft:
- Het doel van het project.
- De bevestigde roosterregels.
- De technische opbouw.
- De huidige ontwikkelstatus.
- De gemaakte ontwerpkeuzes.
- De bekende beperkingen.
- De openstaande vragen.
- De eerstvolgende ontwikkelstappen.

Bij toekomstige wijzigingen moet dit document worden bijgewerkt.

Belangrijk:
Dit document beschrijft zowel bevestigde afspraken als
onderdelen die nog getest of gecontroleerd moeten worden.

Een ontwikkelstap is pas afgerond wanneer de werking
daadwerkelijk is gecontroleerd.

---

# 2. PROJECTDOEL

De PWF Roosterplanner is een webapplicatie voor
Praktijkschool Westfriesland.

De applicatie moet helpen bij het samenstellen van
een bruikbaar conceptrooster voor de school.

Het doel is niet om de menselijke roostermaker te vervangen.

Het doel is om:
- Handmatig roosterwerk te verminderen.
- Vakkenkeuzes van leerlingen te verwerken.
- Beschikbaarheid van docenten te respecteren.
- Geschikte lokalen toe te wijzen.
- Roosterconflicten te voorkomen.
- Praktijkgroepen correct in te delen.
- Een overzichtelijk conceptrooster te produceren.
- De roostermaker te ondersteunen bij de definitieve planning.

De menselijke roostermaker blijft verantwoordelijk
voor de uiteindelijke controle en vaststelling.

---

# 3. TECHNISCHE OMGEVING

De applicatie gebruikt:

- Python
- Streamlit
- Google OR-Tools
- GitHub
- Streamlit Community Cloud
- Excel voor gegevensinvoer en uitvoer

GitHub bevat de broncode.

Streamlit Community Cloud verzorgt de online uitvoering.

Google OR-Tools wordt gebruikt voor het berekenen
van roosters onder vastgestelde voorwaarden.

De exacte actuele bestandsstructuur moet steeds
worden gecontroleerd aan de hand van de GitHub-repository.

---

# 4. ALGEMENE ROOSTERSTRUCTUUR

De school werkt met leerjaren 1 tot en met 5.

Een schooldag bestaat uit drie lesblokken.

De roosterplanner moet rekening houden met:
- Leerjaar
- Klas
- Leerling
- Vak
- Docent
- Lokaal
- Lesblok
- Beschikbaarheid
- Groepsgrootte
- Stage
- Vakkenkeuze

Er wordt onderscheid gemaakt tussen:

1. Harde roosterregels
2. Zachte roosterwensen

Harde regels mogen niet worden overtreden.

Zachte wensen mogen worden losgelaten wanneer
anders geen geldig rooster mogelijk is.

---

# 5. ROOSTERREGELS LEERJAAR 1 EN 2

Bevestigde regel:

Leerlingen van leerjaar 1 en 2 volgen lessen
met hun eigen vaste klas.

Er is in deze leerjaren nog geen individuele
vakkenkeuze.

De planner moet daarom uitgaan van vaste
klasverbanden.

De vaste klasstructuur is een harde roosterregel.

---

# 6. ROOSTERREGELS LEERJAAR 3

Leerjaar 3 heeft een andere roosterstructuur.

Er wordt gewerkt met:
- AVO-lessen
- Praktijklessen
- Groepsindelingen
- Stagegerelateerde activiteiten

Leerlingen kunnen voor bepaalde onderdelen
in verschillende groepen worden ingedeeld.

De precieze groepsindeling moet afkomstig zijn
uit de daarvoor bestemde invoergegevens.

Er mogen geen groepsindelingen worden verzonnen.

---

# 7. ROOSTERREGELS LEERJAAR 4 EN 5

Leerjaar 4 en 5 kennen meer individuele roosters.

De planner moet rekening houden met:
- Individuele vakkenkeuzes
- Praktijkvakken
- AVO-onderwijs
- Stagedagen
- Beschikbaarheid
- Groepscapaciteit

Leerlingen mogen niet gelijktijdig op twee
verschillende onderwijsactiviteiten worden ingepland.

Stagedagen moeten als harde blokkades kunnen
worden verwerkt.

---

# 8. VOLGORDE VAN ROOSTEROPBOUW

De gewenste volgorde voor het opbouwen van
het rooster is:

1. Leerjaar 3
2. Leerjaar 4 en 5
3. Leerjaar 1 en 2

Deze volgorde is een ontwerpkeuze.

De daadwerkelijke werking en haalbaarheid
moeten in de roosterberekening worden getest.

---

# 9. HARDE ROOSTERREGELS

De volgende uitgangspunten gelden als harde regels:

1. Een docent kan niet op twee plaatsen tegelijk lesgeven.

2. Een leerling kan niet twee lessen tegelijk volgen.

3. Een lokaal kan niet gelijktijdig door twee
   verschillende groepen worden gebruikt.

4. Een les moet plaatsvinden in een geschikt lokaal.

5. De maximale groepscapaciteit mag niet worden overschreden.

6. Vastgelegde stagedagen moeten worden gerespecteerd.

7. Vastgelegde docentbeschikbaarheid moet worden gerespecteerd.

8. Leerjaar 1 en 2 blijven binnen hun vaste klasverband.

9. Vastgestelde verplichte lesmomenten moeten worden behouden.

10. Vakkenkeuzes moeten correct aan leerlingen worden gekoppeld.

Deze regels moeten door de roosterberekening
worden gecontroleerd.

---

# 10. ZACHTE ROOSTERWENSEN

Zachte wensen verbeteren de kwaliteit van het rooster.

Voorbeelden:

- Een evenwichtige verdeling van lessen.
- Zo min mogelijk onnodige tussenuren.
- Logische verdeling van praktijklessen.
- Voorkeuren voor bepaalde lesmomenten.
- Waar mogelijk aaneengesloten lesblokken.

Bevestigde afspraak:

Een hoofdvak met een duur van twee lesblokken
wordt bij voorkeur aaneengesloten gepland.

Dit is geen absolute verplichting.

Wanneer twee aaneengesloten blokken niet mogelijk
zijn, mogen de blokken afzonderlijk worden ingepland.

De planner moet daarbij wel de totale vereiste
lesduur respecteren.

---

# 11. VAKKENLIJST

De vakkenlijst wordt gebruikt voor het verwerken
van de vakkenkeuzes.

Tijdens de ontwikkeling zijn onder andere
de volgende vakken besproken:

- Gym
- Houtbewerking
- Schoonmaak in de groothuishouding
- Studio PWF / Muziek
- Verkeer en rijbewijs
- MBO 1
- Start werk en blijf veilig
- Theorielessen bovenbouw
- Nederlands
- Rekenen

Belangrijke afspraken:

Houtbewerking is een zelfstandig vak.

Studio PWF is gekoppeld aan muziek.

Theorielessen in de bovenbouw kunnen onder
andere Nederlands en rekenen omvatten.

Deze lijst is niet automatisch de volledige
of definitieve vakkenlijst.

De actuele keuzelijst blijft leidend.

Vaknamen, codes, lesduren en eventuele
groepsbeperkingen moeten worden gecontroleerd
aan de hand van de actuele invoerbestanden.

---

# 12. VAKKENKEUZE LEERLINGEN

Een belangrijk onderdeel van de planner is
het verwerken van de vakkenkeuzes.

Het gewenste proces:

1. Een Excelbestand met vakkenkeuzes uploaden.
2. De gegevens controleren.
3. Leerlingen aan gekozen vakken koppelen.
4. Benodigde lesmomenten bepalen.
5. Groepscapaciteit controleren.
6. De gegevens aan de roosterberekening aanbieden.
7. Een conceptrooster genereren.
8. Het resultaat controleren.

De koppeling tussen keuzelijst en roosterberekening
is ontwikkeld als onderdeel van stap 6O.

Er is bevestigd dat het uploaden van het
vakkenkeuzebestand werkt.

Nog niet definitief vastgesteld is of alle
gegevens correct door de volledige roosterberekening
worden verwerkt.

Dit moet afzonderlijk worden getest.

---

# 13. ROOSTERCONTROLE

De applicatie moet het gegenereerde rooster
kunnen controleren.

Belangrijke controles:

- Dubbele docentbezetting
- Dubbele lokaalbezetting
- Dubbele leerlingbezetting
- Ongeschikte lokalen
- Overschrijding groepscapaciteit
- Ontbrekende lessen
- Onjuiste lesduur
- Conflicten met stagedagen
- Conflicten met docentbeschikbaarheid
- Niet-verwerkte vakkenkeuzes

Een technisch geldig rooster is niet
automatisch een praktisch bruikbaar rooster.

Daarom blijft menselijke beoordeling noodzakelijk.

---

# 14. EXPORT NAAR PRESENTIS

De oorspronkelijke gedachte was om het rooster
rechtstreeks naar Presentis te importeren.

Na overleg met de roostermaker is duidelijk
geworden dat de verwachte directe importroute
niet beschikbaar is.

De roostermaker heeft een Excel-uitvoerformaat
aangeleverd dat handmatige invoer in Presentis
gemakkelijker moet maken.

De nieuwe doelstelling is daarom:

Een Excelbestand genereren dat aansluit
op het aangeleverde uitvoerformaat.

De definitieve invoer in Presentis
gebeurt handmatig.

Een rechtstreekse Presentis-import mag
niet als bestaande functionaliteit worden
gepresenteerd.

---

# 15. ONTWIKKELSTATUS

De volgende onderdelen zijn in het project
besproken of ontwikkeld:

- Basisstructuur van de Streamlit-applicatie.
- Werken met GitHub.
- Online uitvoering via Streamlit.
- Invoer van roostergegevens.
- Opbouw van de vakkenlijst.
- Verwerking van vakkenkeuzes.
- Roosterberekening met OR-Tools.
- Uitgebreide roostercontrole.
- Excel-export.
- Koppeling van stap 6 aan de roosterberekening.

Belangrijke recente ontwikkeling:

Stap 6O is ontwikkeld om de keuzelijst
aan de roosterberekening te koppelen.

Het uploaden van het vakkenkeuzebestand
is succesvol getest.

Dit betekent niet automatisch dat de
complete roosterketen al correct werkt.

De actuele status van afzonderlijke
functies moet worden vastgesteld door testen.

---

# 16. BELANGRIJKE BESTANDEN

Tijdens de ontwikkeling zijn onder andere
de volgende bestanden gebruikt:

8_Rooster_controleren_v08.py

9_Exporteren_Presentis_v08.py

De exacte actuele bestandsnamen en locaties
moeten in GitHub worden gecontroleerd.

Nieuwe versies kunnen oudere bestanden
hebben vervangen.

PROJECTKOMPAS.md bevindt zich in:

projectbeheer/PROJECTKOMPAS.md

Dit document is bedoeld als vast
projectoverzicht.

---

# 17. PRIVACY EN TESTGEGEVENS

Tijdens de ontwikkelfase wordt bij voorkeur
gewerkt met:

- Fictieve leerlinggegevens.
- Geanonimiseerde gegevens.
- Gepseudonimiseerde testbestanden.

Echte leerlinggegevens mogen niet zomaar
in ontwikkel- of testomgevingen worden geplaatst.

Voor gebruik met echte persoonsgegevens
moet eerst worden vastgesteld dat de
gekozen werkwijze veilig en toegestaan is.

Dit geldt ook voor:
- GitHub
- Streamlit Community Cloud
- Geüploade Excelbestanden
- Opgeslagen roosterresultaten

---

# 18. BEKENDE RISICO'S

De belangrijkste risico's zijn:

1. Een rooster kan technisch geldig zijn
   maar praktisch onbruikbaar.

2. Invoerbestanden kunnen onvolledige
   of foutieve gegevens bevatten.

3. Harde regels kunnen elkaar tegenspreken.

4. De roosterberekening kan geen oplossing vinden.

5. Individuele vakkenkeuzes kunnen leiden
   tot capaciteitsproblemen.

6. Een Excel-export kan afwijken van
   de werkwijze van de roostermaker.

7. Nieuwe codewijzigingen kunnen eerder
   werkende onderdelen verstoren.

8. Een succesvolle upload betekent niet
   automatisch een succesvolle roosterberekening.

Daarom moeten wijzigingen stapsgewijs
worden getest.

---

# 19. OPENSTAANDE PUNTEN

De volgende onderdelen moeten nog worden
gecontroleerd of bevestigd:

- De volledige actuele vakkenlijst.
- Alle definitieve lesduren.
- De exacte docentbeschikbaarheid.
- De lokaalcapaciteiten.
- De praktijkgroepscapaciteiten.
- De stagecapaciteiten.
- De verwerking van individuele vakkenkeuzes.
- De juiste koppeling tussen vak en docent.
- De verwerking van vaste lesmomenten.
- De kwaliteit van de roosterberekening.
- De bruikbaarheid van de Excel-export.
- De aansluiting op het formaat van de roostermaker.

Deze punten mogen niet zonder controle
als afgerond worden beschouwd.

---

# 20. EERSTVOLGENDE ONTWIKKELFASE

De eerstvolgende prioriteit is:

De volledige keten van vakkenkeuze
naar conceptrooster testen.

Voorgestelde testvolgorde:

STAP 1
Upload een geanonimiseerd of fictief
vakkenkeuzebestand.

STAP 2
Controleer of alle vakken en leerlingen
correct worden ingelezen.

STAP 3
Controleer of de gekozen vakken worden
doorgegeven aan de roosterberekening.

STAP 4
Genereer een conceptrooster.

STAP 5
Controleer of alle harde regels
worden gerespecteerd.

STAP 6
Controleer of alle gekozen vakken
correct zijn ingepland.

STAP 7
Controleer de Excel-export.

STAP 8
Vergelijk de uitvoer met het
aangeleverde formaat van de roostermaker.

Pas na deze controles kan worden vastgesteld
welke onderdelen daadwerkelijk gereed zijn.

---

# 21. WERKAFSPRAKEN VOOR VERDERE ONTWIKKELING

Bij toekomstige ontwikkelingen gelden
de volgende afspraken:

1. Eerst de bestaande werking begrijpen.

2. Geen nieuwe functionaliteit toevoegen
   zonder duidelijk doel.

3. Harde roosterregels hebben voorrang.

4. Zachte wensen mogen een geldig rooster
   niet onmogelijk maken.

5. Bestaande functionaliteit behouden
   tenzij een wijziging noodzakelijk is.

6. Nieuwe code zorgvuldig testen.

7. Duidelijk aangeven welke bestanden
   moeten worden vervangen.

8. Bij voorkeur complete vervangende
   bestanden aanbieden wanneer dat
   voor het bijwerken eenvoudiger is.

9. Geen functionaliteit als werkend
   beschrijven zonder voldoende testresultaten.

10. PROJECTKOMPAS.md bijwerken bij
    belangrijke wijzigingen.

---

# 22. DEFINITIE VAN SUCCES

De PWF Roosterplanner is succesvol wanneer:

- De juiste invoerbestanden kunnen worden verwerkt.
- Vakkenkeuzes correct worden gekoppeld.
- De harde roosterregels worden gerespecteerd.
- Een bruikbaar conceptrooster ontstaat.
- Conflicten duidelijk zichtbaar zijn.
- De roostermaker het resultaat kan beoordelen.
- De Excel-export aansluit op de praktijk.
- Het systeem daadwerkelijk tijd bespaart.

Het uiteindelijke doel blijft:

Een betrouwbare en praktisch bruikbare
ondersteuning voor de roostermaker van
Praktijkschool Westfriesland.

---

# 23. HUIDIGE PROJECTSTATUS

Peildatum: 16 december 2026

De ontwikkeling bevindt zich in de fase
waarin de vakkenkeuzes aan de roosterberekening
zijn gekoppeld.

Het uploaden van het vakkenkeuzebestand
is succesvol getest.

De eerstvolgende noodzakelijke controle is
of de volledige keten daadwerkelijk een
correct en bruikbaar conceptrooster oplevert.

De volledige roosterketen is nog niet
als definitief gevalideerd geregistreerd.

PROJECTSTATUS:
ACTIEVE ONTWIKKELING EN INTEGRALE TESTFASE

---

EINDE PROJECTKOMPAS
