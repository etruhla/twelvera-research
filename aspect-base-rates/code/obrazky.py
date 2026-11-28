"""Obrázky studie A (PNG, 300 dpi, šířka 12 cm). Texty anglicky (článek je
anglicky). Čitelnost v šedi: heatmapy mají v buňkách čísla, čáry v obr. 3
se liší i značkou a typem čáry.

  fig1_oe_heatmap_lilly.png    O/E, 45 dvojic × 9 aspektů, Lilly
  fig2_decades.png             podíl dní v orbu po dekádách, 5 pomalých dvojic
  fig3_false_positives.png     falešná pozitiva vs. délka okna (z simulace_souhrn.csv)
  fig4_sun_mars_histogram.png  histogram úhlu Slunce–Mars
  figS3_false_positives_u8.png totéž pro jednotný orb 8°
  fig5_mechanisms.png          tři příčiny nerovnoměrnosti vedle sebe (v článku Figure 1)
  graphical_abstract.png       grafický abstrakt (mimo článek: web, Zenodo, repozitář)
"""
import csv, os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, TwoSlopeNorm
from spolecne import *

CM = 1 / 2.54
WIDTH = 12 * CM
INK = '#0b0b0b'; INK2 = '#52514e'; GRID = '#e1e0d9'; AXIS = '#c3c2b7'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7, 'axes.titlesize': 7.5, 'axes.labelsize': 7,
                     'xtick.labelsize': 6.5, 'ytick.labelsize': 6.5, 'legend.fontsize': 6.5, 'axes.edgecolor': AXIS,
                     'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK2, 'text.color': INK,
                     'savefig.dpi': 300, 'figure.dpi': 300})
ASP_SHORT = {'CONJUNCTION': 'Conj.\n0°', 'SEXTILE': 'Sext.\n60°', 'SQUARE': 'Square\n90°', 'TRINE': 'Trine\n120°',
             'OPPOSITION': 'Opp.\n180°', 'SEMISEXTILE': 'S-sext.\n30°', 'SEMISQUARE': 'S-sq.\n45°',
             'SESQUIQUADRATE': 'Sesq.\n135°', 'QUINCUNX': 'Quinc.\n150°'}
ASP_EN = {'CONJUNCTION': 'Conjunction', 'SEXTILE': 'Sextile', 'SQUARE': 'Square', 'TRINE': 'Trine', 'OPPOSITION': 'Opposition'}


def pair_label(p):
    a, b = p.split('-')
    return '%s–%s' % (BN[a], BN[b])


def save(fig, name):
    os.makedirs(OUT + 'vektor', exist_ok=True)
    fig.savefig(OUT + name, dpi=300, facecolor='white')
    # Vektorové kopie pro tisk a web; písmo jako křivky, ať nezávisí na fontech u čtenáře.
    for ext in ('.svg', '.pdf'):
        fig.savefig(OUT + 'vektor/' + name[:-4] + ext, facecolor='white')
    plt.close(fig)
    print('uloženo', name)


def fig1():
    rows = [r for r in csv.DictReader(open(OUT + 'oe_vsechny_skoly.csv')) if r['school'] == 'lilly' and r['aspect_set'] == 'all9']
    M = np.zeros((45, 9)); orb = {}
    for r in rows:
        M[PAIR_NAMES.index(r['pair']), ASP.index(r['aspect'])] = float(r['OE'])
        orb[r['pair']] = float(r['orb_deg'])
    cmap = LinearSegmentedColormap.from_list('div', ['#104281', '#3987e5', '#f0efec', '#e66767', '#8f1f1f'])
    L = np.log2(np.clip(M, 0.25, 4))
    fig, ax = plt.subplots(figsize=(WIDTH, 19 * CM))
    im = ax.imshow(L, cmap=cmap, norm=TwoSlopeNorm(0, -2, 2), aspect='auto', interpolation='nearest')
    for i in range(45):
        for k in range(9):
            v = M[i, k]
            if v == 0:
                ax.add_patch(plt.Rectangle((k - 0.5, i - 0.5), 1, 1, facecolor='#383835', edgecolor='white', lw=0.4))
                ax.text(k, i, '0', ha='center', va='center', fontsize=4.6, color='white')
            else:
                ax.text(k, i, '%.2f' % v, ha='center', va='center', fontsize=4.6,
                        color='white' if abs(L[i, k]) > 1.1 else INK)
    ax.set_xticks(range(9)); ax.set_xticklabels([ASP_SHORT[a] for a in ASP], fontsize=5.6)
    ax.xaxis.tick_top()
    ax.set_yticks(range(45)); ax.set_yticklabels(['%s (%g°)' % (pair_label(p), orb[p]) for p in PAIR_NAMES], fontsize=5.4)
    ax.set_xticks(np.arange(-0.5, 9), minor=True); ax.set_yticks(np.arange(-0.5, 45), minor=True)
    ax.grid(which='minor', color='white', lw=0.4); ax.tick_params(which='minor', length=0)
    ax.axvline(4.5, color=INK, lw=0.8)
    cb = fig.colorbar(im, ax=ax, orientation='horizontal', fraction=0.025, pad=0.02, aspect=40)
    cb.set_ticks([-2, -1, 0, 1, 2]); cb.set_ticklabels(['≤0.25', '0.5', '1', '2', '≥4'])
    cb.set_label('Observed / expected time in orb (O/E, log scale; dark cell with 0 = never observed)', fontsize=6)
    ax.set_title('Lilly moiety orbs (pair orb in brackets), 1900–2100, daily samples', fontsize=6.5, pad=4)
    fig.tight_layout()
    save(fig, 'fig1_oe_heatmap_lilly.png')


