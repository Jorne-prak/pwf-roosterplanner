"""PWF: audit unmapped codes, no automatic promotion to confirmed lessons."""
from collections import Counter
import pandas as pd

# Only codes confirmed by Jorne. Existing vakkoppelingen remain the authority.
CONFIRMED = {'haccp':'HACCP','orgb':'ORGB','wiez':'WIEZ','v&r':'Verkeer & Rijbewijs'}
# These are NOT automatically ignored: human review is required.
REVIEW = {'nvt':'Mogelijk administratieve vermelding',
          'volgt na vakantie':'Mogelijk administratieve vermelding'}

def _text(v):return '' if pd.isna(v) else str(v).strip()

def audit_codes(data):
    if 'OorspronkelijkeVakkeuzes' not in data or 'Vakkoppelingen' not in data:
        raise ValueError('OorspronkelijkeVakkeuzes of Vakkoppelingen ontbreekt')
    choices=data['OorspronkelijkeVakkeuzes']
    links=data['Vakkoppelingen']
    col=next((x for x in ('Broncode','Oorspronkelijk vak') if x in links),None)
    if not col or 'Roostervak' not in links:raise ValueError('Vakkoppelingen mist broncode/roostervak')
    approved={_text(r[col]).casefold():_text(r['Roostervak']) for r in links.to_dict('records')
              if _text(r.get('Status')).casefold()=='bevestigd' and _text(r['Roostervak'])}
    counts=Counter()
    for row in choices.to_dict('records'):
        for n in range(1,10):
            code=_text(row.get(f'Vak {n}')).casefold()
            if code:counts[code]+=1
    results=[]
    for code,n in sorted(counts.items()):
        if code in approved:status='Bevestigd in Excel';suggestion=approved[code]
        elif code in CONFIRMED:status='Eerder bevestigd; nog opnemen in Excel';suggestion=CONFIRMED[code]
        elif code in REVIEW:status='Administratief? Handmatig beoordelen';suggestion=''
        else:status='Nog niet bevestigd';suggestion=''
        results.append({'Broncode':code,'Aantal vermeldingen':n,'Status':status,'Voorgestelde koppeling':suggestion,
                        'Toelichting':REVIEW.get(code,'')})
    return pd.DataFrame(results),sum(counts.values())
