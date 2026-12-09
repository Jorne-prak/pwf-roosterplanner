"""PWF 0.6 stap 2: losstaande centrale Excel-upload, zonder wijzigingen aan de solver."""
import io
import re
import pandas as pd
import streamlit as st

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
st.caption('Stap 2: één Excel-bestand inlezen en de acht tabbladen bekijken. Nog geen koppeling aan de roosterberekening.')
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
            st.info('De gegevens worden hier alleen bekeken. De automatische berekening van versie 0.5 blijft ongewijzigd.')
    except Exception as exc:
        st.error(f'Excel kon niet worden verwerkt: {exc}')
