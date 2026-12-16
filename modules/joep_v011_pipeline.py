"""JOEP 0.11: single orchestration entrypoint, strict fail-closed integration.

This does not silently change the active Streamlit page or the legacy exporter.
"""
from dataclasses import dataclass
from typing import Any
from .joep_v011_fase2_controle import beoordeel_fase2
from .joep_export_bridge_v010 import ExportBlokkade
from .joep_engine_koppeling_v010k import inspecteer_engine_uitvoer
from .joep_niet_kolom_v010l import maak_niet_overzicht
from .joep_sjabloon_export_v010m import exporteer_in_bestaand_sjabloon

@dataclass(frozen=True)
class Uitkomst:
    fase: str
    volledig: bool
    vrijgegeven: bool
    bevindingen: dict
    excel: bytes | None = None


def verwerk_engine_resultaat(engine_resultaat: Any, lesbehoefte: Any,
                            *, sjabloon: bytes | None = None,
                            rij_sleutel: dict | None = None,
                            onafhankelijke_schoolaudit: dict | None = None) -> Uitkomst:
    """One pipeline for diagnostic accounting and optional strictly audited export.

    The complete school audit must be supplied by an independent verified checker.
    It cannot be inferred from a solver status or basic collision checks.
    """
    structure = inspecteer_engine_uitvoer(engine_resultaat)
    if not structure.get('gereed'):
        return Uitkomst('engine-uitvoer',False,False,{'structuur':structure})
    checks = beoordeel_fase2(engine_resultaat, lesbehoefte)
    report = {'structuur':structure,'basiscontrole':checks}
    if not checks['lesblokken']['boekhouding_ok'] or checks['conflicten']:
        return Uitkomst('basiscontrole',False,False,report)
    if onafhankelijke_schoolaudit is None:
        report['blokkade']='Volledige onafhankelijke schoolregelcontrole ontbreekt'
        return Uitkomst('schoolcontrole',False,False,report)
    if not isinstance(onafhankelijke_schoolaudit,dict) or (
        onafhankelijke_schoolaudit.get('goedgekeurd') is not True or
        onafhankelijke_schoolaudit.get('harde_conflicten') != [] or
        onafhankelijke_schoolaudit.get('lesblokcontrole_ok') is not True):
        report['blokkade']='Onafhankelijke schoolaudit heeft het rooster niet goedgekeurd'
        return Uitkomst('schoolcontrole',False,False,report)
    if not sjabloon or not rij_sleutel:
        report['blokkade']='Echt sjabloon of geverifieerde leerlingrijen ontbreken'
        return Uitkomst('sjabloon',False,False,report)
    try:
        output,details=exporteer_in_bestaand_sjabloon(
            engine_resultaat,sjabloon,onafhankelijke_schoolaudit,rij_sleutel=rij_sleutel)
    except ExportBlokkade as exc:
        report['blokkade']=str(exc)
        return Uitkomst('sjabloon',False,False,report)
    report['sjabloon']=details
    # The template writer fills only Niet + puzzle sheet, not the normal timetable.
    # Therefore it is NEVER a complete Excel schedule and must not be released as such.
    report['blokkade']='Reguliere roosterlessen zijn nog niet in het sjabloon geschreven'
    return Uitkomst('roosterexport',False,False,report,excel=None)
