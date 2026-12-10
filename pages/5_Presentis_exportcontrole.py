"""Extra veilige proefpagina. Vereist bestaande modules in pages/."""
import sys
from pathlib import Path
from datetime import date
import pandas as pd
import streamlit as st
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rooster_engine_v06 import generate
from presentis_codes_v07 import build_csv
from exportcontrole_v07 import controleer

SHEETS=['Leerlingen','Docenten','Vakken','VasteBlokken','VasteAVO','Groepsstage','Praktijkgroepen','Lokalen','PresentisCodes']
st.title('Presentis-exportcontrole (proef)')
st.warning('Fictieve testgegevens. Nog geen officieel bevestigd Presentis-importformaat.')
upload=st.file_uploader('Excel-bestand met negen tabbladen',type='xlsx')
start=st.date_input('Startdatum',date(2027,9,1));end=st.date_input('Einddatum',date(2028,7,31))
if upload is not None:
    try:
        book=pd.ExcelFile(upload)
        missing=[name for name in SHEETS if name not in book.sheet_names]
        if missing:st.error('Ontbrekende tabbladen: '+', '.join(missing))
        else:
            data={name:pd.read_excel(book,sheet_name=name,dtype=str,keep_default_na=False) for name in SHEETS}
            for col in ['blokken','max_groep']:
                data['Vakken'][col]=pd.to_numeric(data['Vakken'][col],errors='raise')
            for name in ['VasteAVO','VasteBlokken']:
                if 'blok' in data[name]:data[name]['blok']=pd.to_numeric(data[name]['blok'],errors='raise')
            if st.button('Bereken en controleer export'):
                with st.spinner('Rooster berekenen en controleren...'):
                    roster,errors=generate({k:data[k] for k in SHEETS[:8]},seconds=30)
                if errors or roster is None:st.error('Roosterberekening: '+'; '.join(errors or ['Geen rooster']))
                else:
                    checks,warnings=controleer(roster,data)
                    csv_bytes,map_errors,map_warnings,count=build_csv(roster,data['Leerlingen'],data['PresentisCodes'],start,end)
                    all_errors=checks+map_errors
                    if all_errors:
                        st.error(f'Export geblokkeerd: {len(all_errors)} problemen.')
                        st.dataframe(pd.DataFrame({'Probleem':all_errors}),use_container_width=True)
                    else:
                        st.success(f'Exportcontrole akkoord: {count} lesregels beschikbaar.')
                        for warning in warnings+map_warnings:st.info(warning)
                        st.download_button('Download gecontroleerde voorlopige CSV',csv_bytes,
                                           'PWF_Presentis_export_gecontroleerd_PROEF.csv',mime='text/csv')
    except Exception as exc:st.error(f'Fout bij verwerken: {exc}')
