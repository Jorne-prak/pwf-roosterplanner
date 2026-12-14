"""Plan AVO alleen in geschikte lokalen; overige vakken via nieuwe OR-Tools-engine."""
from avo_klas3_v09 import plan_avo
from rooster_engine_v09_lokalen import generate
from lokaalregels_v09 import controleer

def generate_met_avo_en_lokalen(data,seconds=30):
    allowed,errors=controleer(data)
    if errors:return None,errors
    if 'Klassen' not in data:return generate(data,seconds=seconds)
    prepared=dict(data)
    prepared['Lokalen']=data['Lokalen'][data['Lokalen']['lokaal'].isin(allowed['AVO'])].copy()
    fixed,errors=plan_avo(prepared)
    if errors:return None,errors
    fixed['Lokalen']=data['Lokalen']
    return generate(fixed,seconds=seconds)
