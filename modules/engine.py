"""Single public entrypoint, fail closed until all school rules are implemented."""
from .input_contract import validate,demand_total

def generate(data,seconds=30):
    issues=validate(data)
    if issues:return None,issues
    total=demand_total(data)
    return None,[f'{total} gevraagde leerlinglesblokken herkend. Geen rooster vrijgegeven: '
                 'klas-AVO, stagecapaciteit, groepslessen, ORGB, vaste lesmomenten en docenten/lokalen '
                 'moeten eerst gezamenlijk in CP-SAT worden afgedwongen.']
