"""Tabulky revidovaného rukopisu C. Čte jen grafy/data.csv a záznamy ruční kontroly v kontrola/;
nic negeneruje ani nemění. Výstup: tables.md (tři oddělené tabulky + doplňkové) a tables-stats.csv pro grafy.
Testy jsou z agregovaných počtů, tedy nepárové a bez ohledu na shlukování podle narození; párovou
analýzu po narozeních lze udělat jen ze surových výsledků (viz remaining-problems.md)."""
import csv, json, math, os, collections as C
from scipy.stats import fisher_exact
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(H)
CONDS = ['P0', 'P1', 'P2', 'P3', 'P4']
def wilson(k, n, z=1.959964):
    p = k / n; d = 1 + z*z/n
    c = (p + z*z/(2*n)) / d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n)) / d
    return max(0, c-h), min(1, c+h)
def newcombe(k1, n1, k2, n2):  # rozdíl p2 - p1, hybridní skórový interval (Newcombe 1998, metoda 10)
    p1, p2 = k1/n1, k2/n2; l1, u1 = wilson(k1, n1); l2, u2 = wilson(k2, n2); d = p2 - p1
    return d, d - math.sqrt((p2-l2)**2 + (u1-p1)**2), d + math.sqrt((u2-p2)**2 + (p1-l1)**2)
def holm(ps):
    order = sorted(range(len(ps)), key=lambda i: ps[i]); adj = [0]*len(ps); run = 0
    for rank, i in enumerate(order):
        run = max(run, min(1, ps[i]*(len(ps)-rank))); adj[i] = run
    return adj
def pct(k, n): lo, hi = wilson(k, n); return f"{k}/{n} ({100*k/n:.1f}; {100*lo:.1f}–{100*hi:.1f})"
def fp(p): return '<0.001' if p < 0.001 else f"{p:.3f}"
R = list(csv.DictReader(open(os.path.join(P, 'grafy', 'data.csv'))))
D = {(r['model'], r['cond']): r for r in R}
# Počty tvrzení a dokončených výkladů se berou z řádků po jednotlivých výkladech (revize-mac/texty.csv):
# souhrn v data.csv počítal dva prázdné výstupy LFM3 P4 jako dokončené a tvrzení vytahoval starší skript,
# takže se obrázek 5 rozcházel s doplňkovou tabulkou S6. Původní data se nemění, přepisuje se jen načtená kopie.
IDS = {'claude-fable-5-2': 'Claude Fable 5.2', 'claude-opus-5-5': 'Claude Opus 5.5', 'claude-sonnet-5-5': 'Claude Sonnet 5.5', 'deepseek/deepseek-v4.1-flash': 'DeepSeek V4.1 Flash',
       'gpt-5.6-terra': 'GPT-5.6 Terra', 'gpt-6-luna': 'GPT-6 Luna', 'gpt-6.1-sol': 'GPT-6.1 Sol', 'gpt-6.1-terra': 'GPT-6.1 Terra', 'gpt-6.2-sol': 'GPT-6.2 Sol',
       'google/gemma-3-4b-it': 'Gemma 3 4B', 'google/gemma-4-26b-a4b-it': 'Gemma 4 26B', 'google/gemma-4-31b-it': 'Gemma 4 31B', 'ibm-granite/granite-4.2-8b': 'Granite 4.2 8B',
       'liquid/lfm-3-1.7b': 'LFM3 1.7B', 'meta-llama/llama-3.1-8b-instruct': 'Llama 3.1 8B', 'meta-llama/llama-3.2-3b-instruct': 'Llama 3.2 3B', 'mistralai/ministral-3b-2512': 'Ministral 3B',
       'mistralai/ministral-8b-2512': 'Ministral 8B', 'mistralai/mistral-small-3.2-24b-instruct': 'Mistral Small 3.2 24B', 'microsoft/phi-4': 'Phi-4 14B', 'qwen/qwen3.5-9b': 'Qwen 3.5 9B', 'openai/gpt-oss-20b': 'gpt-oss 20B'}
PR = C.defaultdict(lambda: C.Counter())
for t in csv.DictReader(open(os.path.join(P, 'revize-mac', 'texty.csv'))):
    if t['cas'] == '1' and t['stav'] == 'ok':
        a = PR[(IDS[t['model']], t['cond'])]; a['n'] += 1; a['flagged'] += int(t['nalez'])
        for x, y in (('sign', 'znameni'), ('ang', 'znam_uhly'), ('house', 'dum'), ('asp', 'aspekt')): a[x + '_n'] += int(t[y]); a[x + '_e'] += int(t[y + '_chyba'])
