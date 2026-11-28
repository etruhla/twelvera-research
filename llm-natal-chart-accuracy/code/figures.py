"""Grafy revidovaného rukopisu C. Čte tables-stats.csv a tables-manual.csv (vytváří je tables.py) a záznamy
kontroly; nic negeneruje ani nemění. Výstup: figures/figN-*.png (300 dpi) a .svg. Spuštění: python3 tables.py && python3 figures.py
Úsečky jsou Wilsonovy 95% intervaly; výklady berou jako nezávislé (viz poznámka u tabulek)."""
import csv, json, os, math, collections as C
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); P = os.path.dirname(H); OUT = os.path.join(H, 'figures'); os.makedirs(OUT, exist_ok=True)
INK, INK2, GRID = '#191919', '#666666', '#e6e6e6'
BLUE, ORANGE, AQUA, YELLOW, MAGENTA = '#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 8.5, 'axes.edgecolor': GRID, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.titlesize': 9.5, 'axes.titlecolor': INK, 'axes.titleweight': 'bold',
                     'legend.frameon': False, 'svg.fonttype': 'none', 'figure.facecolor': 'white', 'axes.facecolor': 'white'})
S = list(csv.DictReader(open(os.path.join(H, 'tables-stats.csv'))))
for r in S:
    for k in ('k', 'n', 'claims_flagged', 'claims'): r[k] = int(r[k])
    for k in ('p', 'lo', 'hi', 'claims_per_reading'): r[k] = float(r[k])
    r['usd'] = float(r['usd_per_1000']) if r['usd_per_1000'] else None
D = {(r['model'], r['cond']): r for r in S}
ORDER = list(dict.fromkeys(r['model'] for r in S)); PROP = [m for m in ORDER if D[(m, 'P1')]['group'] == 'proprietary']
def wilson(k, n, z=1.959964):
    p = k/n; d = 1 + z*z/n; c = (p + z*z/(2*n))/d; h = z*math.sqrt(p*(1-p)/n + z*z/(4*n*n))/d; return max(0, c-h), min(1, c+h)
def save(fig, name):
    fig.savefig(os.path.join(OUT, name + '.png'), dpi=300, bbox_inches='tight'); fig.savefig(os.path.join(OUT, name + '.svg'), bbox_inches='tight'); plt.close(fig)
def pt(ax, x, lo, hi, y, color, marker='o', label=None, ms=4.5):
    ax.plot([100*lo, 100*hi], [y, y], color=color, lw=1.2, solid_capstyle='round', zorder=2)
    ax.plot([100*x], [y], marker, color=color, ms=ms, mec='white', mew=0.8, zorder=3, label=label)
def yaxis(ax, models):
    ax.set_yticks(range(len(models))); ax.set_yticklabels(models); ax.set_ylim(len(models) - 0.5, -0.5); ax.tick_params(axis='y', length=0)
    ax.xaxis.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
    k = len(PROP) - 0.5
    if len(models) > len(PROP): ax.axhline(k, color=GRID, lw=0.8)

# Obr. 1: podíl výkladů s nálezem podle modelu a podmínky
LAB = {'P0': 'P0: birth data only', 'P1': 'P1: chart table', 'P2': 'P2: table with row ids', 'P3': 'P3: engine data', 'P4': 'P4: engine data + rules'}
fig, axs = plt.subplots(1, 5, figsize=(11, 5.6), sharey=True)
for ax, c in zip(axs, LAB):
    for i, m in enumerate(ORDER):
        if (m, c) in D: r = D[(m, c)]; pt(ax, r['p'], r['lo'], r['hi'], i, BLUE)
        else: ax.text(50, i, 'not run' if not (m.startswith('DeepSeek') and c == 'P0' or m.startswith('LFM3') and c == 'P2') else 'not completed', ha='center', va='center', color=INK2, fontsize=7, style='italic')
    yaxis(ax, ORDER); ax.set_xlim(-3, 103); ax.set_xticks([0, 50, 100]); ax.set_title(LAB[c], loc='left')
fig.supxlabel('Known-time readings with at least one automatically flagged claim (%), Wilson 95 % interval', fontsize=8.5, color=INK2)
fig.tight_layout(); save(fig, 'fig1-flagged-by-model-and-condition')

# Obr. 2: P0 proti P1
ms = [m for m in ORDER if (m, 'P0') in D]
fig, ax = plt.subplots(figsize=(6.4, 5.6))
for i, m in enumerate(ms):
    a, b = D[(m, 'P0')], D[(m, 'P1')]
    ax.plot([100*a['p'], 100*b['p']], [i, i], color=GRID, lw=2.2, zorder=1)
    pt(ax, a['p'], a['lo'], a['hi'], i - 0.12, ORANGE, 's', 'P0: birth data only' if i == 0 else None)
    pt(ax, b['p'], b['lo'], b['hi'], i + 0.12, BLUE, 'o', 'P1: computed chart table' if i == 0 else None)
