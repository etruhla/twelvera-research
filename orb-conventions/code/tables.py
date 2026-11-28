"""Vyrobí tables.md pro rukopis studie B z výstupních CSV o složku výš a zkontroluje čísla, která
jsou v textu rukopisu opsaná ručně. Spuštění: python3 tables.py"""
import csv, json, math, os
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(H, '..')
rows = lambda f: list(csv.DictReader(open(os.path.join(P, f), encoding='utf-8')))
N = 20000
NAME = {'L': 'Moiety orbs (L)', 'F2': 'Uniform 2° (F2)', 'F4': 'Uniform 4° (F4)', 'F6': 'Uniform 6° (F6)', 'F8': 'Uniform 8° (F8)', 'F10': 'Uniform 10° (F10)',
        'AD': 'By aspect (AD)', 'AD+L': 'By aspect with luminaries (AD+L)', 'FAS': 'Faculty of Astrological Studies, as reported (FAS)'}
RULE = {'L': 'Sum of the moieties of the two points, at most 6° outside the traditional seven', 'F2': '2° for every pair and aspect', 'F4': '4°', 'F6': '6°', 'F8': '8°', 'F10': '10°',
        'AD': 'Conjunction and opposition 8°, square and trine 7°, sextile 5°', 'AD+L': 'As AD, plus 2° with the Sun or Moon', 'FAS': 'Conjunction, square, trine and opposition 8°, sextile 4°, plus 2° with the Sun or Moon'}
ORDER = ['L', 'F2', 'F4', 'F6', 'F8', 'F10', 'AD', 'AD+L', 'FAS']
cnt = {(x['subset'], x['convention']): x for x in rows('pocty_aspektu.csv')}
sh = {}
for x in rows('matice_shody.csv'):
    sh[x['subset'], x['convention_a'], x['convention_b']] = sh[x['subset'], x['convention_b'], x['convention_a']] = x
top = {}
for x in rows('top_aspekty.csv'):
    top[x['subset'], x['convention_a'], x['convention_b']] = top[x['subset'], x['convention_b'], x['convention_a']] = x
mod = {}
for x in rows('modely_sily.csv'):
    mod[x['subset'], x['convention_a'], x['convention_b'], x['model']] = mod[x['subset'], x['convention_b'], x['convention_a'], x['model']] = x
ci = lambda x: (float(x['mean_jaccard']) - 1.96 * float(x['sd_jaccard']) / math.sqrt(N), float(x['mean_jaccard']) + 1.96 * float(x['sd_jaccard']) / math.sqrt(N))
out = []
# Tabulka 1
t = ['| Convention | Orb | Ten bodies, 45 pairs: mean (SD) | With the angles, 65 pairs: mean (SD) |', '| --- | --- | ---: | ---: |']
for c in ORDER:
    a, b = cnt['no_axes', c], cnt['with_axes', c]
    t.append(f"| {NAME[c]} | {RULE[c]} | {float(a['mean_aspects']):.2f} ({float(a['sd']):.2f}) | {float(b['mean_aspects']):.2f} ({float(b['sd']):.2f}) |")
out.append(('Table 1. The nine orb conventions and the number of major aspects per chart', 'N = 20,000 synthetic births. Moieties: Sun 8.5°, Moon 6.25°, Mercury 3.5°, Venus 4°, Mars 3.75°, Jupiter 6°, Saturn 5°, Uranus, Neptune and Pluto 2.5°, Ascendant and Midheaven 5°.', t))
# Tabulka 2
KEY = [('L', 'F8'), ('L', 'F6'), ('L', 'F10'), ('L', 'AD'), ('L', 'AD+L'), ('L', 'FAS'), ('F8', 'F6'), ('F8', 'FAS'), ('AD', 'AD+L'), ('AD+L', 'FAS')]
SHORT = {'L': 'Moiety', 'F6': 'uniform 6°', 'F8': 'uniform 8°', 'F10': 'uniform 10°', 'AD': 'by aspect', 'AD+L': 'by aspect with luminaries', 'FAS': 'FAS'}
lab = lambda a, b: (SHORT[a][0].upper() + SHORT[a][1:]) + ' and ' + SHORT[b]
t = ['| Conventions | Ten bodies: mean Jaccard (95% interval) | Ten bodies: identical lists (%) | With the angles: mean Jaccard (95% interval) | With the angles: identical lists (%) |', '| --- | ---: | ---: | ---: | ---: |']
for a, b in KEY:
    c = []
    for s in ('no_axes', 'with_axes'):
        x = sh[s, a, b]; lo, hi = ci(x)
        c += [f"{float(x['mean_jaccard']):.3f} ({lo:.3f}–{hi:.3f})", f"{float(x['pct_identical_sets']):.2f}"]
    t.append(f'| {lab(a, b)} | ' + ' | '.join(c) + ' |')
