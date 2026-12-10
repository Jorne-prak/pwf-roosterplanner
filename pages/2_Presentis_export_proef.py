"""Optionele Streamlit-pagina, los van de bestaande roosterberekening."""
import sys
from pathlib import Path
import streamlit as st
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
from presentis_export_v07 import VELDEN, controleer_rooster, exporteer_presentis_csv

st.title('Presentis-export (proefversie)')
st.warning('Voorlopig CSV-formaat, niet bevestigd door Presentis. Alleen fictieve testgegevens gebruiken.')
st.info('Deze pagina verandert de bestaande roosterberekening niet. Upload voorlopig een rooster-CSV met de hieronder getoonde kolommen.')
st.caption('Vereiste kolommen: ' + ', '.join(VELDEN[:7]))
upload = st.file_uploader('Roostergegevens (CSV)', type='csv')
start = st.date_input('Startdatum')
eind = st.date_input('Einddatum', value=start)
if upload is not None:
    try:
        df = pd.read_csv(upload, sep=None, engine='python', dtype=str, encoding='utf-8-sig').fillna('')
        ontbrekend = [c for c in VELDEN[:7] if c not in df.columns]
        if ontbrekend:
            st.error('Ontbrekende kolommen: ' + ', '.join(ontbrekend))
        else:
            regels = df.to_dict('records')
            start_s, eind_s = start.strftime('%d-%m-%Y'), eind.strftime('%d-%m-%Y')
            fouten = controleer_rooster(regels, start_s, eind_s)
            if fouten:
                st.error('Export geblokkeerd: controleer de invoer.')
                for fout in fouten[:30]:
                    st.write('- ' + fout)
            else:
                st.success(f'{len(regels)} roosterregels gecontroleerd.')
                st.dataframe(df, use_container_width=True)
                st.download_button('Download voorlopige Presentis-CSV',
                    data=exporteer_presentis_csv(regels, start_s, eind_s),
                    file_name='PWF_Presentis_proefexport.csv', mime='text/csv')
    except Exception as exc:
        st.error(f'CSV kon niet worden gelezen: {exc}')