assert set(PR) == set(D), set(PR) ^ set(D)
for key, a in PR.items():
    if (int(D[key]['n']), int(D[key]['flagged'])) != (a['n'], a['flagged']): print('rozdíl proti data.csv:', key, D[key]['n'], D[key]['flagged'], '->', a['n'], a['flagged'])
    for x in ('n', 'flagged', 'sign_n', 'sign_e', 'ang_n', 'ang_e', 'house_n', 'house_e', 'asp_n', 'asp_e'): D[key][x] = str(a[x])
PROP = ['Claude Fable 5.2', 'GPT-6.1 Sol', 'GPT-6.2 Sol', 'GPT-6.1 Terra', 'Claude Opus 5.5', 'Claude Sonnet 5.5', 'GPT-6 Luna', 'GPT-5.6 Terra']
OPEN = sorted({r['model'] for r in R} - set(PROP), key=lambda m: (int(D[(m, 'P1')]['flagged'])/int(D[(m, 'P1')]['n']), m))
ORDER = PROP + OPEN
kn = lambda m, c: (int(D[(m, c)]['flagged']), int(D[(m, c)]['n']))
o = ['# Result tables (revised manuscript)', '',
     'All figures are recomputed from `grafy/data.csv` and the manual-review records in `kontrola/` by `revize/tables.py`.',
     'Paired, birth-clustered comparisons between conditions (exact McNemar, cluster bootstrap), completion counts for all 11,640 requests, word lengths and token usage are computed from the per-reading results and are in `../revize-mac/tabulky.md` (Tables 1, 3, 4a–4d, 7, 8); those paired results supersede the unpaired checks in Tables 1b–1e below, which are kept because they can be reproduced from the aggregated file alone.',
     'Cells give k/n (per cent; Wilson 95 % interval). Intervals treat readings as independent; readings are in fact clustered within 28 births (three repetitions each), so the true uncertainty is somewhat larger.', '',
     '## Table 1. Automatic detector, all 22 models: known-time readings with at least one flagged claim', '',
     'Flags are detector output, not verified errors. Empty cells indicate that the condition was not run or yielded no completed known-time reading. Proprietary models are listed first, followed by open-weight models ordered by their P1 rate.', '',
     '| Model | P0 | P1 | P2 | P3 | P4 |', '|---|---|---|---|---|---|']
stats = []
for m in ORDER:
    cells = []
    for c in CONDS:
        if (m, c) in D:
            k, n = kn(m, c); lo, hi = wilson(k, n); cells.append(pct(k, n))
            r = D[(m, c)]; E = sum(int(r[x]) for x in ('sign_e','ang_e','house_e','asp_e')); N = sum(int(r[x]) for x in ('sign_n','ang_n','house_n','asp_n'))
            stats.append(dict(model=m, cond=c, group='proprietary' if m in PROP else 'open', k=k, n=n, p=k/n, lo=lo, hi=hi, claims_flagged=E, claims=N, claims_per_reading=N/n, usd_per_1000=r['usd_per_1000']))
        else: cells.append('')
    o.append('| ' + m + ' | ' + ' | '.join(cells) + ' |')
o += ['', 'Note. DeepSeek V4.1 Flash completed 6 of 120 P0 readings (none with a known time) and LFM3 1.7B completed no P2 reading; Phi-4 14B could not accommodate the P4 input. Cells with n below 84 lost readings to truncation (Fable P0 82; LFM3 40–58; Granite P2 23; Qwen P4 83).', '']
w = csv.DictWriter(open(os.path.join(H, 'tables-stats.csv'), 'w'), list(stats[0])); w.writeheader(); w.writerows(stats)

o += ['## Table 1b. Change from P0 to P1 (automatic detector)', '',
      'Difference in percentage points with Newcombe 95 % interval; relative reduction; Fisher exact test on the unpaired 2 × 2 counts, Holm-adjusted over the 21 models. The test ignores both the pairing by birth and the clustering of repetitions and is reported as a descriptive check only.', '',
      '| Model | P0 | P1 | Difference, pp (95 % CI) | Relative reduction | p (Holm) |', '|---|---|---|---|---|---|']
rows = []
for m in ORDER:
    if (m, 'P0') in D and (m, 'P1') in D:
        (k0, n0), (k1, n1) = kn(m, 'P0'), kn(m, 'P1'); rows.append((m, k0, n0, k1, n1, fisher_exact([[k0, n0-k0], [k1, n1-k1]])[1]))
adj = holm([r[5] for r in rows])
for (m, k0, n0, k1, n1, p), a in zip(rows, adj):
    d, lo, hi = newcombe(k0, n0, k1, n1); rel = f"{100*(1-(k1/n1)/(k0/n0)):.0f} %" if k0/n0 >= 0.05 else 'n/a (P0 below 5 %)'
    o.append(f"| {m} | {k0}/{n0} | {k1}/{n1} | {100*d:+.1f} ({100*lo:+.1f} to {100*hi:+.1f}) | {rel} | {fp(a)} |")
