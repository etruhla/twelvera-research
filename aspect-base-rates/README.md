# Base rates of planetary aspects, 1900–2100

Data, code and figures for the preprint *What Should Chance Look Like? Base
Rates of Planetary Aspects, 1900–2100, and False Positives in Aspect Studies*
(Vít Hnilica, Twelvera, November 2026),
https://doi.org/10.5281/zenodo.24633982.

The study computes how often each aspect between ten bodies occurred in
1900–2100 and simulates studies with no effect to measure the false-positive
rate under four baselines. It concerns the measurement of chance and does not
test the validity of astrology. No data about people are used.

## Contents

| Path | Content |
| --- | --- |
| `paper/` | Preprint PDF, the five figures of the paper, the variant of Figure 5 for the uniform 8° orb and the graphical abstract as PNG (300 dpi); `paper/vector/` holds the same images as SVG and PDF |
| `data/daily-positions-1900-2100.csv.gz` | 73,414 daily instants (UTC) with apparent geocentric ecliptic longitude of date (degrees) and speed (degrees per day) for ten bodies, JPL DE442s |
| `data/oe_vsechny_skoly.csv` | Observed and uniformly expected share of time in orb, ratio and bootstrap intervals for every pair, aspect and orb convention (`lilly` = moiety orbs, `u8` = uniform 8°/2°, `u3` = narrow 3°/1°; `major` = five major aspects, `all9` = with four minor aspects) |
| `data/oe_top20_lilly.csv` | Table 2 of the paper |
| `data/oe_lilly_engine_poradi.csv` | Sensitivity variant: overlapping windows assigned in a fixed order instead of to the nearest aspect |
| `data/dekady.csv` | Share of days in orb by decade, all pairs, aspects and conventions |
| `data/sun_mars_histogram.csv` | Sun–Mars angular separation in 1° bins (Figure 3) |
| `data/simulace_souhrn.csv` | Simulation summary by window length `W`, sample size `N`, orb convention and baseline `K1`–`K4` |
| `data/simulace_po_testech.csv` | False-positive share for each of the 225 tests |
| `data/simulace_top5.csv` | Table 4 of the paper |
| `data/simulace_k4.csv` | Follow-up simulation of three variants of the shuffled control (Supplementary Table S6) |
| `data/epizody_souhrn.csv`, `data/epizody_vybrane.csv` | Length of stay within orb and number of exact passes |
| `data/horizons_porovnani.csv` | Comparison of 100 instants × 10 bodies with JPL Horizons |
| `code/` | Analysis scripts (Python 3 with NumPy, SciPy, Matplotlib). Comments are in Czech. |
| `independent-check/` | Recomputation of the frequency tables with Skyfield (DE440s) and the Swiss Ephemeris, and its results |

## Notes on reproduction

The positions were produced by the proprietary chart engine of the Twelvera
application, which is not included. The daily positions are published in
`data/`, and the scripts in `independent-check/` recompute positions for the
same instants with public libraries (they read the instants from a binary
form of the daily set that holds the same values as the CSV). The hourly dataset used by the simulation
(1.76 million instants) is not included because of its size; it can be
recomputed with the same libraries for every full hour of 1900–2100.

The analysis scripts read binary intermediate files whose location is set by
the environment variable `STUDIE_A_DATA`. All random seeds are fixed in the
scripts.

The Swiss Ephemeris is licensed under the AGPL or a commercial licence; the
scripts call it and it is not distributed here.

## Licence

Data and documentation: CC BY 4.0. Code: MIT. See `LICENSE` in the repository
root.