yaxis(ax, ms); ax.set_xlim(-3, 103); ax.set_xlabel('Known-time readings with at least one automatically flagged claim (%)')
ax.legend(loc='lower right', fontsize=8, handletextpad=0.3); ax.set_title('Without and with a computed chart table', loc='left')
fig.tight_layout(); save(fig, 'fig2-p0-vs-p1')

# Obr. 3: automatický nález proti ruční kontrole (11 modelů)
Mn = list(csv.DictReader(open(os.path.join(H, 'tables-manual.csv')))); mm = list(dict.fromkeys(r['model'] for r in Mn)); mm = [m for m in ORDER if m in mm]
fig, axs = plt.subplots(1, 4, figsize=(10, 3.9), sharey=True)
for ax, c in zip(axs, ['P1', 'P2', 'P3', 'P4']):
    for r in Mn:
        if r['cond'] != c: continue
        i = mm.index(r['model']); n = int(r['n'])
        for off, key, col, mk, lab in ((-0.25, 'auto', INK2, 'D', 'Automatic flag'), (0, 'strict', ORANGE, 's', 'Basic error or minor imprecision (manual)'), (0.25, 'basic', BLUE, 'o', 'Basic error (manual)')):
            k = int(r[key]); lo, hi = wilson(k, n); pt(ax, k/n, lo, hi, i + off, col, mk, lab if (c == 'P1' and i == 0) else None, ms=4)
    ax.set_yticks(range(len(mm))); ax.set_yticklabels(mm); ax.set_ylim(len(mm) - 0.5, -0.5); ax.tick_params(axis='y', length=0); ax.xaxis.grid(True, color=GRID, lw=0.6)
    ax.set_xlim(-1.5, 33); ax.set_title(c, loc='left')
fig.legend(*axs[0].get_legend_handles_labels(), loc='lower center', ncol=3, fontsize=8, bbox_to_anchor=(0.5, -0.04))
fig.supxlabel('Known-time readings (%), Wilson 95 % interval; n = 84 per cell', fontsize=8.5, color=INK2, y=0.07)
fig.tight_layout(rect=(0, 0.08, 1, 1)); save(fig, 'fig3-automatic-vs-manual')

# Obr. 4: rozdělení typů nálezů podle ruční klasifikace
def cat1(p):
    p = p.lower(); return 'basic' if p.startswith('skutecna') else 'minor' if p.startswith('drobna') else 'false' if p.startswith('artefakt') else 'other'
S1 = json.load(open(os.path.join(P, 'kontrola', 'vzorek-nalezu.json'))); S2 = json.load(open(os.path.join(P, 'kontrola', 'velke-nalezy.json')))
MAP = {'zakladni_chyba': 'basic', 'drobna': 'minor', 'odvozena_chyba': 'other', 'artefakt': 'false', 'duplicita': 'other'}
sets = [('Set 1, P0: random 50 flags,\nall 22 models', C.Counter(cat1(x['posudek']) for x in S1 if x['cond'] == 'P0')),
        ('Set 1, P1–P4: random 50 flags,\nall 22 models', C.Counter(cat1(x['posudek']) for x in S1 if x['cond'] != 'P0')),
        ('Set 2, P1–P4: all 94 flags,\n11 verified models', C.Counter(MAP[x['posudek']] for x in S2))]
CATS = [('basic', 'Basic factual error', BLUE), ('minor', 'Minor imprecision', ORANGE), ('false', 'Detector false positive', AQUA), ('other', 'Ambiguous, derived or duplicate', YELLOW)]
fig, ax = plt.subplots(figsize=(7.2, 2.6))
for i, (lab, cnt) in enumerate(sets):
    tot = sum(cnt.values()); left = 0
    for k, name, col in CATS:
        w = 100*cnt[k]/tot
        ax.barh(i, w, left=left, color=col, height=0.55, edgecolor='white', linewidth=1.5, label=name if i == 0 else None)
        if w >= 5: ax.text(left + w/2, i, str(cnt[k]), ha='center', va='center', color='#0b0b0b' if col == YELLOW else 'white', fontsize=8, fontweight='bold')
        left += w