for a, b, title in (('P1', 'P2', '## Table 1c. Change from P1 to P2 (row identifiers to cite)'), ('P1', 'P3', '## Table 1d. Change from P1 to P3 (richer engine data)'), ('P3', 'P4', '## Table 1e. Change from P3 to P4 (proprietary glossary and rules; supplementary)')):
    o += ['', title, '', f'| Model | {a} | {b} | Difference, pp (95 % CI) | p (Fisher, Holm) |', '|---|---|---|---|---|']; rows = []
    for m in ORDER:
        if (m, a) in D and (m, b) in D:
            (k0, n0), (k1, n1) = kn(m, a), kn(m, b); rows.append((m, k0, n0, k1, n1, fisher_exact([[k0, n0-k0], [k1, n1-k1]])[1]))
    adj = holm([r[5] for r in rows]); lower = higher = same = 0
    for (m, k0, n0, k1, n1, p), ad in zip(rows, adj):
        d, lo, hi = newcombe(k0, n0, k1, n1); lower += d < 0; higher += d > 0; same += d == 0
        o.append(f"| {m} | {k0}/{n0} | {k1}/{n1} | {100*d:+.1f} ({100*lo:+.1f} to {100*hi:+.1f}) | {fp(ad)} |")
    o.append(''); o.append(f"Direction: lower in {b} for {lower} models, higher for {higher}, equal for {same}; interval excludes zero for {sum(1 for (m,k0,n0,k1,n1,p) in rows if newcombe(k0,n0,k1,n1)[1] > 0 or newcombe(k0,n0,k1,n1)[2] < 0)} of {len(rows)}; Holm-adjusted p below 0.05 for {sum(x < 0.05 for x in adj)}.")

# Tabulka 2: ručně ověřené modely
NAME = {'claude-fable-5-2':'Claude Fable 5.2','claude-opus-5-5':'Claude Opus 5.5','claude-sonnet-5-5':'Claude Sonnet 5.5','gpt-6.1-sol':'GPT-6.1 Sol','gpt-6.2-sol':'GPT-6.2 Sol','gpt-6.1-terra':'GPT-6.1 Terra','gpt-5.6-terra':'GPT-5.6 Terra','gpt-6-luna':'GPT-6 Luna','google/gemma-4-31b-it':'Gemma 4 31B','google/gemma-4-26b-a4b-it':'Gemma 4 26B','deepseek/deepseek-v4.1-flash':'DeepSeek V4.1 Flash'}
M = json.load(open(os.path.join(P, 'kontrola', 'velke-metriky.json')))
o += ['', '## Table 2. Manually verified models (11 models, conditions P1–P4): known-time readings after manual review of every flag', '',
      'Every one of the 94 detector flags for these models was checked against the chart table and classified (Table 3). "Automatic flag" repeats the corresponding values from Table 1. "Basic error" = a sign, house or aspect type explicitly given to the wrong body, or an aspect absent from the table. "Basic or minor" adds loose wording such as one sign given for a conjunction that straddles a sign boundary. Errors outside the detector\'s scope (derived claims) are not counted here. This table counts known-time readings; Table 3 counts individual flags, including those in readings for births without a known time, so a model can have a basic error in Table 3 and none here (three of the six basic errors in Set 2, among them the one for Claude Opus 5.5, are in unknown-time readings). A count of 0/84 has a Wilson upper bound of 4.4 % and is not evidence of a zero error rate.', '',
      '| Model | Cond. | Automatic flag | Basic error confirmed from a detector flag | Basic or minor |', '|---|---|---|---|---|']
man = []
for m, c, n, b, s in M:
    k, na = kn(NAME[m], c); o.append(f"| {NAME[m]} | {c} | {pct(k, na)} | {pct(b, n)} | {pct(s, n)} |"); man.append(dict(model=NAME[m], cond=c, n=n, auto=k, basic=b, strict=s))
w = csv.DictWriter(open(os.path.join(H, 'tables-manual.csv'), 'w'), list(man[0])); w.writeheader(); w.writerows(man)
tb = sum(x['basic'] for x in man); tn = sum(x['n'] for x in man); ts = sum(x['strict'] for x in man)
o += ['', f"Pooled over the 32 cells: basic error in {pct(tb, tn)} readings; basic or minor in {pct(ts, tn)}. Pooling mixes models and conditions and is provided only to indicate the overall scale."]

