"""Afzonderlijke Streamlit-pagina: centraal Excel -> bestaande engine -> voorlopige CSV."""
import sys
from pathlib import Path
from datetime import date
import pandas as pd
import streamlit as st

sys.path.insert(0,str(Path(__file__).resolve().parent))
from rooster_engine_v06 import generate
from presentis_koppeling_v07 import maak_export

TABBLADEN=['Leerlingen','Docenten','Vakken','VasteBlokken','VasteAVO','Groepsstage','Praktijkgroepen','Lokalen']
st.title('Excel naar Presentis (proefexport)')
st.warning('Niet gevalideerd als Presentis-importbestand. Gebruik uitsluitend fictieve codes.')
st.write('Eén Excel-upload, OR-Tools-berekening en voorlopige CSV-download.')
upload=st.file_uploader('Centraal Excel-bestand',type='xlsx',key='presentis_excel_v07')
start=st.date_input('Startdatum rooster',value=date(2027,9,1))
eind=st.date_input('Einddatum rooster',value=date(2028,7,31))
if upload is not None:
    try:
        excel=pd.ExcelFile(upload)
        missing=[s for s in TABBLADEN if s not in excel.sheet_names]
        if missing:
            st.error('Ontbrekende tabbladen: '+', '.join(missing))
        else:
            data={s:pd.read_excel(excel,sheet_name=s).fillna('') for s in TABBLADEN}
            st.caption('Let op: dit is een technische proef; gebruik de uitgebreide gegevenscontrole in de bestaande uploadpagina voordat je deze export vertrouwt.')
            if st.button('Bereken rooster en maak voorlopige export'):
                with st.spinner('Rooster berekenen...'):
                    rooster,errors=generate(data,seconds=30)
                if errors:
                    st.error('Rooster niet berekend: '+'; '.join(errors[:12]))
                elif rooster is None:
                    st.error('Roosterberekening gaf geen resultaat.')
                else:
                    csv_data,meldingen,aantal=maak_export(rooster,data['Leerlingen'],start,eind)
                    if csv_data is None:
                        st.error('Export geblokkeerd: '+'; '.join(meldingen[:15]))
                    else:
                        st.success(f'{aantal} lesregels beschikbaar voor de voorlopige CSV-export.')
                        for melding in meldingen:st.info(melding)
                        st.download_button('Download voorlopige Presentis-CSV',csv_data,
                            'PWF_Presentis_uit_ORtools_PROEF.csv','text/csv')
    except Exception as exc:
        st.error(f'Bestand of berekening kon niet worden verwerkt: {exc}')
