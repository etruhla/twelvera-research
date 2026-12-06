"""Doplňkové tabulky S1–S9 pro v2 (Markdown). S1–S4: řádky v1 (results/paired-comparisons.csv) + nové modely
spočtené stejně (páry, bootstrap po narozeních 4000×). S5, S6 z tables-stats-v2.csv a výkladů. S7: v1 + lokální
tokeny Prelude. S8: v1 + nová jazyková kontrola (jazyky-v2.csv). S9: cluster-tests-v2.csv (Holm přepočten)."""
import csv, os, json, random, collections as C, math
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, '..', 'repo', 'results')
NAME = json.load(open(os.path.join(H, 'nazvy.json'))); LONG = {}
exec(open(os.path.join(H, '..', 'repo', 'code', 'statistika_nazvy.py')).read(), LONG); LONGN = LONG['NAME']; LONGN['prelude-9b-base'] = 'Prelude 9B'
NEW = ['prelude-9b-base', 'gpt-6-luna']
rows = [r for r in csv.DictReader(open(os.path.join(R, 'readings.csv'))) if r['model'] in NEW]
for f in ('readings-prelude.csv', 'readings-luna.csv'):
    p = os.path.join(H, f)
    if os.path.exists(p): rows += list(csv.DictReader(open(p)))
for r in rows:
    for k in ('rep','cas','nalez','slov','zakazane'): r[k] = int(r[k])
