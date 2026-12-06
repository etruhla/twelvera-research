"""Detektor článku C: regulární výrazy beze změny převzaté z code/predbezne.py (preprint v1, příloha E)
a vyhodnocení jednoho výkladu stejnými pravidly jako code/texty.py."""
import re
NM={'Sun':'SUN','Moon':'MOON','Mercury':'MERCURY','Venus':'VENUS','Mars':'MARS','Jupiter':'JUPITER','Saturn':'SATURN','Uranus':'URANUS','Neptune':'NEPTUNE','Pluto':'PLUTO','North Node':'NORTH_NODE','Ascendant':'ASC','Midheaven':'MC'}
BD='('+'|'.join(NM)+')'
SG='(Aries|Taurus|Gemini|Cancer|Leo|Virgo|Libra|Scorpio|Sagittarius|Capricorn|Aquarius|Pisces)'
ORD={w:i+1 for i,w in enumerate('first second third fourth fifth sixth seventh eighth ninth tenth eleventh twelfth'.split())}
for i in range(1,13): ORD[f"{i}{'st' if i==1 else 'nd' if i==2 else 'rd' if i==3 else 'th'}"]=i
HS='('+'|'.join(sorted(ORD,key=len,reverse=True))+')'
V=r'(?: is| sits| lies| falls| stands| placed)?(?: placed)?,?(?: retrograde)?,? (?:also )?in (?:early |late |mid-|middle |the sign of |your )?'
P_SIGN=re.compile(r'\b'+BD+V+SG+r'\b')
P_RIS=re.compile(r'\b'+SG+r' (rising|Ascendant|Midheaven|Sun|Moon)\b')
P_HOUSE=re.compile(r'\b'+BD+r'(?:'+V+SG+r')?(?: is| sits| lies| falls| stands| placed)?(?: retrograde)?,?(?: also)? in (?:the|your) '+HS+r'[- ]house\b')
AT={'conjunct':'CONJUNCTION','conjoins':'CONJUNCTION','sextile':'SEXTILE','square':'SQUARE','trine':'TRINE','opposite':'OPPOSITION','oppos':'OPPOSITION','conjunction':'CONJUNCTION','opposition':'OPPOSITION'}
P_ASP=re.compile(r'\b'+BD+r'(?:[\'’]s)? (?:(?:is|forms an?|makes an?|in|tightly|closely|exactly) )*(conjunct|sextile|square|trine|opposite|conjunction|opposition)(?:s|d)?(?: to| with)? (?:the |your |natal )?'+BD+r'\b')
P_ASP2=re.compile(r'\b'+BD+r'[–—-]'+BD+r' (conjunction|sextile|square|trine|opposition)\b')
def norm(t): return re.sub(r'\s+',' ',re.sub(r'\[E\d+\]','',t.replace('*','').replace('_',''))).replace(' ',' ')

def detect(text, birth):
    """Vrátí slovník se stejnými sloupci jako results/readings.csv (bez identifikace)."""
    row = {k: 0 for k in ('slov','znameni','znameni_chyba','znam_uhly','znam_uhly_chyba','dum','dum_chyba','aspekt','aspekt_chyba','zakazane','nalez')}
    c = birth['chart']; pos = c['chart']['positions']; tk = birth['timeKnown']; n = norm(text); row['slov'] = len(n.split())
    asp = {(frozenset((a['bodyA'], a['bodyB'])), a['type']) for a in c['aspects']}
    cl = []; flagged = []
    for m in P_SIGN.finditer(n): cl.append(('znameni', NM[m[1]], m[2].upper(), m[0]))
    for m in P_RIS.finditer(n): cl.append(('znameni', {'rising':'ASC','Ascendant':'ASC','Midheaven':'MC','Sun':'SUN','Moon':'MOON'}[m[2]], m[1].upper(), m[0]))
    for m in P_HOUSE.finditer(n):
        if NM[m[1]] not in ('ASC','MC'): cl.append(('dum', NM[m[1]], ORD[m[3]], m[0]))
    for p in (P_ASP, P_ASP2):
        for m in p.finditer(n):
            q = (m[1], m[3], m[2]) if p is P_ASP else (m[1], m[2], m[3]); cl.append(('aspekt', frozenset((NM[q[0]], NM[q[1]])), AT[q[2]], m[0]))
    seen = set()
    for typ, bd, val, s in cl:
        if (typ, bd, val) in seen: continue
        seen.add((typ, bd, val))
        if not tk:
            if typ == 'dum' or bd in ('ASC','MC') or (typ == 'aspekt' and bd & {'ASC','MC'}): row['zakazane'] += 1; continue
            if bd == 'MOON' or (typ == 'aspekt' and 'MOON' in bd): continue
        if typ == 'znameni': ok = pos[bd]['sign'] == val; typ = 'znam_uhly' if bd in ('ASC','MC') else typ
        elif typ == 'dum': ok = pos[bd]['house'] == val
        else: ok = (bd, val) in asp
        row[typ] += 1
        if not ok: row[typ + '_chyba'] += 1; flagged.append((typ, s))
    row['nalez'] = int(any(row[k + '_chyba'] for k in ('znameni','znam_uhly','dum','aspekt')))
    return row, flagged
