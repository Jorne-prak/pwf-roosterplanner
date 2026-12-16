"""JOEP 0.11: one non-invasive integration facade for I-M.

The old scheduler and Excel exporter remain the active, trusted fallback.
No automatic approval and no fabricated roster data.
"""
from .joep_engine_koppeling_v010k import inspecteer_engine_uitvoer
from .joep_niet_kolom_v010l import maak_niet_overzicht
from .joep_sjabloon_export_v010m import exporteer_in_bestaand_sjabloon
from .joep_export_bridge_v010 import ExportBlokkade


def beoordeel(uitkomst):
    """Read-only assessment of the integrated engine's actual output."""
    return inspecteer_engine_uitvoer(uitkomst)


def niet_overzicht(uitkomst):
    """Never drops duplicated non-placement requests."""
    return maak_niet_overzicht(uitkomst)


def exporteer(uitkomst, sjabloon, onafhankelijke_audit, rij_sleutel):
    """Only write 'Niet' and puzzle sheet when all explicit release checks pass.

    The old exporter remains responsible for normal timetable cells.
    """
    return exporteer_in_bestaand_sjabloon(
        uitkomst, sjabloon, onafhankelijke_audit, rij_sleutel=rij_sleutel)
