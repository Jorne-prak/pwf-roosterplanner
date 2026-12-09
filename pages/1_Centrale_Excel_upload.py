"""PWF 0.6 stap 2: losstaande centrale Excel-upload, zonder wijzigingen aan de solver."""
import io
import re
import pandas as pd
import streamlit as st
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from controle_gegevens import check

SHEETS = {
    'Leerlingen': ['leerling', 'leerjaar', 'stage', 'vakken', 'hoofdvak'],
    'Docenten': ['docent', 'vakken', 'beschikbaar'],
    'Vakken': ['vak', 'blokken', 'max_groep'],
    'VasteBlokken': ['leerling', 'dag', 'blok', 'activiteit'],
    'VasteAVO': ['leerling', 'dag', 'blok', 'vak', 'docent', 'lokaal'],
    'Groepsstage': ['leerling', 'stagegroep', 'stagedagen'],
    'Praktijkgroepen': ['leerling', 'vak', 'praktijkgroep'],
    'Lokalen': ['lokaal', 'type'],
}

st.title('PWF Roosterplanner 0.6 | Centrale Excel-upload')
st.caption('Stap 3: één Excel-bestand inlezen, controleren en fouten per Excel-rij tonen. Nog geen koppeling aan de roosterberekening.')
st.warning('Gebruik uitsluitend fictieve testcodes. Upload geen echte of herleidbare leerlinggegevens in deze testomgeving.')

upload = st.file_uploader('Kies het centrale Excel-bestand', type=['xlsx'], key='pwf_central_upload')
if upload is None:
    st.info('Upload PWF_Centrale_Invoer_Test_v06.xlsx om de centrale invoer te testen.')
else:
    try:
        raw = upload.getvalue()
        if len(raw) > 5_000_000:
            raise ValueError('Het bestand is groter dan 5 MB.')
        sheets = pd.read_excel(io.BytesIO(raw), sheet_name=None, dtype=str,
                               keep_default_na=False, engine='openpyxl')
        missing = [name for name in SHEETS if name not in sheets]
        if missing:
            raise ValueError('Ontbrekende tabbladen: ' + ', '.join(missing))
        cleaned = {}
        errors = []
        for name, required in SHEETS.items():
            frame = sheets[name].copy()
            frame.columns = [str(col).strip().lower() for col in frame.columns]
            absent = [col for col in required if col not in frame.columns]
            if absent:
                errors.append(f'{name}: ontbrekende kolommen: {", ".join(absent)}')
            else:
                cleaned[name] = frame[required].fillna('').astype(str).apply(lambda c: c.str.strip())
        if not errors:
            for name, column, pattern in [
                ('Leerlingen', 'leerling', r'(?:TEST\w+|Leerling\d+)'),
                ('Docenten', 'docent', r'(?:DOC\w+|Docent\d+)')
            ]:
                values = cleaned[name][column]
                if values.empty or not values.str.fullmatch(pattern, case=False).all():
                    errors.append(f'{name}: gebruik uitsluitend fictieve codes.')
                if values.duplicated().any():
                    errors.append(f'{name}: dubbele codes aangetroffen.')
        if errors:
            for error in errors:
                st.error(error)
        else:
            st.success('Excel ingelezen: alle acht tabbladen en verplichte kolommen gevonden.')
            st.caption('Dit is een eerste structuurcontrole, nog geen volledige rooster- of conflictvalidatie.')
            st.dataframe(pd.DataFrame([
                {'Tabblad': name, 'Aantal regels': len(frame), 'Aantal kolommen': len(frame.columns)}
                for name, frame in cleaned.items()
            ]), use_container_width=True, hide_index=True)
            selected = st.selectbox('Bekijk een tabblad', list(SHEETS))
            st.dataframe(cleaned[selected], use_container_width=True, hide_index=True)
            st.subheader('Automatische gegevenscontrole')
            findings=check(cleaned)
            if findings.empty:
                st.success('Gegevenscontrole akkoord: geen fouten gevonden in de uitgevoerde controles.')
            else:
                st.error(f'{len(findings)} probleemmeldingen gevonden. Pas het Excel-bestand aan en upload opnieuw.')
                st.dataframe(findings,use_container_width=True,hide_index=True)
                st.download_button('Download foutoverzicht (CSV)',findings.to_csv(index=False,sep=';').encode('utf-8-sig'),'PWF_foutoverzicht_v06.csv',mime='text/csv')
            st.info('De automatische roosterberekening blijft ongewijzigd. Een foutloze invoer garandeert nog geen haalbaar rooster.')
    except Exception as exc:
        st.error(f'Excel kon niet worden verwerkt: {exc}')
