"""PWF 0.9: vaste lesmomenten, daarna gezamenlijke AVO en lokaalregels."""
from vaste_lesmomenten_v09 import voorbereiden
from avo_lokalen_v09 import generate_met_avo_en_lokalen

def generate_met_vaste_lessen(data, seconds=30):
    prepared,errors=voorbereiden(data)
    if errors:
        return None,errors
    return generate_met_avo_en_lokalen(prepared,seconds=seconds)