def fig2():
    sel = ['URANUS-NEPTUNE', 'URANUS-PLUTO', 'NEPTUNE-PLUTO', 'SATURN-NEPTUNE', 'JUPITER-SATURN']
    rows = [r for r in csv.DictReader(open(OUT + 'dekady.csv')) if r['school'] == 'lilly' and r['aspect_set'] == 'major']
    decs = [c for c in rows[0] if c.startswith('d')]
    cmap = LinearSegmentedColormap.from_list('seq', ['#f7f7f5', '#cde2fb', '#6da7ec', '#256abf', '#0d366b'])
    fig, axes = plt.subplots(len(sel), 1, figsize=(WIDTH, 15 * CM), sharex=True, layout='constrained')
    for ax, p in zip(axes, sel):
        rr = [r for r in rows if r['pair'] == p]
        M = np.array([[100 * float(r[d]) for d in decs] for r in rr])
        im = ax.imshow(M, cmap=cmap, vmin=0, vmax=100, aspect='auto', interpolation='nearest')
        for i in range(M.shape[0]):
            for j in range(M.shape[1]):
                v = M[i, j]
                if v >= 0.5:
                    ax.text(j, i, '%d' % round(v), ha='center', va='center', fontsize=4.6,
                            color='white' if v > 55 else INK)
        ax.set_yticks(range(5)); ax.set_yticklabels([ASP_EN[r['aspect']] for r in rr], fontsize=5.6)
        ax.set_title('%s (orb %s°)' % (pair_label(p), rr[0]['orb_deg']), fontsize=6.5, loc='left', pad=2)
        ax.set_xticks(np.arange(-0.5, len(decs)), minor=True); ax.set_yticks(np.arange(-0.5, 5), minor=True)
        ax.grid(which='minor', color='white', lw=0.5); ax.tick_params(which='minor', length=0)
    axes[-1].set_xticks(range(len(decs)))
    axes[-1].set_xticklabels(["%s" % d[1:] + 's' for d in decs], rotation=90, fontsize=5.6)
    axes[-1].set_xlabel('Decade (calendar years)')
    cb = fig.colorbar(im, ax=axes, orientation='vertical', fraction=0.03, pad=0.02)
    cb.set_label('Days in orb (% of decade)', fontsize=6)
    save(fig, 'fig2_decades.png')


def fig3(school='lilly', name='fig3_false_positives.png'):
    fn = OUT + 'simulace_souhrn.csv'
    if not os.path.exists(fn):
        print('chybí', fn); return
    rows = [r for r in csv.DictReader(open(fn)) if r['school'] == school]
    Ns = sorted({int(r['N']) for r in rows}); Ws = sorted({int(r['W']) for r in rows})
    ctl = [('K1', 'K1 naive uniform', '#2a78d6', 'o', '-'), ('K2', 'K2 long-term empirical', '#eb6834', 's', '--'),
           ('K3', 'K3 same-window empirical', '#1baf7a', '^', '-.'), ('K4', 'K4 shuffled components', '#b07c00', 'D', ':')]
    fig, axes = plt.subplots(2, 2, figsize=(WIDTH, 10.5 * CM), sharex=True, sharey=True)
    for ax, N in zip(axes.ravel(), Ns):
        for c, lab, col, mk, ls in ctl:
            v = [100 * float(next(r for r in rows if int(r['N']) == N and int(r['W']) == W and r['control'] == c)['fp_rate'])
                 for W in Ws]
            ax.plot(Ws, v, color=col, marker=mk, ls=ls, lw=1.4, ms=3.6, label=lab, mec='white', mew=0.5)
        ax.axhline(5, color=INK, lw=0.8, ls=(0, (2, 2)))
        ax.set_xscale('log'); ax.set_yscale('log')
        ax.set_xticks(Ws); ax.set_xticklabels([str(w) for w in Ws])
        ax.set_yticks([1, 2, 5, 10, 20, 50]); ax.set_yticklabels(['1', '2', '5', '10', '20', '50'])
        ax.set_ylim(1, 80)
        ax.minorticks_off()
        ax.grid(color=GRID, lw=0.5); ax.set_axisbelow(True)
        ax.set_title('N = %d births per study' % N, fontsize=6.5, pad=2)
        for s in ('top', 'right'):
            ax.spines[s].set_visible(False)
    for ax in axes[1]:
        ax.set_xlabel('Window of birth years W (years, log scale)')
    for ax in axes[:, 0]:
        ax.set_ylabel('False-positive tests (%, log scale)')
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc='lower center', ncol=2, frameon=False, bbox_to_anchor=(0.5, 0.0))
    fig.tight_layout(rect=(0, 0.09, 1, 1))
    save(fig, name)


