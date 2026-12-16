"""JOEP 0.10K: inspect engine output without guessing or approving it.

This is a strict boundary: the existing 0.10H engine and legacy export remain unchanged.
"""
from .joep_export_bridge_v010 import ExportBlokkade, normaliseer_engine_resultaat


def inspecteer_engine_uitvoer(uitkomst):
    """Return a structured diagnostic, never a release authorization."""
    if isinstance(uitkomst, tuple):
        if len(uitkomst) != 2:
            return {'gereed':False,'reden':'Engine-tuple heeft onverwacht aantal onderdelen', 'export_toegestaan':False}
        rooster, meldingen = uitkomst
        if rooster is None:
            return {'gereed':False,'reden':'Engine leverde geen rooster', 'meldingen':meldingen, 'export_toegestaan':False}
        return {'gereed':False,'reden':'Engine gebruikt nog tuple-uitvoer; status, puzzelpunten en onafhankelijke controle ontbreken', 'export_toegestaan':False}
    if not isinstance(uitkomst,dict):
        return {'gereed':False,'reden':'Onbekend engine-resultaatformaat','export_toegestaan':False}
    try:
        rooster,puzzels,status=normaliseer_engine_resultaat(uitkomst)
    except (ExportBlokkade,TypeError,ValueError) as exc:
        return {'gereed':False,'reden':str(exc),'export_toegestaan':False}
    # A well-formed result is not the same as a fully audited school timetable.
    return {'gereed':True,'status':status,'roosterregels':len(rooster),
            'puzzelpunten':len(puzzels),'reden':'Resultaatstructuur geldig; volledige schoolregelcontrole nog vereist',
            'export_toegestaan':False}