out.append(('Table 2. Agreement between the aspect lists of two conventions', 'Mean over 20,000 charts of the Jaccard index between the two lists of major aspects, and the share of charts in which the lists are identical. FAS = recommendation of the Faculty of Astrological Studies as reported by Tarvainen (2020).', t))
# Tabulka 3
t = ['| Conventions | Ten bodies: same tightest aspect, % (95% interval) | Ten bodies: mean overlap of the first three | Ten bodies: same first three (%) | With the angles: same tightest aspect, % (95% interval) |', '| --- | ---: | ---: | ---: | ---: |']
for a, b, l in [('L', 'F8', 'Moiety and any uniform orb'), ('L', 'AD', None), ('L', 'AD+L', None), ('L', 'FAS', None), ('F8', 'AD', 'Any uniform orb and by aspect'), ('F8', 'AD+L', 'Any uniform orb and by aspect with luminaries'), ('F8', 'FAS', 'Any uniform orb and FAS'), ('F8', 'F6', 'Two uniform orbs')]:
    x, y = top['no_axes', a, b], top['with_axes', a, b]
    t.append(f"| {l or lab(a, b)} | {float(x['pct_same_top1']):.1f} ({float(x['ci95_low']):.1f}–{float(x['ci95_high']):.1f}) | {float(x['mean_top3_overlap']):.2f} | {float(x['pct_identical_top3_set']):.1f} | {float(y['pct_same_top1']):.1f} ({float(y['ci95_low']):.1f}–{float(y['ci95_high']):.1f}) |")
out.append(('Table 3. Stability of the tightest aspects between conventions', 'Aspects ranked within a chart by the deviation divided by the orb. Rows for "any uniform orb" hold for 4°, 6°, 8° and 10°, for which the ranking is the same. Wilson intervals; N = 20,000.', t))
# Tabulka 4
MOD = [('binary', 'Binary (aspect list)'), ('kernel_orb_scaled', 'Kernel scaled by the orb'), ('linear_orb_scaled', 'Linear, scaled by the orb'), ('gauss_sigma_half_orb', 'Gaussian, σ = orb/2'),
       ('kernel_fixed_w6', 'Kernel of fixed width 6°'), ('kernel_fixed_w8', 'Kernel of fixed width 8°'), ('kernel_fixed_w10', 'Kernel of fixed width 10°'), ('gauss_sigma_3_fixed', 'Gaussian, fixed σ = 3°')]
t = ['| Model of strength | Moiety and uniform 8°: weighted Jaccard (95% interval) | Moiety and uniform 8°: Spearman | Moiety and FAS: weighted Jaccard | Moiety and by aspect: weighted Jaccard | Uniform 8° and 6°: weighted Jaccard |', '| --- | ---: | ---: | ---: | ---: | ---: |']
for k, l in MOD:
    x = mod['no_axes', 'L', 'F8', k]
    t.append(f"| {l} | {float(x['mean_weighted_jaccard']):.3f} ({float(x['ci95_low']):.3f}–{float(x['ci95_high']):.3f}) | {float(x['mean_spearman']):.2f} | " + ' | '.join(f"{float(mod['no_axes', a, b, k]['mean_weighted_jaccard']):.3f}" for a, b in (('L', 'FAS'), ('L', 'AD'), ('F8', 'F6'))) + ' |')
out.append(('Table 4. Agreement between conventions under binary and continuous models of strength, ten bodies', 'Weighted Jaccard index: sum over the 45 pairs of the smaller strength divided by the sum of the larger, mean over 20,000 charts. Spearman: rank correlation of the two vectors of strengths within a chart, mean over charts.', t))
# Tabulka 5
D5 = json.load(open(os.path.join(P, 'd5_souhrn.json'))); M5 = D5['models']
t = ['| Model of strength | Intervals with a change above 0.5 per chart in the year, hourly step: mean (range) | Intervals with a change above 0.5 in 50 charts, 10-minute step | Largest change, hourly step | Largest change, 10-minute step | Ratio |', '| --- | ---: | ---: | ---: | ---: | ---: |']
for k, l in [('binary', 'Binary (count of aspects in orb)'), ('kernel_orb_scaled', 'Kernel scaled by the orb'), ('linear_orb_scaled', 'Linear, scaled by the orb'), ('gauss_sigma_half_orb_cut', 'Gaussian, σ = orb/2, cut at the orb'), ('kernel_fixed_w6_cut', 'Kernel of fixed width 6°, cut at the orb')]:
    x = M5[k]; lo, hi = x['jumps_gt_0.5_1h_per_chart_min_max']
    t.append(f"| {l} | {x['jumps_gt_0.5_1h_per_chart_year_mean']:,.0f} ({lo:,}–{hi:,}) | {x['jumps_gt_0.5_10m_total']:,} | {x['max_abs_dS_1h']:.2f} | {x['max_abs_dS_10m']:.2f} | {x['ratio_max_dS_1h_over_10m']:.2f} |")
