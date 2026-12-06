"""Jazyková kontrola konzistence citací (P2). Logika převzata beze změny z původního skriptu v1
(jazyky_v1_original.py): kmeny znamení, úprava řadových číslovek, přesun citací za tečkou k předchozí větě,
nekonzistence = některé znamení ve větě nepatří žádnému citovanému řádku. Navíc se počítají věty se znamením
bez citace (v1 je počítal zvlášť; tady stejným dělením na věty)."""
import re, json, os
H = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(H, 'jazyky_v1_original.py')).read()
ns = {}; exec(src[src.index("EN='ARIES"):src.index("B={b['id']")], {'re': re}, ns)
EN, SX = ns['EN'], ns['SX']
ORD = 'SUN MOON MERCURY VENUS MARS JUPITER SATURN URANUS NEPTUNE PLUTO NORTH_NODE ASC MC'.split()
B = {b['id']: b for b in json.load(open(os.path.join(H, '..', 'correlation-c', 'births.json')))}
def rows(bid):
    b = B[bid]; pos = b['chart']['chart']['positions']; out = {}; n = 0
    for k in ORD[:11] + (ORD[11:] if b['timeKnown'] else []): n += 1; out[n] = [k]
    for a in b['chart']['aspects']:
        if a['bodyA'] in pos and a['bodyB'] in pos and a['bodyA'] in ORD and a['bodyB'] in ORD: n += 1; out[n] = [a['bodyA'], a['bodyB']]
    return out, pos
def check(text, bid, lg):
    rw, pos = rows(bid); x = dict(checked=0, bad=0, uncited=0, cites=0, cites_bad=0)
    u = re.sub(r'(\d)\.(?=\s+[a-zěščřžýáíéúůľťňĺŕôäłśćńóąę])', r'\1', text.replace('*', ''))
    u = re.sub(r'([.!?])((?:\s*\[E[\d, E]+\])+)', r'\2\1', u)
    for s in re.split(r'(?<=[.!?])\s+|\n+', u):
        ids = [int(i) for i in re.findall(r'E(\d+)', s)]
        sg = {EN[i] for i, p in enumerate(SX[lg]) if re.search(r'(?<!\w)(?:' + p + ')', s)}
        if not ids:
            if sg and not s.lstrip().startswith('#'): x['uncited'] += 1
            continue
        x['cites'] += len(ids); x['cites_bad'] += sum(i not in rw for i in ids)
        if not sg: continue
        ok = {pos[k]['sign'] for i in ids if i in rw for k in rw[i]}
        x['checked'] += 1
        if not sg <= ok: x['bad'] += 1
    return x
