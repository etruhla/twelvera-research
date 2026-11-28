"""Obrázky studie B (PNG 300 dpi, šířka 12 cm, vektorové kopie ve vektor/). Texty anglicky, článek je
anglicky. Jednotný styl výzkumných článků: jedna modrá, šedé, DejaVu Sans, bez ozdob.

  fig1_agreement_matrix.png  průměrná shoda (Jaccard) všech dvojic konvencí
  fig2_uniform_orbs.png      dva jednotné orby: shoda proti poměru, totožné seznamy proti rozdílu
  fig3_time.png              binární součet proti spojité síle v čase, stanice Jupitera
  graphical_abstract.png     grafický abstrakt (mimo článek: web, Zenodo, repozitář)

Čte jen CSV a JSON, které vyrobí analyza_d4.py a analyza_d5.py. Spuštění: python3 -I obrazky.py
"""
import csv, json, os
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap

OUT = os.path.dirname(os.path.abspath(__file__)) + '/'
CM = 1 / 2.54
WIDTH = 12 * CM
INK = '#0b0b0b'; INK2 = '#52514e'; GRID = '#e1e0d9'; AXIS = '#c3c2b7'
BLUE = '#2a78d6'; PALE = '#a9c9ef'; MUTED = '#b9b8b0'; GREY2 = '#deddd7'
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 7, 'axes.titlesize': 7.5, 'axes.labelsize': 7,
                     'xtick.labelsize': 6.5, 'ytick.labelsize': 6.5, 'legend.fontsize': 6.5, 'axes.edgecolor': AXIS,
                     'axes.labelcolor': INK, 'xtick.color': INK2, 'ytick.color': INK2, 'text.color': INK,
                     'savefig.dpi': 300, 'figure.dpi': 300})
rows = lambda f: list(csv.DictReader(open(OUT + f, encoding='utf-8')))


def save(fig, name):
    os.makedirs(OUT + 'vektor', exist_ok=True)
    fig.savefig(OUT + name, dpi=300, facecolor='white')
    # Vektorové kopie pro tisk a web; písmo jako křivky, ať nezávisí na fontech u čtenáře.
    for ext in ('.svg', '.pdf'):
        fig.savefig(OUT + 'vektor/' + name[:-4] + ext, facecolor='white')
    plt.close(fig)
    print('uloženo', name)


def _clean(ax, grid='y'):
    for s in ('top', 'right'):
        ax.spines[s].set_visible(False)
    if grid:
        ax.grid(axis=grid, color=GRID, lw=0.5)
    ax.set_axisbelow(True)
    ax.tick_params(length=2, width=0.5)


def _panel(ax, letter, title):
    ax.set_title('%s   %s' % (letter, title), loc='left', fontsize=7.5, fontweight='bold', pad=6)