def wilson(k, n, z=1.959964):
    p = k/n; d = 1 + z*z/n; c = (p + z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d; return max(0, c-h), min(1, c+h)
g = C.defaultdict(list)
for r in rows: g[r['model'], r['cond'], r['cas']].append(r)
def pairs(m, c1, c2):
    a = {(r['birth'], r['rep']): r for r in g[m, c1, 1] if r['stav'] == 'ok'}; b = {(r['birth'], r['rep']): r for r in g[m, c2, 1] if r['stav'] == 'ok'}
    return [(a[k], b[k]) for k in sorted(set(a) & set(b))]
random.seed(20261206)
def boot(P, nb=4000):
    births = sorted({x[0]['birth'] for x in P}); by = C.defaultdict(list)
    for x in P: by[x[0]['birth']].append(x)
    ds = []
    for _ in range(nb):
        s = [x for bb in (random.choice(births) for _ in births) for x in by[bb]]; ds.append(sum(y['nalez'] - x['nalez'] for x, y in s)/len(s))
    ds.sort(); return ds[int(.025*nb)], ds[int(.975*nb) - 1]
v1p = list(csv.DictReader(open(os.path.join(R, 'paired-comparisons.csv'))))
out = []
FAM = (('P0→P1', 'P0', 'P1', 'S1', 'P0 and P1 (known birth time)'), ('P1→P2', 'P1', 'P2', 'S2', 'P1 and P2'), ('P1→P3', 'P1', 'P3', 'S3', 'P1 and P3'), ('P3→P4', 'P3', 'P4', 'S4', 'P3 and P4'))
pct = lambda x: f'{100*float(x):.1f} %'
for fam, a, b, tid, title in FAM:
    out += [f'### Table {tid}. Paired comparison of {title}', '', 'Pairs = same birth and repetition index in both conditions. Difference in percentage points with 95 % interval from a cluster bootstrap over births (4000 resamples). Tests are in Table S9. Rows marked † are new in version 2.', '',
            '| Model | Pairs | Before | After | Difference (pp, 95 % CI) | Relative reduction | Discordant (only before / only after) |', '|---|---|---|---|---|---|---|']
    for r in v1p:
        if r['srovnani'] != fam: continue
        pass
        rel = 'n/i' if float(r['podil_pred']) < 0.05 else pct(float(r['relativni_snizeni'])/100)
        out.append(f"| {r['model']} | {r['paru']} | {pct(r['podil_pred'])} | {pct(r['podil_po'])} | {float(r['rozdil_pb']):+.1f} ({float(r['ci_pb_dolni']):+.1f} to {float(r['ci_pb_horni']):+.1f}) | {rel} | {r['jen_pred']} / {r['jen_po']} |")
    for m in NEW:
        if m == 'gpt-6-luna' and fam in ('P0→P1', 'P1→P2'): continue  # už ve v1
        P = pairs(m, a, b)
        if not P: continue
        bb = sum(x['nalez'] and not y['nalez'] for x, y in P); cc = sum((not x['nalez']) and y['nalez'] for x, y in P)
        p1 = sum(x['nalez'] for x, y in P)/len(P); p2 = sum(y['nalez'] for x, y in P)/len(P); lo, hi = boot(P)
        rel = 'n/i' if p1 < 0.05 else pct((p1 - p2)/p1)
        out.append(f"| {LONGN[m]} † | {len(P)} | {pct(p1)} | {pct(p2)} | {100*(p2-p1):+.1f} ({100*lo:+.1f} to {100*hi:+.1f}) | {rel} | {bb} / {cc} |")
    out.append('')
S = list(csv.DictReader(open(os.path.join(H, 'tables-stats-v2.csv'))))
models = list(dict.fromkeys(s['model'] for s in S)); D = {(s['model'], s['cond']): s for s in S}
out += ['### Table S5. Requested and completed readings per model and condition', '', 'All 40 births; 120 requests per model and condition (28 births with known time × 3, 12 without time × 3). Completed = generation finished with text (after the documented reruns). For Prelude 9B (base), completed = at least 150 words after trimming the output to its last complete sentence (Section 2.10). Prelude 9B was run with the long-context checkpoint (prelude-long) so that the P3 input fits; P4 was not run for Prelude 9B.', '',
        '| Model | Type | P0 | P1 | P2 | P3 | P4 |', '|---|---|---|---|---|---|---|']
for m in models:
    typ = D[(m, 'P1')]['group'].replace('open', 'open-weight')
    out.append(f"| {m} | {typ} | " + ' | '.join(f"{D[(m, c)]['completed']}/{D[(m, c)]['requested']}" if (m, c) in D else '–' for c in ('P0','P1','P2','P3','P4')) + ' |')
out += ['', '### Table S6. Reading length, checkable claims and claim-level flagged rate, P0 and P1', '', 'Claims = sign, Ascendant/Midheaven sign, house and aspect statements found by the extractor. Flags per 100 claims with 95 % Wilson interval (claims treated as independent; within-text clustering not modelled). Known-time readings.', '',
        '| Model | Words P0 | Words P1 | Claims/text P0 | Claims/text P1 | Flags/100 claims P0 | Flags/100 claims P1 |', '|---|---|---|---|---|---|---|']
def f100(s):
    k, n = int(s['claims_flagged']), int(s['claims']); lo, hi = wilson(k, n); return f"{100*k/n:.1f} ({100*lo:.1f}–{100*hi:.1f})"
for m in models:
    a, b = D.get((m, 'P0')), D.get((m, 'P1'))
    out.append(f"| {m} | {a['words'] if a else '–'} | {b['words']} | {float(a['claims_per_reading']):.1f} | {float(b['claims_per_reading']):.1f} | {f100(a)} | {f100(b)} |" if a else f"| {m} | – | {b['words']} | – | {float(b['claims_per_reading']):.1f} | – | {f100(b)} |")
# S7
tc = list(csv.DictReader(open(os.path.join(R, 'tokens-and-cost.csv'))))
pt = os.path.join(H, 'tokens-new.csv'); tc_new = list(csv.DictReader(open(pt))) if os.path.exists(pt) else []
out += ['', '### Table S7. Tokens and cost per model and condition', '', 'Means per request. Reasoning tokens are reported separately only where the API reports them (OpenAI and OpenRouter); Anthropic counts thinking in output tokens. Cost includes failed and repeated requests; closed models at list batch prices valid on 24–26 Nov 2026 (−50 %), cached input not discounted (upper bound); open-weight models at billed OpenRouter cost. Prelude 9B (base) ran locally; its cost is not comparable and is not given (n/a). Rows marked † are new in version 2.', '',
        '| Model | Condition | Requests (of which reruns) | Completed | Input | Cached | Output | Reasoning | Cost total (USD) | Cost per completed (USD) |', '|---|---|---|---|---|---|---|---|---|---|']
for r in tc + tc_new:
    if r['model'] == 'gpt-6-luna' and r['podminka'] in ('P3', 'P4') and r not in tc_new: continue
    mark = ' †' if r in tc_new else ''
    out.append(f"| {LONGN.get(r['model'], r['model'])}{mark} | {r['podminka']} | {r['pozadavku']} ({r['z_toho_opakovani']}) | {r['dokonceno']} | {r['input_prumer']} | {r['cached_prumer']} | {r['output_prumer']} | {r['reasoning_prumer']} | {r['usd_celkem']} | {r['usd_na_dokonceny']} |")
# S8
ml = list(csv.DictReader(open(os.path.join(R, 'multilingual-check.csv'))))
pj = os.path.join(H, 'jazyky-v2.csv'); ml_new = list(csv.DictReader(open(pj))) if os.path.exists(pj) else []
out += ['', '### Table S8. Multilingual check by language', '', '10 births with known time × 2 repetitions per language. Counted: sentences that mention a zodiac sign and carry at least one row citation; an inconsistency means the sign belongs to none of the cited rows. Sentences without a citation were not evaluated (count shown). This measures citation consistency, not overall factual accuracy. Rows marked † are new in version 2 and were computed with the same check (it reproduces every v1 row exactly).', '',
        '| Model | Language | Interpretations | Sentences checked | Inconsistent (95 % CI) | Uncited sentences with a sign | Citations | Citations to non-existent rows |', '|---|---|---|---|---|---|---|---|']
MLN = {'claude-sonnet-5-5':'Claude Sonnet 5.5','gpt-6.1-sol':'GPT-6.1 Sol','gpt-6.2-sol':'GPT-6.2 Sol','google__gemma-4-26b-a4b-it':'Gemma 4 26B','google__gemma-4-31b-it':'Gemma 4 31B','mistralai__mistral-small-3.2-24b-instruct':'Mistral Small 3.2 24B','prelude-9b-base':'Prelude 9B','gpt-6-luna':'GPT-6 Luna'}
for r in ml + ml_new:
    k, n = int(r['neodpovida_odkazu']), int(r['vet_se_znamenim_a_odkazem'])
    ci = f"{k}/{n} ({100*k/n:.1f} %; {100*wilson(k,n)[0]:.1f}–{100*wilson(k,n)[1]:.1f})" if n else f'0/0'
    out.append(f"| {MLN.get(r['model'], r['model'])}{' †' if r in ml_new else ''} | {r['jazyk']} | {r['vykladu']} | {n} | {ci} | {r['vet_se_znamenim_bez_odkazu']} | {r['odkazu']} | {r['odkaz_na_neexistujici_radek']} |")
# S9
T = list(csv.DictReader(open(os.path.join(H, 'cluster-tests-v2.csv'))))
fp = lambda p: '<0.001' if float(p) < 0.001 else f'{float(p):.3f}'
out += ['', '### Table S9. Birth-level exact permutation tests of the differences between conditions', '', 'Unit of analysis: the birth. For each birth the flagged readings in the second condition minus those in the first are summed over its completed pairs; under the null hypothesis the sign of each per-birth sum is arbitrary, and the two-sided p-value is computed exactly from all sign assignments. Holm adjustment across the models within each comparison (recomputed in version 2 with the added models).', '',
        '| Comparison | Model | Pairs | Births | Births with fewer flagged readings | Births with more | p | p (Holm) |', '|---|---|---|---|---|---|---|---|']
for t in T: out.append(f"| {t['comparison']} | {t['model']} | {t['pairs']} | {t['births']} | {t['births_lower']} | {t['births_higher']} | {fp(t['p'])} | {fp(t['p_holm'])} |")
open(os.path.join(H, 'supplementary-v2.md'), 'w').write('\n'.join(out) + '\n')
print('ok', len(out))
