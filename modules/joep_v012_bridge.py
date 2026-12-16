"""JOEP 0.12 integration boundary: one entry point, no unverified export.

The active scheduler is injected; its output is checked rather than guessed.
"""
from dataclasses import dataclass
from .joep_v011_pipeline import verwerk_engine_resultaat

@dataclass(frozen=True)
class RunReport:
    generated: bool
    export_ready: bool
    stage: str
    details: dict


def run(data, generate, *, seconds=30, maatwerk=False, lesbehoefte=None,
        sjabloon=None, rij_sleutel=None, onafhankelijke_schoolaudit=None):
    if not callable(generate):
        return RunReport(False,False,'engine',{'fout':'Geen enginefunctie beschikbaar'})
    if lesbehoefte is None:
        return RunReport(False,False,'invoer',{'fout':'Lesbehoefte ontbreekt; geen blokken overslaan'})
    try:
        raw=generate(data,seconds=seconds,maatwerk=maatwerk)
    except Exception as exc:
        return RunReport(False,False,'engine',{'fout':f'{type(exc).__name__}: {exc}'})
    report=verwerk_engine_resultaat(raw,lesbehoefte,sjabloon=sjabloon,
        rij_sleutel=rij_sleutel,onafhankelijke_schoolaudit=onafhankelijke_schoolaudit)
    return RunReport(report.fase not in ('engine-uitvoer','basiscontrole'),
                     bool(report.vrijgegeven),report.fase,report.bevindingen)