def fig4():
    rows = list(csv.DictReader(open(OUT + 'sun_mars_histogram.csv')))
    x = np.array([float(r['bin_low_deg']) for r in rows]); y = np.array([100 * float(r['fraction']) for r in rows])
    fig, ax = plt.subplots(figsize=(WIDTH, 6.5 * CM))
    ax.bar(x + 0.5, y, width=0.85, color='#2a78d6', edgecolor='none', label='Observed (daily samples 1900–2100)')
    ax.axhline(100 / 180, color=INK, lw=1.0, ls='--', label='Uniform model (0.556% per degree)')
    for a in (0, 60, 90, 120, 180):
        ax.axvline(a, color=INK2, lw=0.5, ls=':')
    ax.set_xlim(0, 180); ax.set_xticks([0, 30, 45, 60, 90, 120, 135, 150, 180])
    ax.set_xlabel('Sun–Mars angular separation (degrees, shortest arc)')
    ax.set_ylabel('Share of days (% per 1° bin)')
    ax.grid(axis='y', color=GRID, lw=0.5); ax.set_axisbelow(True)
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    ax.legend(frameon=False, loc='upper right')
    fig.tight_layout()
    save(fig, 'fig4_sun_mars_histogram.png')


BLUE = '#2a78d6'; MUTED = '#b9b8b0'


def _clean(ax, grid='y'):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    if grid:
        ax.grid(axis=grid, color=GRID, lw=0.5)
    ax.set_axisbelow(True)
    ax.tick_params(length=2, width=0.5)


def _sun_mars_shares():
    rows = list(csv.DictReader(open(OUT + 'sun_mars_histogram.csv')))
    f = np.array([float(r['fraction']) for r in rows])
    return f, 100 * f[:10].sum(), 100 * f[170:].sum()


def _neptune_pluto_sextile():
    r = next(r for r in csv.DictReader(open(OUT + 'dekady.csv'))
             if r['school'] == 'lilly' and r['aspect_set'] == 'major' and r['pair'] == 'NEPTUNE-PLUTO' and r['aspect'] == 'SEXTILE')
    dec = list(range(1900, 2100, 10))
    return dec, np.array([100 * float(r['d%d' % d]) for d in dec])


# Největší úhly v denní sadě 1900–2100 (VYSLEDKY.md, kap. o elongacích).
ELONG = [('Sun–Mercury', 27.8), ('Sun–Venus', 47.3), ('Mercury–Venus', 73.8), ('Theoretical full range', 180.0)]


def _panel_elongation(ax):
    for i, (lab, mx) in enumerate(ELONG):
        y = len(ELONG) - 1 - i
        ax.barh(y, 180, height=0.34, color='#eeede8', edgecolor='none')
        ax.barh(y, mx, height=0.34, color=BLUE if mx < 180 else MUTED, edgecolor='none')
        for a in (60, 90, 120):
            ax.plot([a, a], [y - 0.17, y + 0.17], color='white', lw=0.7)
        ax.text(0, y + 0.27, lab if mx == 180 else '%s: %.1f°' % (lab, mx), ha='left', va='bottom', fontsize=6.2, color=INK)
    ax.set_xlim(0, 180); ax.set_ylim(-0.45, len(ELONG) - 0.25)
    ax.set_xticks([0, 60, 90, 120, 180]); ax.set_yticks([])
    ax.set_xlabel('Angular separation (degrees)')
    _clean(ax, grid=None); ax.spines['left'].set_visible(False)


