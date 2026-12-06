# Factual accuracy of language models in natal chart interpretation

Data, code and review records for

> Hnilica, V. (2026). *Factual Accuracy of Large Language Models in Natal Chart
> Interpretation: A Comparative Study of 23 Models.* Preprint, version 2.0.
> https://doi.org/10.5281/zenodo.24895363

Version 2.0 (December 2026) supersedes version 1.0
(https://doi.org/10.5281/zenodo.24615466, "… A Comparative Study of 22 Models").
All version 1 files are unchanged; version 2 adds files whose names end in
`-v2` and the folder `code/v2/` (see "Version 2 additions" below).

Author: Vít Hnilica, Twelvera, Czech Republic,
ORCID [0009-0000-9993-9648](https://orcid.org/0009-0000-9993-9648),
vit.hnilica@twelvera.com. Project page: https://twelvera.com/research

The study asks whether a natal chart reading written by a language model agrees
with the chart it describes. It does not address the validity of astrology.
For 40 synthetic births, 23 models wrote readings under five input conditions
(P0 birth data only, P1 chart table, P2 table with row identifiers, P3 richer
engine data, P4 engine data with a proprietary glossary and rules). An
automatic detector compared stated signs, houses and aspects with the reference
chart, and a sample of its flags was reviewed by hand.

## Contents

```text
paper/    The preprint, version 1 (factual-accuracy-llm-natal-charts.pdf) and
          version 2 (factual-accuracy-llm-natal-charts-v2.pdf), identical to
          the Zenodo versions, and the version 2 graphical abstract (PNG).
data/     Births, prompts and the readings themselves.
results/  Per-reading detector output and the aggregated tables.
review/   Manual classification of detector flags and of unflagged readings.
code/     Scripts that produced the requests, the detector output, the
          statistics, the tables and the figures.
```

### data/

| File | Content |
| --- | --- |
| `births.json` | The 40 synthetic births (B01–B40) with the reference chart computed by the Twelvera engine on the JPL DE442s ephemeris. 28 births have a known time, 12 do not (`timeKnown`). No real person is included. |
| `inputs-p0-p3.json.gz` | The system prompt and the user message for each birth in conditions P0–P3. |
| `readings-p0-p3.jsonl.gz` | 10,676 response records for conditions P0–P3, one JSON object per line: `cid`, `model`, `cond`, `birth`, `lang`, `rep`, `part`, `truncated`, `text`, `meta`. Includes resubmissions with a higher output limit (`cid` prefixed `x16000-` or `x32000-`) and the multilingual check (`part` = `lang`). |
| `readings-multilingual-raw.jsonl.gz` | Raw provider responses of the multilingual check for the open-weight models. |
| `response-versions.json` | Model identifiers, provider pins and system fingerprints as returned by the providers. |

### results/

`readings.csv` has one row per planned reading (11,640 rows, all five
conditions). Column names are Czech, as produced by the original scripts:

| Column | Meaning |
| --- | --- |
| `cid` | Reading id: `main-<model>-<condition>-<birth>-en-r<repetition>`. |
| `model`, `provider` | Model identifier and the API it was called through. |
| `cond`, `birth`, `rep` | Condition P0–P4, birth B01–B40, repetition 1–3. |
| `cas` | 1 if the birth time is known, 0 if not. |
| `zdroj` | Which response was analysed: `prvni` (first request), `x16000` or `x32000` (resubmission with that output limit). |
| `stav` | `ok` (complete reading), `nedokonceno` (limit reached with no visible text), `useknuto` (truncated), `prazdne` (empty). Only `ok` rows are analysed. |
| `slov` | Word count. |
| `znameni`, `znameni_chyba` | Sign statements about planets and the node: number checked, number contradicting the chart. |
| `znam_uhly`, `znam_uhly_chyba` | The same for the signs of the Ascendant and Midheaven. |
| `dum`, `dum_chyba` | House statements: checked, contradicting. |
| `aspekt`, `aspekt_chyba` | Aspect statements: checked, not present in the reference aspect list. |
| `zakazane` | For births without a time: statements about houses, the Ascendant or the Midheaven, which the prompt told the model not to make. |
| `nalez` | 1 if the reading has at least one detector flag. |

The other files are aggregates of `readings.csv`:
`flagged-by-model-and-condition.csv` (shares of flagged readings with Wilson
intervals; `podminka` = condition, `podil` = share, `ci_dolni`/`ci_horni` =
interval bounds, `tvrzeni` = statements, `chybna_tvrzeni` = flagged statements),
`paired-comparisons.csv` (McNemar tests between conditions with Holm
correction), `birth-level-tests.csv` (sign tests with the birth as the unit),
`tokens-and-cost.csv` (requests, tokens and estimated cost),
`multilingual-check.csv` (citation check in eight languages), and
`tables-stats.csv` and `tables-manual.csv` (the numbers behind the tables in
the paper).

A detector flag is not the same as an error. See `review/` and Section 2 and
Appendix F of the paper.

### review/

`flag-classification.json` holds the manual classification of 194 detector
flags in two sets (`vzorek`): `nahodny_100`, a random sample of 100 flags from
all models, and `velke_94`, every flag in conditions P1–P4 for the 11 selected
models. `label` is one of `basic_error` (wrong sign, house or aspect),
`minor` (for example an aspect slightly outside the orb used here),
`detector_false_positive`, `derived_error` and `duplicate`. `posudek_puvodni`
is the original Czech note.

`unflagged-30.json` holds the review of 30 readings without any flag.
`kat` is `bez_chyby` (no error), `drobna` (minor), `odvozena_chyba` or
`odvozena_nepresna` (an error or imprecision in a derived statement, such as
dispositors or element counts), or `nejednoznacne` (ambiguous). Notes are in
Czech.

### code/

Python scripts and one Go source file (`generate_births.go.txt`, which needs
the Twelvera engine and is included for documentation only). Comments are in
Czech. The scripts are published as they were run; paths refer to the original
working layout and need adjusting before a rerun. `swisseph_check.py` compares
the reference charts with the Swiss Ephemeris and can be run independently.

`make_requests.py` shows an output limit of 8,000 tokens, the value used for
the first batches. Three models added on 25 November 2026 (GPT-6.2 Sol,
GPT-6.1 Terra, GPT-5.6 Terra) were submitted with 16,000; the limits actually
used are listed in Appendix D of the paper and echoed in the stored responses.

## Version 2 additions

Generated on 6 December 2026. Version 2 adds Prelude 9B, an open-weight base
model (not instruction-tuned) run locally, in conditions P0–P3 and in the
multilingual check, and GPT-6 Luna in P3, P4 and the multilingual check.
Section 2.10 of the paper describes how the base model was prompted.

| File | Content |
| --- | --- |
| `data/readings-v2.jsonl.gz` | 880 response records in the format of `readings-p0-p3.jsonl.gz`: 620 for Prelude 9B (`meta` holds the full prompt, the raw output, the stop reason, token counts and seconds; `text` is the output cut back to its last complete sentence) and 260 for GPT-6 Luna (P3 and multilingual; `meta` holds the response id, status and usage). GPT-6 Luna P4 readings are not included. |
| `results/readings-v2.csv` | Per-reading detector output for the new main-experiment readings (720 rows, including GPT-6 Luna P4), same columns as `readings.csv`. `stav` = `kratky` marks a Prelude 9B reading shorter than 150 words after trimming, which is not analysed. |
| `results/tables-stats-v2.csv` | Per model and condition, all 23 models: flagged known-time readings with Wilson intervals, claims, cost, requested and completed readings, words, prohibited statements. |
| `results/birth-level-tests-v2.csv` | Birth-level permutation tests for all models, with Holm adjustment recomputed over the larger families. |
| `results/multilingual-check-v2.csv` | Citation check in eight languages for the two added models (version 1 rows are in `multilingual-check.csv`). |
| `results/tokens-and-cost-v2.csv` | Tokens, cost and (Prelude 9B) generation time for the new runs. |
| `review/flag-classification-v2.json` | The 4 GPT-6 Luna P3/P4 flags added to Set 2 (P4 sentences withheld) and Set 3, a random sample of 20 Prelude 9B flags with context. |
| `code/v2/` | Scripts of the version 2 runs and analysis: `prompt.py` and `run.py` (Prelude 9B through Ollama), `luna.py` (GPT-6 Luna through the Responses API; the key is read from the environment), `detektor.py` and `jazyky.py` (the version 1 detector and multilingual check, unchanged in logic), `prelude_texty.py`, `luna_texty.py`, `nove_jazyky_tokeny.py`, `stats_v2.py`, `supp_v2.py`, `figures_v2.py`, `ga_v2.py`. Rerun on the version 1 data, they reproduce every version 1 result. |

## What is not included

The condition P4 input contains the proprietary Twelvera glossary and
interpretation rules. That input and the P4 readings are not published.
Per-reading detector results for P4 are in `results/readings.csv`.

## Notes on the readings

The readings are outputs of third-party language models, collected in
November and December 2026 through the providers' APIs (Prelude 9B: generated locally). They are published for research
and verification. Astrological statements in them are not advice.

## Licence

Data, review records and documentation: CC BY 4.0. Code: MIT. The preprint is
licensed as stated on its Zenodo record. See `LICENSE` in the repository root.

## How to cite

Please cite the preprint above. If you use the data, add the URL of this
repository.
