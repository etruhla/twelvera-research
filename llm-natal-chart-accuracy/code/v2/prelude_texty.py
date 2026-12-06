"""Výklady Prelude 9B (base) -> řádky ve formátu results/readings.csv (readings-prelude.csv) a texty pro jazykovou kontrolu.
Úprava výstupu base modelu (jediná): text se zkrátí za poslední úplnou větu, protože base model často
skončí uprostřed věty (limit 1000 tokenů nebo konec dokumentu). Výklad pod 150 slov po úpravě má stav 'kratky'
a do analýzy nevstupuje."""
import json, csv, re, os, sys
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H)
from detektor import detect
B = {b['id']: b for b in json.load(open(os.path.join(H, '..', 'correlation-c', 'births.json')))}
MIN_WORDS = 150
def trim(t):
    t = t.rstrip()
    m = list(re.finditer(r'[.!?…](?:["”’)\]]|\s*\[E\d+\])*(?=\s|$)', t))
    return t[:m[-1].end()] if m else ''
def load():
    out = []
    for l in open(os.path.join(H, '..', 'prelude', 'readings-long.jsonl')):
        r = json.loads(l); r['text'] = trim(r['raw']); r['trimmed'] = r['text'] != r['raw'].rstrip(); out.append(r)
    return out
if __name__ == '__main__':
    rows = []
    for r in load():
        if r['part'] != 'main': continue
        b = B[r['birth']]; words = len(r['text'].split())
        stav = 'ok' if words >= MIN_WORDS else ('prazdne' if words == 0 else 'kratky')
        row = dict(cid=r['cid'], model='prelude-9b-base', provider='ollama', cond=r['cond'], birth=r['birth'], rep=r['rep'], cas=int(b['timeKnown']),
                   zdroj='prvni', stav=stav)
        d, _ = detect(r['text'], b)
        if stav != 'ok': d = {k: 0 for k in d}
        row.update(d); rows.append(row)
    with open(os.path.join(H, 'readings-prelude.csv'), 'w') as f:
        w = csv.DictWriter(f, list(rows[0])); w.writeheader(); w.writerows(rows)
    import collections as C
    print(C.Counter((r['cond'], r['stav']) for r in rows))