def _panel_retrograde(ax):
    _, conj, opp = _sun_mars_shares()
    ax.bar([0, 1], [conj, opp], width=0.56, color=BLUE, edgecolor='none')
    ax.axhline(100 * 20 / 180 / 2, color=INK, lw=0.9, ls='--')
    for x, v in ((0, conj), (1, opp)):
        ax.text(x, v + 0.2, '%.1f%%' % v, ha='center', va='bottom', fontsize=7.5, color=INK, fontweight='bold')
    ax.set_xticks([0, 1]); ax.set_xticklabels(['conjunction', 'opposition'], fontsize=5.8)
    ax.set_xlim(-0.5, 1.5); ax.set_ylim(0, 11.5); ax.set_yticks([0, 5, 10])
    ax.set_xlabel('Sun–Mars within 10° of'); ax.set_ylabel('Share of days (%)')
    _clean(ax)


def _panel_cycles(ax):
    dec, v = _neptune_pluto_sextile()
    ax.bar(np.array(dec) + 5, v, width=7.6, color=BLUE, edgecolor='none')
    ax.axhline(100 * 10 / 180, color=INK, lw=0.9, ls='--')
    ax.set_xlim(1898, 2102); ax.set_xticks([1900, 1950, 2000, 2050, 2100]); ax.set_xticklabels(['1900', '', '2000', '', '2100'])
    ax.set_ylim(0, 108); ax.set_yticks([0, 50, 100])
    ax.set_xlabel('Decade'); ax.set_ylabel('Days within 5° of sextile (%)')
    _clean(ax)


def fig5():
    fig, axes = plt.subplots(1, 3, figsize=(WIDTH, 6.3 * CM), gridspec_kw={'width_ratios': [1.05, 0.95, 1.0]})
    heads = [('A', 'Elongation limit', 'Mercury and Venus never\nstray far from the Sun'),
             ('B', 'Retrograde motion', 'Slow near conjunction,\nfast near opposition'),
             ('C', 'Long cycles', 'Neptune–Pluto sextile: strong\nvariation across generations')]
    for ax, f, (k, t, sub) in zip(axes, (_panel_elongation, _panel_retrograde, _panel_cycles), heads):
        f(ax)
        ax.text(0, 1.30, '%s   %s' % (k, t), transform=ax.transAxes, ha='left', va='bottom', fontsize=7.5, fontweight='bold', color=INK)
        ax.text(0, 1.06, sub, transform=ax.transAxes, ha='left', va='bottom', fontsize=6, color=INK2, linespacing=1.25)
    fig.subplots_adjust(left=0.06, right=0.95, top=0.77, bottom=0.25, wspace=0.6)
    fig.legend([plt.Line2D([], [], color=INK, lw=0.9, ls='--')], ['Uniform expectation: 5.56% (panels B and C)'], frameon=False,
               fontsize=6, loc='lower right', bbox_to_anchor=(0.955, 0.0), handlelength=2.2, labelcolor=INK2)
    save(fig, 'fig5_mechanisms.png')


