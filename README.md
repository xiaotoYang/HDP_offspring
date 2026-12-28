# Long-term health outcomes in offspring of mothers with hypertensive disorders of pregnancy

Analysis code for a retrospective electronic health record (EHR) study of pediatric outcomes after maternal hypertensive disorders of pregnancy. Two exposed cohorts are each compared with children of mothers who had neither condition:

| Folder | Exposed group |
|---|---|
| `PE_updated/` | Mother had preeclampsia (PE) |
| `GEST_updated/` | Mother had gestational hypertension (GH) without preeclampsia |


## Data availability

**This repository contains no patient data.** The EHR data cannot be shared here. Small synthetic input files are provided in `synthetic_data/` so that the code can be tested. All notebook outputs have been cleared, and `.gitignore` excludes all other data files, tables and figures. Please clear notebook outputs before committing any changes.

## Setup

The versions in `requirements.txt` were used with Python 3.11.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Running the analysis

Run the notebooks in numerical order, with the cohort folder as the working directory. Each notebook reads files written by the previous one. **Run PE notebook 1 before starting the GH cohort**, because GH uses two of its outputs.

| Notebook | Purpose | Main output |
|---|---|---|
| `1.Preprocessing` | Apply maternal exclusions, define cases and controls, derive covariates and follow-up | `demo_combinedPre.csv` (PE), `demo_combinedGhyn.csv` (GH) |
| `2.get_full_data_clean` | Exclude children with selected congenital or chromosomal anomalies; derive disease flags and age at first diagnosis | `full_data_filtered.csv` |
| `3.propensity_score_matching_df_clean_updated` | 1:1 propensity score matching and balance checks | `matched_demo_filtered_new.csv`, `balance_summary.csv` |
| `4.survival_analysis_and_odds_ratio_clean_final` | Log-rank tests | `logrank_pvalues_qvalues.csv` |
| `5.Hazard_ratio_calculation_final` | Cox models | `results_pree.csv` (PE), `results_gest.csv` (GH) |

### Try it with synthetic data

`synthetic_data/` holds randomly generated versions of all the input files except the two that PE notebook 1 creates. No patient data were used to make them, and the parameters are made up, so **the results have no clinical meaning** and will not match the paper.

From the repository root (`-n` avoids overwriting existing files):

Executed copies are saved in `executed/`, leaving the original notebooks unchanged. To regenerate the files, run `python make_synthetic_data.py`.

### Input files

Place these in the matching cohort folder:

| File | PE | GH | Content |
|---|:-:|:-:|---|
| `pair.csv` | ✓ | | Mother-child pairs, delivery and pregnancy start dates, child sex, PE and GH indicators |
| `Diagnoses_pair.csv` | ✓ | | Maternal diagnosis codes, used for exclusions |
| `Demographic_pair.csv` | ✓ | ✓ | Maternal date of birth, race (3-digit ZIP, `Zip3`, is optional and not used in any analysis) |
| `EncounterPre.csv`, `DiagnosePre.csv` | ✓ | | Encounters and diagnoses, children in the PE group |
| `EncounterGHYN.csv`, `DiagnoseGHYN.csv` | | ✓ | Encounters and diagnoses, children in the GH group |
| `EncounterControl.csv`, `DiagnoseControl.csv` | ✓ | ✓ | Encounters and diagnoses, control children |
| `pair_clean.csv`, `demo_followupControl.csv` | | ✓ | Copy from `PE_updated/` after running PE notebook 1 |

In `matched_demo_filtered_new.csv`, gestational age and maternal age are standardized. Use `full_data_filtered.csv` for the original units.