out.append(('Table 5. Changes of the total transit strength of a chart between neighbouring samples, 2027', 'Fifty charts, 120 pairs per chart, transit orb 3° (sextile 2°). A change is the absolute difference of the total strength between two neighbouring samples. Ratio = largest change at the hourly step divided by the largest change at the 10-minute step. A ratio near 6 is expected of a function with a bounded derivative; for a function with isolated jumps the largest sampled change approaches the largest jump as the step shortens. Counts are counts of intervals between neighbouring samples in which the total changed by more than 0.5.', t))
# Doplňkové tabulky
S = []
t = ['| Conventions | Ten bodies: mean Jaccard | Ten bodies: identical lists (%) | With the angles: mean Jaccard | With the angles: identical lists (%) | Ten bodies: same tightest aspect (%) |', '| --- | ---: | ---: | ---: | ---: | ---: |']
for i, a in enumerate(ORDER):
    for b in ORDER[i + 1:]:
        x, y = sh['no_axes', a, b], sh['with_axes', a, b]
        t.append(f"| {a} and {b} | {float(x['mean_jaccard']):.4f} | {float(x['pct_identical_sets']):.2f} | {float(y['mean_jaccard']):.4f} | {float(y['pct_identical_sets']):.2f} | {float(top['no_axes', a, b]['pct_same_top1']):.2f} |")
out_s1 = ('Table S1. Agreement for all 36 pairs of the nine conventions', 'Abbreviations as in Table 1. The tightest aspect is compared in charts where both conventions give at least one aspect.', t)
S.append(out_s1)
sw = rows('sweep_shoda.csv'); swd = {(x['subset'], float(x['orb_low_deg']), float(x['orb_high_deg'])): x for x in sw}
t = ['| Smaller orb (degrees) | Larger orb (degrees) | Difference (degrees) | Ten bodies: mean Jaccard | Ten bodies: identical lists (%) | With the angles: mean Jaccard | With the angles: identical lists (%) |', '| ---: | ---: | ---: | ---: | ---: | ---: | ---: |']
for d in (1, 2, 4):
    for lo in range(1, 12):
        if lo + d <= 12:
            x, y = swd['no_axes', lo, lo + d], swd['with_axes', lo, lo + d]
            t.append(f"| {lo} | {lo + d} | {d} | {float(x['mean_jaccard']):.3f} | {float(x['pct_identical_sets']):.2f} | {float(y['mean_jaccard']):.3f} | {float(y['pct_identical_sets']):.2f} |")
S.append(('Table S2. Agreement between two uniform orbs that differ by 1°, 2° and 4°', 'Whole-degree orbs from the comparison of 253 pairs of uniform orbs between 1° and 12°.', t))
GR = {'fast-fast': 'Fast with fast', 'fast-slow': 'Fast with slow', 'slow-slow': 'Slow with slow', 'axis': 'Body with an angle', 'luminary (body-body)': 'With the Sun or Moon', 'non-luminary (body-body)': 'Without the Sun or Moon'}
rz = {(x['convention_a'], x['convention_b'], x['pair_group']): x for x in rows('rozpad_typ_dvojice.csv')}
t = ['| Conventions | Group of pairs | Pairs | Pooled Jaccard | Share of disagreements among the ten bodies (%) |', '| --- | --- | ---: | ---: | ---: |']
for a, b in (('L', 'F8'), ('L', 'F6'), ('FAS', 'L'), ('F8', 'F6')):
    for g in GR:
        x = rz[a, b, g]
        t.append(f"| {lab(*((b, a) if a == 'FAS' else (a, b)))} | {GR[g]} | {x['n_pairs']} | {float(x['pooled_jaccard']):.3f} | {x['pct_of_body_body_disagreements'] or '–'} |")