ax.set_yticks(range(3)); ax.set_yticklabels([s[0] for s in sets]); ax.invert_yaxis(); ax.set_xlim(0, 100); ax.set_xlabel('Share of reviewed flags (%); numbers are counts'); ax.tick_params(axis='y', length=0)
h, l = ax.get_legend_handles_labels(); ax.legend(h, l, loc='lower center', bbox_to_anchor=(0.4, 1.0), ncol=4, fontsize=7.5, columnspacing=1, handlelength=1)
fig.tight_layout(); save(fig, 'fig4-flag-classification')

# Obr. 5: počet ověřitelných tvrzení na výklad proti chybovosti na úrovni tvrzení
fig, axs = plt.subplots(1, 2, figsize=(8.6, 3.8), sharey=True)
for ax, c in zip(axs, ['P0', 'P1']):
    for grp, col, mk in (('proprietary', BLUE, 'o'), ('open', ORANGE, 's')):
        rs = [r for r in S if r['cond'] == c and r['group'] == grp]
        ax.plot([r['claims_per_reading'] for r in rs], [max(100*r['claims_flagged']/r['claims'], 0.03) for r in rs], mk, color=col, ms=5.5, mec='white', mew=0.8, ls='none', label={'proprietary': 'Proprietary models', 'open': 'Open-weight models'}[grp])
    for r in S:
        if r['cond'] == c and r['model'] in (('Claude Fable 5.2', 'GPT-6.1 Sol') if c == 'P0' else ('GPT-6.1 Sol', 'Llama 3.2 3B', 'Gemma 4 26B')):
            ax.annotate(r['model'], (r['claims_per_reading'], max(100*r['claims_flagged']/r['claims'], 0.03)), xytext=(5, 4), textcoords='offset points', fontsize=7, color=INK)
    ax.set_yscale('log'); ax.set_yticks([0.03, 0.1, 1, 10, 100]); ax.set_yticklabels(['0', '0.1', '1', '10', '100']); ax.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True)
    ax.set_title(LAB[c], loc='left'); ax.set_xlabel('Checkable claims extracted per reading'); ax.set_xlim(0, 32)
axs[0].set_ylabel('Flagged share of checkable claims (%), log scale'); axs[0].legend(loc='lower left', fontsize=7.5)
fig.tight_layout(); save(fig, 'fig5-claims-vs-error-rate')

# Obr. 6: cena proti podílu výkladů s nálezem (P1)
OFF = {'Claude Fable 5.2': (4, 22, 'right'), 'Claude Opus 5.5': (-4, 34, 'right'), 'GPT-6 Luna': (-6, 26, 'right'), 'Gemma 4 26B': (-8, -4, 'right'), 'Gemma 4 31B': (8, -14, 'left'),
       'Llama 3.2 3B': (6, 4, 'left'), 'GPT-6.1 Terra': (-6, 20, 'right'), 'DeepSeek V4.1 Flash': (6, 4, 'left'), 'GPT-5.6 Terra': (6, 4, 'left')}
fig, ax = plt.subplots(figsize=(6.6, 4.2))
for grp, col, mk in (('proprietary', BLUE, 'o'), ('open', ORANGE, 's')):
    first = True
    for r in S:
        if r['cond'] != 'P1' or r['group'] != grp or not r['usd']: continue
        ax.plot([r['usd'], r['usd']], [100*r['lo'], 100*r['hi']], color=col, lw=1.1, zorder=2)
        ax.plot(r['usd'], 100*r['p'], mk, color=col, ms=5.5, mec='white', mew=0.8, zorder=3, label=({'proprietary': 'Proprietary models (batch prices)', 'open': 'Open-weight models (hosted)'}[grp] if first else None)); first = False
        if r['model'] in OFF:
            dx, dy, ha = OFF[r['model']]; ax.annotate(r['model'], (r['usd'], 100*r['p']), xytext=(dx, dy), textcoords='offset points', fontsize=7, color=INK, ha=ha,
                                                      arrowprops=dict(arrowstyle='-', color=INK2, lw=0.5, shrinkA=0, shrinkB=3) if abs(dy) > 12 else None)
ax.set_xscale('log'); ax.grid(True, color=GRID, lw=0.6); ax.set_axisbelow(True); ax.set_ylim(-3, 85)
ax.set_xlabel('Cost per 1,000 known-time readings in P1 (USD, log scale)'); ax.set_ylabel('Readings with a flagged claim (%), 95 % interval'); ax.legend(loc='upper right', fontsize=7.5)
ax.set_title('Cost and automatically flagged readings with a chart table (P1)', loc='left')
fig.tight_layout(); save(fig, 'fig6-cost-vs-flagged')
print(sorted(os.listdir(OUT)))
