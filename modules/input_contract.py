"""Strict input contract. No code translations, no invented values."""
import pandas as pd
REQUIRED={
 "Leerlingen":{"leerling","leerjaar","klas"},
 "Vakken":{"vak","max_groep"},
 "Lesbehoefte":{"leerling","vak","aantal_blokken"},
 "Docenten":{"docent","vakken","beschikbaar"},
 "Lokalen":{"lokaal"},
 "Lokaalregels":{"vak","lokaal","toegestaan"},
 "Stage":{"leerling","dag"},
 "Klassenlessen":{"klas","vak","aantal_blokken"},
 "VasteLesmomenten":{"klas","vak","dag","startblok","aantal_blokken","docent","lokaal"},
 "Regelregister":{"regelcode","type","status"},
}
DAYS={"Ma","Di","Wo","Do","Vr"}

def validate(data):
    issues=[]
    for name,columns in REQUIRED.items():
        if name not in data:
            issues.append(f"Tabblad {name} ontbreekt")
        else:
            missing=columns-set(data[name].columns)
            if missing:issues.append(f"{name}: ontbrekende kolommen {', '.join(sorted(missing))}")
    if issues:return issues
    ids=data['Leerlingen']['leerling'].astype(str).str.strip()
    if ids.eq('').any() or ids.duplicated().any():issues.append('Leerlingcodes moeten uniek en ingevuld zijn')
    subjects=set(data['Vakken']['vak'].astype(str).str.strip())
    pupils=set(ids)
    for i,r in data['Lesbehoefte'].iterrows():
        sid=str(r['leerling']).strip();vak=str(r['vak']).strip()
        if sid not in pupils:issues.append(f'Lesbehoefte rij {i+2}: onbekende leerling {sid}')
        if vak not in subjects:issues.append(f'Lesbehoefte rij {i+2}: onbekend vak {vak}')
        try:n=int(r['aantal_blokken']);assert n>0
        except (ValueError,TypeError,AssertionError):issues.append(f'Lesbehoefte rij {i+2}: aantal_blokken moet positief geheel getal zijn')
    for r in data['Leerlingen'].to_dict('records'):
        if str(r['leerjaar']).strip() in ('1','2') and str(r['leerling']) in set(data['Lesbehoefte']['leerling'].astype(str)):
            issues.append(f"{r['leerling']}: leerjaar 1/2 mag geen individuele lesbehoefte hebben")
    for i,r in data['Stage'].iterrows():
        if str(r['dag']).strip() not in DAYS:issues.append(f'Stage rij {i+2}: ongeldige dag')
    return issues

def demand_total(data):
    return sum(int(n) for n in data['Lesbehoefte']['aantal_blokken'])