def fig1():
    order = ['L', 'F2', 'F4', 'F6', 'F8', 'F10', 'AD', 'AD+L', 'FAS']
    lab = ['Moiety', 'Uniform\n2°', 'Uniform\n4°', 'Uniform\n6°', 'Uniform\n8°', 'Uniform\n10°', 'By\naspect', 'By asp.\n+ Sun/\nMoon', 'FAS']
    ylab = [l.replace('\n', ' ') for l in lab[:7]] + ['By aspect\n+ Sun/Moon', 'FAS']
    M = {}
    for sub in ('no_axes', 'with_axes'):
        for r in rows('matice_jaccard_%s.csv' % sub):
            for c in order:
                M[sub, r['convention'], c] = float(r[c])
    n = len(order)
    C = np.full((n, n), np.nan)
    for i, a in enumerate(order):
        for j, b in enumerate(order):
            if i != j:
                C[i, j] = M['with_axes' if i > j else 'no_axes', a, b]
    cmap = LinearSegmentedColormap.from_list('blue', ['#f1f6fd', PALE, BLUE, '#0f3f7f'])
    cmap.set_bad('white')
    fig, ax = plt.subplots(figsize=(WIDTH, 12.2 * CM))
    im = ax.imshow(C, cmap=cmap, vmin=0.2, vmax=1.0)
    for i in range(n):
        for j in range(n):
            if i != j:
                ax.text(j, i, '%.2f' % C[i, j], ha='center', va='center', fontsize=6.5, color='white' if C[i, j] > 0.66 else INK)
    ax.plot([-0.5, n - 0.5], [-0.5, n - 0.5], color=AXIS, lw=0.6)
    ax.set_xticks(range(n)); ax.set_xticklabels(lab, fontsize=6); ax.xaxis.tick_top()
    ax.set_yticks(range(n)); ax.set_yticklabels(ylab, fontsize=6)
    ax.set_xticks(np.arange(-0.5, n), minor=True); ax.set_yticks(np.arange(-0.5, n), minor=True)
    ax.grid(which='minor', color='white', lw=0.8); ax.tick_params(which='both', length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    cb = fig.colorbar(im, ax=ax, orientation='horizontal', fraction=0.03, pad=0.03, aspect=40)
    cb.outline.set_visible(False); cb.ax.tick_params(length=2, width=0.5)
    cb.set_label('Mean Jaccard agreement of the two aspect lists\nAbove the diagonal: ten bodies (45 pairs).\nBelow the diagonal: with the Ascendant and Midheaven (65 pairs).', fontsize=6.3)
    fig.tight_layout()
    save(fig, 'fig1_agreement_matrix.png')


def fig2():
    sw = rows('sweep_shoda.csv')
    fig, (a, b) = plt.subplots(1, 2, figsize=(WIDTH, 6.4 * CM))
    w = [x for x in sw if x['subset'] == 'with_axes']
    a.plot([0, 1], [0, 1], color=INK, lw=0.8, ls='--', zorder=1)
    a.scatter([float(x['orb_low_deg']) / float(x['orb_high_deg']) for x in w], [float(x['mean_jaccard']) for x in w],
              s=7, color=BLUE, edgecolor='white', linewidth=0.3, zorder=2)
    a.text(0.36, 0.25, 'agreement = ratio', fontsize=6, color=INK2, rotation=41, rotation_mode='anchor')
    a.set_xlim(0, 1.02); a.set_ylim(0, 1.02); a.set_aspect('equal')
    a.set_xticks([0, 0.25, 0.5, 0.75, 1]); a.set_yticks([0, 0.25, 0.5, 0.75, 1])
    a.set_xlabel('Smaller orb / larger orb'); a.set_ylabel('Mean Jaccard agreement')
    _clean(a, grid='both'); _panel(a, 'A', 'Agreement follows the ratio')
    for sub, col, mk, name in (('no_axes', BLUE, 'o', 'Ten bodies'), ('with_axes', MUTED, 's', 'With the angles')):
        pts = [(float(x['orb_diff_deg']), float(x['pct_identical_sets'])) for x in sw if x['subset'] == sub and float(x['orb_diff_deg']) <= 4]
        d = sorted({p[0] for p in pts})
        b.scatter([p[0] for p in pts], [p[1] for p in pts], s=6, color=col, marker=mk, edgecolor='white', linewidth=0.3, zorder=3 if sub == 'no_axes' else 2, label=name)
        b.plot(d, [np.median([p[1] for p in pts if p[0] == v]) for v in d], color=col, lw=0.9, zorder=1)
    b.set_xlim(0.3, 4.2); b.set_ylim(0, 42); b.set_xticks([0.5, 1, 2, 3, 4]); b.set_xticklabels(['0.5', '1', '2', '3', '4']); b.set_yticks([0, 10, 20, 30, 40])
    b.set_yticklabels(['0%', '10%', '20%', '30%', '40%'])
    b.set_xlabel('Difference of the two orbs (degrees)'); b.set_ylabel('Charts with identical lists')
    b.legend(frameon=False, loc='upper right', handletextpad=0.2, borderaxespad=0)
    _clean(b); _panel(b, 'B', 'Identical lists are rare')
    fig.subplots_adjust(left=0.1, right=0.98, top=0.88, bottom=0.17, wspace=0.42)
    save(fig, 'fig2_uniform_orbs.png')


def _series():
    S = json.load(open(OUT + 'd5_souhrn.json')); ev = S['figure_event']
    r = rows('d5_vybrany_horoskop.csv')
    t = np.array([np.datetime64(x['utc'].replace('Z', '')) for x in r]).astype('datetime64[m]').astype(object)
    col = lambda k: np.array([float(x[k]) for x in r])
    st = np.datetime64(ev['station_utc'].replace('Z', '')).astype('datetime64[m]').astype(object)
    return ev, t, col, st


def fig3():
    ev, t, col, st = _series()
    win = np.timedelta64(60, 'D').astype(object)
    m = (t >= st - win) & (t <= st + win)
    fig, (a, b, c) = plt.subplots(3, 1, figsize=(WIDTH, 13.5 * CM), gridspec_kw={'height_ratios': [1.25, 1, 1]})
    a.axvspan(st - win, st + win, color='#f1f0ec', lw=0, zorder=0)
    a.plot(t, col('S_binary_mars_to_pluto'), color=MUTED, lw=0.8, drawstyle='steps-post', label='Binary: number of aspects in orb')
    a.plot(t, col('S_kernel_mars_to_pluto'), color=BLUE, lw=1.3, label='Kernel scaled by the orb')
    a.set_ylabel('Total strength'); a.set_ylim(0, 16); a.set_yticks([0, 4, 8, 12]); a.set_xlim(t[0], t[-1])
    a.xaxis.set_major_locator(mdates.MonthLocator()); a.xaxis.set_major_formatter(mdates.DateFormatter('%b'))
    a.legend(frameon=False, loc='upper left', ncol=2, borderaxespad=0, handlelength=1.6)
    _clean(a); _panel(a, 'A', 'One chart through 2027: transits of Mars to Pluto, 72 pairs')
    b.plot(t[m], col('station_pair_binary')[m], color=MUTED, lw=1.0, drawstyle='steps-post')
    b.plot(t[m], col('station_pair_kernel')[m], color=BLUE, lw=1.4)
    b.text(0.015, 0.62, 'At the station:\nbinary 1, kernel %.2f' % ev['kernel_value_at_station'], transform=b.transAxes, fontsize=6.3, color=INK, va='center', linespacing=1.3)
    b.set_ylabel('Strength of the aspect'); b.set_ylim(-0.05, 1.12); b.set_yticks([0, 0.5, 1])
    _clean(b); _panel(b, 'B', 'Transiting Jupiter square natal Ascendant, around the station')
    c.plot(t[m], col('station_pair_deviation_deg')[m], color=INK, lw=1.1)
    c.axhline(ev['orb_deg'], color=INK, lw=0.8, ls='--')
    c.text(t[m][0], ev['orb_deg'] + 0.15, ' Orb 3°', fontsize=6.3, color=INK2, va='bottom')
    c.annotate('Closest: %.2f°' % ev['d_at_station_deg'], (st, ev['d_at_station_deg']), xytext=(4, -3), textcoords='offset points', fontsize=6.3, color=INK, ha='left', va='top')
    c.set_ylabel('Deviation from exact (degrees)'); c.set_ylim(0, 6.2); c.set_yticks([0, 2, 4, 6]); c.set_xlabel('Date in 2027 (UTC), hourly samples')
    _clean(c); _panel(c, 'C', 'The planet approaches the exact square, stops and withdraws')
    for x in (b, c):
        x.set_xlim(st - win, st + win); x.axvline(st, color=AXIS, lw=0.7, zorder=0)
        x.xaxis.set_major_locator(mdates.DayLocator(bymonthday=(1, 15))); x.xaxis.set_major_formatter(mdates.DateFormatter('%-d %b'))
    fig.subplots_adjust(left=0.105, right=0.98, top=0.955, bottom=0.07, hspace=0.52)
    save(fig, 'fig3_time.png')


def graphical_abstract():
    """Čtyři bloky zleva doprava; čísla se čtou ze stejných souborů jako tabulky článku."""
    sh = {(x['subset'], x['convention_a'], x['convention_b']): x for x in rows('matice_shody.csv')}
    top = {(x['subset'], x['convention_a'], x['convention_b']): x for x in rows('top_aspekty.csv')}
    mod = {(x['subset'], x['convention_a'], x['convention_b'], x['model']): float(x['mean_weighted_jaccard']) for x in rows('modely_sily.csv')}
    cnt = {(x['subset'], x['convention']): float(x['mean_aspects']) for x in rows('pocty_aspektu.csv')}
    rho = {(x['subset'], x['convention_a'], x['convention_b'], x['model']): float(x['mean_spearman']) for x in rows('modely_sily.csv')}
    k = ('no_axes', 'L', 'F8')
    jac, ident, t1 = float(sh[k]['mean_jaccard']), float(sh[k]['pct_identical_sets']), float(top[k]['pct_same_top1'])
    ev, t, col, st = _series()
    fig = plt.figure(figsize=(18 * CM, 9.6 * CM))
    fig.text(0.03, 0.93, 'Same sky, different chart', fontsize=12.5, fontweight='bold', color=INK, va='center')
    fig.text(0.03, 0.865, 'How orb conventions change the list of major aspects: 20,000 synthetic births, 1900–2100, nine conventions', fontsize=7.5, color=INK2, va='center')
    xs = [0.03, 0.265, 0.505, 0.752]
    heads = ['1   One sky, two rules', '2   Two different lists', '3   A smooth strength', '4   What to report']
    subs = ['The Sun and Mars are 7° from\nan exact conjunction. Is it\nan aspect?',
            'Moiety orbs against a uniform 8°.\nBoth give nearly the same mean\nnumber of aspects per chart\n(%.1f and %.1f).' % (cnt['no_axes', 'L'], cnt['no_axes', 'F8']),
            'Transit strength changes smoothly\nover time. Weighted Jaccard\nagreement was %.2f versus %.2f\nfor binary lists, while rank\ncorrelation rose from %.2f to %.2f.' % (mod[k + ('kernel_orb_scaled',)], jac, rho[k + ('binary',)], rho[k + ('kernel_orb_scaled',)]),
            None]
    for x, h, s in zip(xs, heads, subs):
        fig.text(x, 0.765, h, fontsize=8.5, fontweight='bold', color=INK, va='center')
        if s:
            fig.text(x, 0.715, s, fontsize=6.6, color=INK2, va='top', linespacing=1.3)
    for x in xs[1:]:
        fig.add_artist(plt.Line2D([x - 0.016, x - 0.016], [0.14, 0.79], color=GRID, lw=0.8))
    # 1: jedna odchylka, dva orby
    ax = fig.add_axes([xs[0] + 0.005, 0.2, 0.185, 0.33]); ax.axis('off'); ax.set_xlim(-0.6, 10.6); ax.set_ylim(0, 3.3)
    for y, orb, name, verdict, c in ((2.2, 8, 'Orb 8°', 'aspect', BLUE), (0.9, 6, 'Orb 6°', 'no aspect', MUTED)):
        ax.plot([0, 10], [y, y], color=GRID, lw=3.2, solid_capstyle='butt')
        ax.plot([0, orb], [y, y], color=c, lw=3.2, solid_capstyle='butt')
        ax.plot([7], [y], marker='o', ms=5.5, color=INK, mec='white', mew=0.8)
        ax.text(0, y + 0.33, name, fontsize=6.6, color=INK, va='bottom', fontweight='bold')
        ax.text(10, y + 0.33, verdict, fontsize=6.6, color=INK, va='bottom', ha='right')
    for v in (0, 5, 10):
        ax.text(v, 0.42, '%d°' % v, fontsize=6, color=INK2, ha='center', va='top')
    ax.text(5, 0.02, 'Deviation from exact', fontsize=6, color=INK2, ha='center', va='top')
    # 2: tři čísla
    ax2 = fig.add_axes([xs[1] + 0.002, 0.3, 0.2, 0.28]); ax2.axis('off'); ax2.set_xlim(0, 100); ax2.set_ylim(-0.6, 2.75)
    for i, (v, lab, txt) in enumerate(((100 * jac, 'Mean Jaccard agreement', '%.2f' % jac), (t1, 'Same top-ranked aspect', '%.0f%%' % t1), (ident, 'Identical lists', '%.1f%%' % ident))):
        y = 2 - i
        ax2.barh(y, 100, height=0.34, color=GRID, edgecolor='none'); ax2.barh(y, v, height=0.34, color=BLUE, edgecolor='none')
        ax2.text(0, y + 0.27, lab, fontsize=6.4, color=INK2, va='bottom')
        ax2.text(100, y + 0.27, txt, fontsize=8, fontweight='bold', color=INK, va='bottom', ha='right')
    fig.text(xs[1] + 0.002, 0.27, 'Ten celestial bodies, excluding chart\nangles. Jaccard: aspects in both lists\ndivided by aspects in either list.\nTop-ranked: smallest deviation relative\nto the orb.', fontsize=5.6, color=INK2, va='top', linespacing=1.3)
    # 3: jeden aspekt v čase
    win = np.timedelta64(60, 'D').astype(object); m = (t >= st - win) & (t <= st + win)
    ax3 = fig.add_axes([xs[2] + 0.04, 0.275, 0.165, 0.22])
    ax3.plot(t[m], col('station_pair_binary')[m], color=MUTED, lw=1.1, drawstyle='steps-post')
    ax3.plot(t[m], col('station_pair_kernel')[m], color=BLUE, lw=1.5)
    ax3.set_ylim(-0.05, 1.3); ax3.set_yticks([0, 1]); ax3.set_ylabel('Strength', labelpad=1)
    ax3.xaxis.set_major_locator(mdates.MonthLocator()); ax3.xaxis.set_major_formatter(mdates.DateFormatter('%b'))
    ax3.set_xlabel('Jupiter square natal\nAscendant, 2027', fontsize=6.3, linespacing=1.3); _clean(ax3)
    ax3.text(0.02, 0.97, 'Binary', transform=ax3.transAxes, fontsize=6.3, color=INK2, va='top')
    ax3.text(0.98, 0.97, 'Continuous', transform=ax3.transAxes, fontsize=6.3, color=BLUE, va='top', ha='right', fontweight='bold')
    # 4: doporučení
    y = 0.705
    for head, body in (('Every orb', 'State the orb for every pair\nand aspect, with the Sun,\nthe Moon and the angles.'),
                       ('Two conventions', 'Report whether the result\nholds under two different\norb conventions.'),
                       ('Counts are not lists', 'The same number of aspects\ndoes not mean the same\naspects.')):
        n = body.count('\n') + 1
        h = 0.03 + 0.034 * n
        fig.add_artist(plt.Line2D([xs[3] + 0.004, xs[3] + 0.004], [y - h, y + 0.02], color=BLUE, lw=1.6))
        fig.text(xs[3] + 0.016, y, head, fontsize=7.3, fontweight='bold', color=INK, va='center')
        fig.text(xs[3] + 0.016, y - 0.03, body, fontsize=6.3, color=INK2, va='top', linespacing=1.3)
        y -= h + 0.05
    fig.add_artist(plt.Line2D([0.03, 0.97], [0.1, 0.1], color=GRID, lw=0.8))
    fig.text(0.03, 0.064, 'An aspect list is a product of the sky and of the orb convention.', fontsize=8, fontweight='bold', color=INK, va='center')
    fig.text(0.03, 0.026, 'This study does not test the validity of astrology.', fontsize=6.3, color=INK2, va='center')
    fig.text(0.97, 0.064, 'Hnilica, V. (2026). Same sky, different chart. Twelvera.', fontsize=6.3, color=INK2, va='center', ha='right')
    fig.text(0.97, 0.026, DOI_LINE, fontsize=6.3, color=INK2, va='center', ha='right')
    save(fig, 'graphical_abstract.png')


DOI_LINE = 'https://doi.org/10.5281/zenodo.24635142'

if __name__ == '__main__':
    fig1(); fig2(); fig3(); graphical_abstract()