# Tabulka 3: ruční klasifikace nálezů
def cat1(p):
    p = p.lower()
    return 'basic' if p.startswith('skutecna') else 'minor' if p.startswith('drobna') else 'false' if p.startswith('artefakt') else 'ambiguous'
S1 = json.load(open(os.path.join(P, 'kontrola', 'vzorek-nalezu.json')))
a = C.Counter(cat1(x['posudek']) for x in S1 if x['cond'] == 'P0'); b = C.Counter(cat1(x['posudek']) for x in S1 if x['cond'] != 'P0')
S2 = json.load(open(os.path.join(P, 'kontrola', 'velke-nalezy.json'))); MAP = {'zakladni_chyba': 'basic', 'drobna': 'minor', 'odvozena_chyba': 'derived', 'artefakt': 'false', 'duplicita': 'dup'}
c2 = C.Counter(MAP[x['posudek']] for x in S2)
S3 = json.load(open(os.path.join(P, 'kontrola', 'vzorek-30-posudek.json'))); M3 = {'bez_chyby': 'clean', 'drobna': 'minor', 'odvozena_chyba': 'derived', 'odvozena_nepresna': 'derived', 'nejednoznacne': 'ambiguous'}
c3 = C.Counter(M3[x['kat']] for x in S3)
cats = [('basic', 'Basic factual error'), ('minor', 'Minor imprecision'), ('derived', 'Derived error (outside detector scope)'), ('false', 'Detector false positive'), ('ambiguous', 'Ambiguous'), ('dup', 'Duplicate flag')]
o += ['', '## Table 3. Manual classification of detector flags (claim level)', '',
      'Set 1 is a random sample from all 22 models (population: 9,072 flags in P0 and 2,172 in P1–P4, counted over all readings including unknown-time ones); its P1–P4 half is dominated by small open-weight models. Set 2 is the complete set of P1–P4 flags for the 11 models in Table 2. Two flags occur in both sets. Precision figures apply only to the set from which they were obtained and must not be transferred between sets.', '',
      '| Category | Set 1, P0 (random 50) | Set 1, P1–P4 (random 50) | Set 2, P1–P4 (all 94) |', '|---|---|---|---|']
for k, lab in cats: o.append(f"| {lab} | {a[k]} | {b[k]} | {c2[k]} |")
u2 = 94 - c2['dup']
o += [f"| **Share of flags classified as basic errors** | {pct(a['basic'], 50)} | {pct(b['basic'], 50)} | {pct(c2['basic'], u2)} of {u2} unique flags |",
      f"| **Share of flags classified as basic errors or minor imprecisions** | {pct(a['basic']+a['minor'], 50)} | {pct(b['basic']+b['minor'], 50)} | {pct(c2['basic']+c2['minor'], u2)} of {u2} unique flags |", '',
      '### Set 2 by model', '', '| Model | Flags | Basic | Minor | Derived | False positive | Duplicate |', '|---|---|---|---|---|---|---|']
bm = C.defaultdict(C.Counter)
for x in S2: bm[NAME[x['model']]][MAP[x['posudek']]] += 1
for m in ORDER:
    if m in bm: v = bm[m]; o.append(f"| {m} | {sum(v.values())} | {v['basic']} | {v['minor']} | {v['derived']} | {v['false']} | {v['dup']} |")
pc = C.Counter((('P3/P4' if x['cond'] in ('P3', 'P4') else 'P1/P2'), M3[x['kat']]) for x in S3); nc = C.Counter('P3/P4' if x['cond'] in ('P3', 'P4') else 'P1/P2' for x in S3)
o += ['', '### Unflagged readings read in full (30 random known-time readings by the 11 models, 21 distinct births)', '',
      '| Finding | P1/P2 (n = %d) | P3/P4 (n = %d) | All |' % (nc['P1/P2'], nc['P3/P4']), '|---|---|---|---|']
for k, lab in (('clean', 'No error found'), ('minor', 'Minor imprecision'), ('ambiguous', 'Ambiguous'), ('derived', 'Derived error (outside detector scope)')):
    o.append(f"| {lab} | {pc[('P1/P2', k)]} | {pc[('P3/P4', k)]} | {c3[k]} |")
o += ['| Basic error missed by the detector | 0 | 0 | 0 |', '',
      f"Finding no missed basic errors in 30 readings gives a Wilson upper bound of {100*wilson(0,30)[1]:.1f} % for the share of unflagged readings that contain one. This sample is not a sensitivity estimate: it was drawn from unflagged readings only, and derived claims are outside the detector's scope by design."]
open(os.path.join(H, 'tables.md'), 'w').write('\n'.join(o) + '\n'); print('\n'.join(o[o.index('## Table 1b. Change from P0 to P1 (automatic detector)'):]))
