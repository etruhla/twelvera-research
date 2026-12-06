"""Grafický abstrakt v2: stejné rozvržení jako v1 (čtyři sloupce), čísla z tables-stats-v2.csv a TEXT níže."""
import csv, os, json, sys
import matplotlib; matplotlib.use('Agg'); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); OUT = os.path.join(H, 'figures-v2')
T = json.load(open(os.path.join(H, 'ga-text.json')))
S = list(csv.DictReader(open(os.path.join(H, 'tables-stats-v2.csv'))))
INK, INK2, GRID, BLUE, GREY = '#0b0b0b', '#555555', '#dcdcd4', '#257de0', '#b9b9b0'
plt.rcParams.update({'font.family': 'DejaVu Sans'})
fig = plt.figure(figsize=(10.6, 5.65)); ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 1060); ax.set_ylim(565, 0); ax.axis('off')
ax.text(32, 38, T['title'], fontsize=18.5, fontweight='bold', color=INK, va='center')
ax.text(32, 75, T['subtitle'], fontsize=11, color=INK2, va='center')
cols = [32, 282, 537, 800]
for x in (264, 520, 782): ax.plot([x, x], [118, 487], color=GRID, lw=1.2)
for i, (x, h) in enumerate(zip(cols, T['heads'])):
    ax.text(x, 131, f'{i+1}', fontsize=12.8, fontweight='bold', va='center'); ax.text(x + 30, 131, h, fontsize=12.8, fontweight='bold', va='center')
ax.text(32, 160, T['c1'], fontsize=9.8, color=INK2, va='top', linespacing=1.45)
for y, col, hd, tx in ((275, GREY, 'Birth data only', 'Date, time and place.\nThe model works out the chart.'), (377, BLUE, 'Birth data and chart table', 'Positions, houses and aspects\ncomputed from an ephemeris.')):
    ax.plot([37, 37], [y - 2, y + 66], color=col, lw=3.5); ax.text(50, y + 8, hd, fontsize=10.8, fontweight='bold', va='center'); ax.text(50, y + 25, tx, fontsize=9.4, color=INK2, va='top', linespacing=1.45)
def dots(x0, cond, col, txt):
    ax.text(x0, 160, txt, fontsize=9.8, color=INK2, va='top', linespacing=1.45)
    vals = [100*float(s['p']) for s in S if s['cond'] == cond]
    base, w = 403, 200; ax.plot([x0 + 7, x0 + 7 + w + 6], [base, base], color='#c4c4bc', lw=1.2)
    bins = {}
    for v in sorted(vals):
        b = round(v/2.5); n = bins.get(b, 0); bins[b] = n + 1
        ax.plot(x0 + 12 + w*v/100, base - 6 - 9*n, 'o', color=col, ms=4.6, mec='none')
    for t, lab in zip((0, 25, 50, 75, 100), ('0%', '25%', '50%', '75%', '100%')): ax.text(x0 + 12 + w*t/100, base + 17, lab, fontsize=9.5, color=INK2, ha='center', va='center')
    ax.text(x0 + 12 + w/2, base + 42, 'Readings with a flagged claim\n(one dot per model)', fontsize=10, color=INK2, ha='center', va='top', linespacing=1.4)
dots(282, 'P0', GREY, T['c2']); dots(537, 'P1', BLUE, T['c3'])
for y, hd, tx in zip((155, 252, 369), ('Compute first', 'Verified errors were rare', 'Small models still slip'), T['c4']):
    ax.plot([804, 804], [y, y + 88], color=BLUE, lw=3.5); ax.text(817, y + 10, hd, fontsize=10.8, fontweight='bold', va='center'); ax.text(817, y + 27, tx, fontsize=9.4, color=INK2, va='top', linespacing=1.45)
ax.plot([32, 1032], [510, 510], color=GRID, lw=1.2)
ax.text(32, 529, 'A reading is only as sound as the chart it describes.', fontsize=12.5, fontweight='bold', va='center')
ax.text(32, 551, 'This study does not test the validity of astrology.', fontsize=10, color=INK2, va='center')
ax.text(1032, 529, T['cite1'], fontsize=9.4, color=INK2, va='center', ha='right'); ax.text(1032, 551, T['cite2'], fontsize=9.4, color=INK2, va='center', ha='right')
fig.savefig(os.path.join(OUT, 'graphical_abstract.png'), dpi=200); fig.savefig(os.path.join(OUT, 'graphical_abstract.svg')); print('ok')