def graphical_abstract():
    """Čtyři bloky zleva doprava; čísla se čtou ze stejných CSV jako tabulky článku."""
    f, conj, opp = _sun_mars_shares()
    sim = {(int(r['W']), r['control']): 100 * float(r['fp_rate']) for r in csv.DictReader(open(OUT + 'simulace_souhrn.csv'))
           if r['school'] == 'lilly' and int(r['N']) == 300 and int(r['W']) in (10, 20)}
    rng = {c: (min(sim[10, c], sim[20, c]), max(sim[10, c], sim[20, c])) for c in ('K1', 'K2', 'K3', 'K4')}
    fig = plt.figure(figsize=(18 * CM, 9.6 * CM))
    fig.text(0.03, 0.93, 'Why naïve aspect baselines create false positives', fontsize=12.5, fontweight='bold', color=INK, va='center')
    fig.text(0.03, 0.865, 'Base rates of planetary aspects, 1900–2100, and 40,000 simulated studies with no effect', fontsize=7.5, color=INK2, va='center')
    xs = [0.03, 0.245, 0.46, 0.725]
    heads = ['1   The naïve model', '2   The real sky', '3   Studies with no effect', '4   What to use instead']
    subs = ['Every angle between two\nplanets is equally likely.',
            'Sun–Mars spends %.1f%% of\ndays within 10° of\nconjunction and %.1f%%\nwithin 10° of opposition.' % (conj, opp),
            'Share of tests with p < .05\n(N = 300, 10- and 20-year birth\nwindows, moiety orbs; pale part\nshows the range). Dashed: 5%.',
            'A baseline that shares the\nbirth years of the sample.']
    for x, h, s in zip(xs, heads, subs):
        fig.text(x, 0.765, h, fontsize=8.5, fontweight='bold', color=INK, va='center')
        fig.text(x, 0.715, s, fontsize=6.6, color=INK2, va='top', linespacing=1.3)
    for x in xs[1:]:
        fig.add_artist(plt.Line2D([x - 0.016, x - 0.016], [0.14, 0.79], color=GRID, lw=0.8))
    deg = np.arange(180) + 0.5
    ax = fig.add_axes([xs[0] + 0.045, 0.235, 0.15, 0.305])
    ax.fill_between([0, 180], 0, 100 / 180, color=MUTED, lw=0)
    ax2 = fig.add_axes([xs[1] + 0.045, 0.235, 0.15, 0.305])
    ax2.bar(deg, 100 * f, width=1.0, color=BLUE, edgecolor='none')
    ax2.axhline(100 / 180, color=INK, lw=0.9, ls='--')
    for a in (ax, ax2):
        a.set_xlim(0, 180); a.set_ylim(0, 1.05); a.set_xticks([0, 60, 120, 180]); a.set_yticks([0, 0.5, 1.0])
        a.set_xlabel('Sun–Mars angle (°)'); a.set_ylabel('Days (% per degree)'); _clean(a)
    ax3 = fig.add_axes([xs[2] + 0.085, 0.235, 0.125, 0.305])
    labs = ['Uniform\nexpectation', 'Long-term\nfrequency', 'Same birth-\nyear window', 'Shuffled\nbirth dates']
    for i, c in enumerate(('K1', 'K2', 'K3', 'K4')):
        lo, hi = rng[c]
        ax3.barh(3 - i, hi, height=0.56, color='#a9c9ef' if i < 2 else '#deddd7', edgecolor='none')
        ax3.barh(3 - i, lo, height=0.56, color=BLUE if i < 2 else MUTED, edgecolor='none')
        ax3.text(hi + 1.5 if i < 2 else 7, 3 - i, ('%.0f–%.0f%%' if i < 2 else '%.1f–%.1f%%') % (lo, hi), ha='left', va='center',
                 fontsize=8 if i < 2 else 6.5, fontweight='bold' if i < 2 else 'normal', color=INK)
    ax3.axvline(5, color=INK, lw=0.9, ls='--')
    ax3.set_yticks(range(4)); ax3.set_yticklabels(labs[::-1], fontsize=6); ax3.set_ylim(-0.5, 3.5)
    ax3.set_xlim(0, 52); ax3.set_xticks([0, 10, 20, 30]); ax3.set_xlabel('False positives (%)'); _clean(ax3, grid='x')
    ax3.tick_params(axis='y', length=0)
    y = 0.585
    for head, body in (('Year-matched controls', 'Use a baseline with the same\ndistribution of birth years.'),
                       ('Shuffled birth dates', 'Recombine year, day of year and time\nof day within the sample. Conservative\nwith Fisher’s exact test (%.1f–%.1f%%).' % rng['K4']),
                       ('Report the window', 'State the birth years, the orbs\nand the number of tests.')):
        n = body.count('\n') + 1
        h = 0.03 + 0.034 * n
        fig.add_artist(plt.Line2D([xs[3] + 0.004, xs[3] + 0.004], [y - h, y + 0.02], color=BLUE, lw=1.6))
        fig.text(xs[3] + 0.016, y, head, fontsize=7.3, fontweight='bold', color=INK, va='center')
        fig.text(xs[3] + 0.016, y - 0.03, body, fontsize=6.3, color=INK2, va='top', linespacing=1.3)
        y -= h + 0.05
    fig.add_artist(plt.Line2D([0.03, 0.97], [0.1, 0.1], color=GRID, lw=0.8))
    fig.text(0.03, 0.064, 'More data do not fix a wrong baseline.', fontsize=8, fontweight='bold', color=INK, va='center')
    fig.text(0.03, 0.026, 'This study does not test the validity of astrology.', fontsize=6.3, color=INK2, va='center')
    fig.text(0.97, 0.064, 'Hnilica, V. (2026). What should chance look like? Twelvera.', fontsize=6.3, color=INK2, va='center', ha='right')
    fig.text(0.97, 0.026, 'https://doi.org/10.5281/zenodo.24633982', fontsize=6.3, color=INK2, va='center', ha='right')
    save(fig, 'graphical_abstract.png')

if __name__ == '__main__':
    fig1(); fig2(); fig4(); fig3(); fig5(); graphical_abstract()
    fig3('u8', 'figS3_false_positives_u8.png')
