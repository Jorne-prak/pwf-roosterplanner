"""JOEP 0.10J: explicit engine-result adapter, without altering scheduling logic."""
from .joep_export_bridge_v010 import ExportBlokkade, normaliseer_engine_resultaat


def maak_exportresultaat(engine_uitkomst, *, controle_ok=False, harde_conflicten=None):
    """Accept only an explicit result contract, not guessed tuple positions.

    The independent full-school rule audit must explicitly set controle_ok=True.
    """
    if not isinstance(engine_uitkomst, dict):
        raise ExportBlokkade('Engine-uitkomst is nog geen expliciet exportcontract; pas engine-output aan')
    if controle_ok is not True:
        raise ExportBlokkade('Onafhankelijke harde-regelcontrole ontbreekt of is afgekeurd')
    if harde_conflicten is None:
        raise ExportBlokkade('Lijst met harde conflicten ontbreekt')
    if harde_conflicten:
        raise ExportBlokkade('Harde conflicten aanwezig: export geblokkeerd')
    result=dict(engine_uitkomst)
    result['ControleOK']=True
    result['HardeConflicten']=[]
    normaliseer_engine_resultaat(result)
    return result