S.append(('Table S3. Where two conventions disagree, by group of pairs', 'Fast: Sun, Moon, Mercury, Venus, Mars. Slow: Jupiter to Pluto. The first three groups and the last two are two divisions of the same 45 pairs; a disagreement is an aspect present under one convention only. Under moiety orbs and under the uniform 6° every aspect to an angle has an orb of 6°, so these two agree fully on the angles.', t))
with open(os.path.join(H, 'tables.md'), 'w', encoding='utf-8') as fh:
    for title, note, t in out + S: fh.write(f'## {title}\n\n{note}\n\n' + '\n'.join(t) + '\n\n')

# Kontrola čísel opsaných v textu rukopisu
r = lambda v, d: round(float(v), d)
J = lambda s, a, b, d=3: r(sh[s, a, b]['mean_jaccard'], d); ID = lambda s, a, b: float(sh[s, a, b]['pct_identical_sets'])
assert [r(cnt['no_axes', c]['mean_aspects'], 1) for c in ('F2', 'F10', 'L', 'F8')] == [4.0, 19.7, 15.7, 15.8]
assert (J('no_axes', 'L', 'F8'), J('with_axes', 'L', 'F8'), ID('no_axes', 'L', 'F8'), ID('with_axes', 'L', 'F8')) == (0.742, 0.745, 0.88, 0.19)
assert tuple(round(v, 3) for v in ci(sh['no_axes', 'L', 'F8']) + ci(sh['with_axes', 'L', 'F8'])) == (0.741, 0.744, 0.744, 0.746), [ci(sh['no_axes', 'L', 'F8']), ci(sh['with_axes', 'L', 'F8'])]
assert (J('no_axes', 'L', 'FAS'), J('no_axes', 'L', 'AD'), J('no_axes', 'L', 'F6'), J('no_axes', 'AD', 'AD+L'), J('no_axes', 'AD+L', 'FAS')) == (0.729, 0.721, 0.737, 0.904, 0.907)
assert round(ID('no_axes', 'AD', 'AD+L')) == 23
# sdílené aspekty na horoskop: průnik = J·(|A|+|B|)/(1+J) je jen přibližný odhad z průměrů
jj = float(sh['no_axes', 'L', 'F8']['mean_jaccard']); tot = float(cnt['no_axes', 'L']['mean_aspects']) + float(cnt['no_axes', 'F8']['mean_aspects'])
assert 13 < jj * tot / (1 + jj) < 14 and 4 < tot - 2 * jj * tot / (1 + jj) < 5
sj = lambda s, lo, hi: r(swd[s, lo, hi]['mean_jaccard'], 2)
assert [sj('with_axes', a, a + 1) for a in (2, 4, 6, 8)] == [0.67, 0.80, 0.86, 0.89]
for s, d, lo, hi in (('no_axes', 1, 13, 15), ('with_axes', 1, 5.5, 6.5), ('no_axes', 2, 1.8, 2.4), ('with_axes', 2, 0.25, 0.65)):
    v = [float(swd[s, a, a + d]['pct_identical_sets']) for a in range(1, 12 - d + 1)]
    assert lo <= min(v) and max(v) <= hi, (s, d, min(v), max(v))
