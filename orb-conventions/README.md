# Orb conventions and the aspect list

Data, code and figures for the preprint *Same Sky, Different Chart: How Orb
Conventions Change the Aspect List, and What a Continuous Model of Aspect
Strength Does and Does Not Repair* (Vít Hnilica, Twelvera, November 2026),
https://doi.org/10.5281/zenodo.24635142.

The study measures how much the list of major aspects in a chart depends on
the orb convention, for 20,000 synthetic births and nine conventions, and how
continuous models of aspect strength change the agreement and the behaviour
of transits in time. It concerns what software computes and does not test the
validity of astrology. No data about real people are used.

## Contents

| Path | Content |
| --- | --- |
| `paper/` | Preprint PDF, the three figures of the paper and the graphical abstract as PNG (300 dpi); `paper/vector/` holds the same images as SVG and PDF |
| `data/synthetic-births-positions.csv.gz` | The 20,000 synthetic births: instant (UTC), place, apparent geocentric ecliptic longitude of date (degrees) and speed (degrees per day) for ten bodies, Ascendant and Midheaven, JPL DE442s |
| `data/sky-2027-10min.csv.gz` | Longitudes and speeds of the ten bodies for 2027 in steps of 10 minutes (52,560 instants), used for the transit analysis |
| `data/mesta-200.csv` | The 200 largest populated places from GeoNames (geonames.org, CC BY 4.0) from which birth places were drawn |
| `data/pocty_aspektu.csv` | Number of aspects per chart under each convention (Table 1) |
| `data/matice_shody.csv`, `data/matice_jaccard_no_axes.csv`, `data/matice_jaccard_with_axes.csv` | Agreement between every pair of conventions (`no_axes` = ten bodies, `with_axes` = with Ascendant and Midheaven) |
| `data/sweep_shoda.csv` | Agreement between two uniform orbs from 1° to 10° |
| `data/rozpad_typ_dvojice.csv` | Disagreements by group of pairs |
| `data/top_aspekty.csv` | Agreement on the top-ranked aspects |
| `data/modely_sily.csv` | Weighted agreement and rank correlation under the strength models |
| `data/hypotezy_d4.json` | Values used to evaluate hypotheses H1–H3 |
| `data/d5_souhrn.json`, `data/d5_vybrany_horoskop.csv`, `data/d5_stanice_udalosti.csv` | Transit analysis for 50 charts in 2027: summary, the series of the chart shown in Figure 3 and the events near planetary stations |
| `code/` | Analysis scripts (Python 3 with NumPy, SciPy, Matplotlib). Comments are in Czech. |

Conventions in the files: `L` moiety orbs, `F2`–`F10` uniform orbs, `AD` orbs
by aspect, `AD+L` the same with wider orbs for the Sun and Moon, `FAS` the
recommendation of the Faculty of Astrological Studies as reported in the
literature.

## Notes on reproduction

The positions were produced by the proprietary chart engine of the Twelvera
application, which is not included. Both position files are published in
`data/`, so every result can be recomputed from them without the engine:

    python3 code/analyza_d4.py data/synthetic-births-positions.csv.gz out/
    python3 code/analyza_d5.py data/synthetic-births-positions.csv.gz data/sky-2027-10min.csv.gz out/

`code/obrazky.py` draws the figures and `code/tables.py` builds the tables of
the paper and checks every number quoted in its text. They keep the working
layout of the study: `obrazky.py` expects the result files in its own folder
and `tables.py` one folder above it, so copy the files from `data/` (or
`out/`) accordingly. The random seed of the sample (20261125)
was fixed.

## Licence

Data and documentation: CC BY 4.0. Code: MIT. See `LICENSE` in the repository
root. `data/mesta-200.csv` is derived from GeoNames (CC BY 4.0).
