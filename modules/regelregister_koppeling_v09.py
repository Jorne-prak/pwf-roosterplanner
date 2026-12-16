"""PWF v0.9: strict, read-only rule-register bridge.

This bridge validates the workbook and produces a structured policy. It deliberately
refuses unsupported constraints rather than claiming that OR-Tools enforces them.
"""
from dataclasses import dataclass
from typing import Mapping
import pandas as pd

REQUIRED = {'H-ALG-01','H-K12-01','H-K3-01','H-VAK-01','H-HOOFD-01','Z-HOOFD-02','H-ORGB-01'}
SUPPORTED = {'H-ALG-01','H-VAK-01','H-K12-01','H-HOOFD-01','Z-HOOFD-02','H-ORGB-01'}

class RegisterError(ValueError): pass

@dataclass(frozen=True)
class RegisterPolicy:
    rules: Mapping[str, dict]
    mapping: Mapping[str, str]
    blocks_per_mention: Mapping[str, int]
    def get(self, rule_id): return self.rules[rule_id]
    @property
    def unimplemented(self):
        return sorted(set(self.rules)-SUPPORTED)

def load_register(workbook):
    """Accept a path, file-like Excel stream or dictionary of pandas DataFrames."""
    data = workbook if isinstance(workbook, dict) else pd.read_excel(workbook, sheet_name=None)
    for name in ('Regelregister','Vakkoppelingen'):
        if name not in data: raise RegisterError(f'Verplicht tabblad ontbreekt: {name}')
    table=data['Regelregister'].fillna('')
    columns=['Regel-ID','Regel / afspraak','Type','Status afspraak']
    if any(c not in table.columns for c in columns):raise RegisterError('Kolommen ontbreken in Regelregister')
    rules={}
    for _,row in table.iterrows():
        rid=str(row['Regel-ID']).strip()
        if not rid:continue
        if rid in rules:raise RegisterError(f'Dubbele regelcode: {rid}')
        if str(row['Status afspraak']).strip().casefold()!='bevestigd':
            raise RegisterError(f'Niet-bevestigde regel: {rid}')
        rules[rid]=row.to_dict()
    missing=REQUIRED-set(rules)
    if missing:raise RegisterError(f'Verplichte regels ontbreken: {sorted(missing)}')
    checks={'H-ALG-01':['3 lesblokken per dag'], 'H-K12-01':['geen individuele vakkeuzes'],
            'H-VAK-01':['1 lesblok'], 'H-HOOFD-01':['2 lesblokken'],
            'Z-HOOFD-02':['los mag'], 'H-ORGB-01':['3 aaneengesloten','dezelfde docent','hetzelfde lokaal']}
    for rid,phrases in checks.items():
        text=str(rules[rid]['Regel / afspraak']).casefold()
        for phrase in phrases:
            if phrase.casefold() not in text:raise RegisterError(f'{rid}: onherkende of gewijzigde regeltekst ({phrase})')
    links=data['Vakkoppelingen'].fillna('')
    for col in ['Broncode','Roostervak','Status','Lesblokken per vermelding']:
        if col not in links.columns:raise RegisterError(f'Vakkoppelingen mist: {col}')
    mapping={};blocks={}
    for _,row in links.iterrows():
        src=str(row['Broncode']).strip().casefold();target=str(row['Roostervak']).strip()
        if not src:continue
        if src in mapping:raise RegisterError(f'Dubbele vakcode: {src}')
        if not target or str(row['Status']).strip().casefold()!='bevestigd':raise RegisterError(f'Vakcode niet bevestigd: {src}')
        try:n=int(row['Lesblokken per vermelding'])
        except (ValueError,TypeError):raise RegisterError(f'Lesblokken ontbreken voor {src}')
        if n!=1:raise RegisterError(f'{src}: een vermelding moet een blok zijn')
        mapping[src]=target;blocks[src]=n
    return RegisterPolicy(rules,mapping,blocks)

def validate_for_scheduling(policy, enforced_rule_ids):
    """Fail closed: callers must explicitly attest enforcement in the actual engine."""
    missing={rid for rid,r in policy.rules.items() if str(r.get('Type','')).strip().casefold()=='hard'}-set(enforced_rule_ids)
    if missing:raise RegisterError('Roosterberekening geblokkeerd; harde regels nog niet gekoppeld: '+', '.join(sorted(missing)))
    return True