lum = lambda a, b: (r(rz[a, b, 'luminary (body-body)']['pct_of_body_body_disagreements'], 0), r(rz[a, b, 'luminary (body-body)']['pooled_jaccard'], 2), r(rz[a, b, 'non-luminary (body-body)']['pooled_jaccard'], 2))
assert lum('L', 'F8') == (50, 0.69, 0.78) and lum('L', 'F6')[0] == 65 and lum('F8', 'F6')[0] == 36
T1 = lambda s, a, b: r(top[s, a, b]['pct_same_top1'], 1)
assert (T1('no_axes', 'L', 'F8'), T1('with_axes', 'L', 'F8'), r(top['no_axes', 'L', 'F8']['mean_top3_overlap'], 2)) == (82.2, 85.0, 0.83)
assert (r(top['no_axes', 'L', 'F8']['ci95_low'], 1), r(top['no_axes', 'L', 'F8']['ci95_high'], 1)) == (81.7, 82.7)
assert all(80 <= T1('no_axes', 'L', b) <= 83.2 for b in ('AD', 'AD+L', 'FAS')) and T1('no_axes', 'F8', 'F6') == 100.0
assert int(top['no_axes', 'F6', 'F4']['n_charts_top1']) == N   # nejtěsnější aspekt leží do 4°, tedy i do 6°
W = lambda a, b, k, d=3: r(mod['no_axes', a, b, k]['mean_weighted_jaccard'], d)
assert [W('L', 'F8', k) for k in ('binary', 'kernel_orb_scaled', 'linear_orb_scaled', 'gauss_sigma_half_orb', 'kernel_fixed_w6', 'kernel_fixed_w8', 'kernel_fixed_w10')] == [0.742, 0.734, 0.734, 0.735, 0.999, 0.975, 0.927]
assert W('F8', 'F6', 'kernel_fixed_w6') == 1.0
hyp = json.load(open(os.path.join(P, 'hypotezy_d4.json')))['H3_no_axes_L_vs_F8_kernel_orb_scaled']
assert (round(hyp['diff_vs_binary'], 3), round(hyp['ci95'][0], 3), round(hyp['ci95'][1], 3)) == (-0.009, -0.010, -0.007)
# H3a pro každou zkoumanou dvojici konvencí, s osami i bez: škálované jádro shodu nezlepší
pairs = {(x['subset'], x['convention_a'], x['convention_b']) for x in rows('modely_sily.csv')}
assert all(float(mod[s, a, b, 'kernel_orb_scaled']['mean_weighted_jaccard']) < float(mod[s, a, b, 'binary']['mean_weighted_jaccard']) for s, a, b in pairs), 'H3a'
assert [r(mod['no_axes', 'L', 'F8', k]['mean_spearman'], 2) for k in ('binary', 'kernel_orb_scaled', 'linear_orb_scaled', 'gauss_sigma_half_orb')] == [0.77, 0.86, 0.86, 0.86]
b, k = M5['binary'], M5['kernel_orb_scaled']
assert (round(b['jumps_gt_0.5_1h_per_chart_year_mean']), b['jumps_gt_0.5_1h_per_chart_min_max'], b['jumps_gt_0.5_10m_total'], b['max_abs_dS_1h'], b['max_abs_dS_10m']) == (2597, [2326, 2772], 161337, 6, 3)
assert [b['jump_size_counts_1h'][x] for x in '123'] == [118113, 10961, 693] and max(map(int, b['jump_size_counts_1h'])) == 6
assert (k['jumps_gt_0.5_10m_total'], round(k['max_abs_dS_10m'], 2), round(k['ratio_max_dS_1h_over_10m'], 2), round(k['jumps_gt_0.5_1h_per_chart_year_mean']), k['without_transiting_moon_jumps_gt_0.5_1h_total'], round(k['without_transiting_moon_max_abs_dS_1h'], 2)) == (0, 0.26, 5.80, 618, 0, 0.32)
assert (round(M5['linear_orb_scaled']['ratio_max_dS_1h_over_10m'], 2), round(M5['gauss_sigma_half_orb_cut']['ratio_max_dS_1h_over_10m'], 1), round(M5['kernel_fixed_w6_cut']['jumps_gt_0.5_1h_per_chart_year_mean'])) == (5.70, 2.4, 2374)
se, fe = D5['station_events'], D5['figure_event']
assert (len(D5['stations_2027']), se['pairs_in_orb_at_station'], se['near_miss_min'], se['near_miss_min_without_exact_60d'], round(se['kernel_value_at_station_near_miss_noexact_mean'], 2)) == (17, 1251, 622, 380, 0.49)
assert (fe['transit_body'], fe['natal_point'], fe['aspect'], fe['station_utc'][:10], round(fe['d_at_station_deg'], 2), round(fe['kernel_value_at_station'], 2)) == ('JUPITER', 'ASC', 'SQUARE', '2027-04-13', 1.17, 0.72)
assert round((1 - (4 / 8) ** 2) ** 2, 2) == 0.56 and round((1 - (4 / 6) ** 2) ** 2, 2) == 0.31 and round((1 - (3 / 6) ** 2) ** 2, 2) == 0.56
print('tables.md', len(out), '+', len(S), 'tabulek; kontroly prošly')
# prázdné seznamy: jen pod jednotným orbem 2°; do srovnání nejtěsnějšího aspektu vstupují horoskopy s aspektem v obou konvencích
assert N - int(top['no_axes', 'L', 'F2']['n_charts_top1']) == 171 and int(cnt['no_axes', 'F4']['min']) >= 1 and int(cnt['no_axes', 'L']['min']) >= 3
assert all(int(x['n_charts_spearman_defined']) == N for x in rows('modely_sily.csv')), 'Spearman'
assert all(int(cnt[s, c]['min']) >= 1 for s in ('no_axes', 'with_axes') for c in ORDER if c != 'F2')
print('kontrola prázdných seznamů prošla')
v = [J('no_axes', 'L', b, 2) for b in ('F6', 'F8', 'F10', 'AD', 'AD+L', 'FAS')]
assert (min(v), max(v)) == (0.71, 0.76) and round(max(float(x['pct_identical_sets']) for x in sh.values())) == 23
