"""Separate Streamlit page, preserving existing working planner."""
import sys
from pathlib import Path
from datetime import date
import pandas as pd
import streamlit as st
sys.path.insert(0,str(Path(__file__).resolve().parent))
from rooster_engine_v06 import generate
from presentis_codes_v07 import build_csv

SHEETS=['Leerlingen','Docenten','Vakken','VasteBlokken','VasteAVO','Groepsstage','Praktijkgroepen','Lokalen','PresentisCodes']
st.title('Presentis-codekoppeling (proef)')
st.warning('Alleen fictieve gegevens. De CSV is nog geen bevestigd Presentis-importbestand.')
st.write('Upload één Excel-bestand met negen tabbladen. Alle koppelingen zijn verplicht voor geëxporteerde lessen.')
upload=st.file_uploader('Centraal Excel-bestand met PresentisCodes',type='xlsx',key='presentis_codes_v07')
start=st.date_input('Startdatum',date(2027,9,1),key='pc_start')
end=st.date_input('Einddatum',date(2028,7,31),key='pc_end')
if upload is not None:
    try:
        xls=pd.ExcelFile(upload)
        missing=[x for x in SHEETS if x not in xls.sheet_names]
        if missing:st.error('Ontbrekende tabbladen: '+', '.join(missing))
        else:
            data={name:pd.read_excel(xls,sheet_name=name,dtype=str,keep_default_na=False) for name in SHEETS}
            # Convert numeric fields for existing engine; other columns stay as entered.
            for col in ['leerjaar']:
                if col in data['Leerlingen']:data['Leerlingen'][col]=pd.to_numeric(data['Leerlingen'][col],errors='raise')
            for col in ['blokken','max_groep']:
                if col in data['Vakken']:data['Vakken'][col]=pd.to_numeric(data['Vakken'][col],errors='raise')
            for name in ['VasteAVO','VasteBlokken']:
                if 'blok' in data[name]:data[name]['blok']=pd.to_numeric(data[name]['blok'],errors='raise')
            if st.button('Bereken en vertaal codes',key='pc_calc'):
                with st.spinner('Rooster berekenen...'):
                    rooster,errs=generate({k:data[k] for k in SHEETS[:8]},seconds=30)
                if errs:st.error('Roosterberekening: '+'; '.join(errs[:15]))
                elif rooster is None:st.error('Geen rooster berekend.')
                else:
                    result,errors,warnings,count=build_csv(rooster,data['Leerlingen'],data['PresentisCodes'],start,end)
                    if errors:
                        st.error(f'Export geblokkeerd: {len(errors)} koppel- of roosterfouten.')
                        st.dataframe(pd.DataFrame({'Probleem':errors}),use_container_width=True)
                    else:
                        st.success(f'{count} lesregels met gekoppelde codes beschikbaar.')
                        for warning in warnings:st.info(warning)
                        st.download_button('Download voorlopige Presentis-CSV',result,
                            'PWF_Presentis_met_codes_PROEF.csv',mime='text/csv')
    except Exception as exc:st.error(f'Excel of berekening kon niet worden verwerkt: {exc}')
