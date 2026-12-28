"""Generate small, fully synthetic input files for testing the notebooks.

Every value is drawn from a random number generator using made-up parameters.
No patient data are read, and results from these files have no clinical meaning.

Usage: python make_synthetic_data.py    (writes to synthetic_data/)
"""
from pathlib import Path

import numpy as np
import pandas as pd

SEED = 42
N_CHILDREN = {"Pre": 300, "GHYN": 300, "Control": 1200}
OUT = Path(__file__).resolve().parent / "synthetic_data"

# Outcome: (ICD-10 code, paired ICD-9 code)
OUTCOMES = {
    "Anemia": ("D50.9", "280.9"),
    "Anxiety or panic disorders": ("F41.9", "300.00"),
    "Asthma": ("J45.909", "493.90"),
    "Cardiovascular conditions": ("I49.9", "427.9"),
    "Conduct disorders": ("F91.9", "312.9"),
    "Developmental delays": ("F80.9", "315.39"),
    "Eating disorders": ("F50.9", "307.50"),
    "Epilepsy or convulsions": ("R56.9", "780.39"),
    "GI conditions": ("K52.9", "558.9"),
    "Joint disorders": ("M24.9", "718.90"),
    "Pain conditions": ("R10.9", "789.00"),
    "Sleep disorders": ("G47.9", "780.50"),
    "Weight Loss": ("R63.4", "783.21"),
    "ADHD": ("F90.9", "314.01"),
    "Obesity/overweight": ("E66.9", "278.00"),
    "Pervasive developmental disorders": ("F84.0", "299.00"),
}
BASE_RATE = 0.05  # diagnoses per child-year, the same for every outcome
# Arbitrary choice: every other outcome gets a hazard ratio of 2, the rest 1.
TRUE_HR = {d: 2.0 if i % 2 == 0 else 1.0 for i, d in enumerate(OUTCOMES)}

rng = np.random.default_rng(SEED)


def fmt(dates):
    """Date format used by the EHR extracts."""
    return dates.strftime("%m/%d/%Y %H:%M")


def make_pairs():
    """One mother and one child per row, plus the mothers' demographics."""
    group = np.repeat(list(N_CHILDREN), list(N_CHILDREN.values()))
    n = len(group)
    exposed = group != "Control"
    delivery = pd.Timestamp("2012-01-01") + pd.to_timedelta(rng.integers(0, 2500, n), "D")
    gest_days = np.clip(rng.normal(np.where(exposed, 266, 273), 12), 170, 294).astype(int)
    mother_age_days = (np.clip(rng.normal(30, 5, n), 18, 48) * 365.25).astype(int)
    mother_id = [f"SYN_M{i:05d}" for i in range(n)]

    pair = pd.DataFrame({
        "DeID_PatientID": mother_id,
        "DeID_PatientID_Baby": [f"SYN_C{i:05d}" for i in range(n)],
        "DeID_Delivery_Date": delivery.strftime("%Y-%m-%d"),
        "DeID_PREG_START_DATE": (delivery - pd.to_timedelta(gest_days, "D")).strftime("%Y-%m-%d"),
        "BABY_SEX": rng.choice(["MALE", "FEMALE", "UNKNOWN"], n, p=[0.495, 0.495, 0.01]),
        "preeclampsia": (group == "Pre").astype(int),
        "gestational_hypertension": (group == "GHYN").astype(int),
    })
    demographics = pd.DataFrame({
        "DeID_PatientID": mother_id,
        "DeID_DOB": fmt(delivery - pd.to_timedelta(mother_age_days, "D")),
        "RaceName": rng.choice(["Caucasian", "African American", "Asian", "Other"], n,
                               p=[0.55, 0.15, 0.15, 0.15]),
    })
    return pair, demographics, group


def make_maternal_diagnoses(pair):
    """Routine delivery code for all; about 3% also get an exclusion code."""
    codes = np.where(rng.random(len(pair)) < 0.03,
                     rng.choice(["O24.011", "O99.330", "N18.9", "M32.9"], len(pair)), "")
    routine = pd.DataFrame({"DeID_PatientID": pair["DeID_PatientID"], "TermCodeMapped": "O80"})
    excluded = pd.DataFrame({"DeID_PatientID": pair["DeID_PatientID"], "TermCodeMapped": codes})
    return pd.concat([routine, excluded[codes != ""]], ignore_index=True)


def make_child_records(children, group):
    """Encounters and diagnoses for one group of children."""
    encounters, diagnoses = [], []

    def add_visit(child, birth, day, codes):
        enc_id = f"SYN_E_{group}_{len(encounters):06d}"
        encounters.append((child, enc_id, birth + pd.Timedelta(days=int(day))))
        diagnoses.extend((child, enc_id, code) for code in codes)

    for child, birth in zip(children["DeID_PatientID_Baby"],
                            pd.to_datetime(children["DeID_Delivery_Date"])):
        follow_up = rng.integers(365, 3650)
        # Birth, a few routine visits, and the last visit, which ends follow-up
        for day in [0, *rng.integers(1, follow_up, 3), follow_up]:
            add_visit(child, birth, day, [rng.choice(["Z00.129", "J06.9", "R11.10"])])
        # About 1% have a congenital anomaly, which notebook 2 excludes
        if rng.random() < 0.01:
            add_visit(child, birth, 1, ["Q21.0"])
        # First diagnosis of each outcome follows an exponential distribution
        for outcome, codes in OUTCOMES.items():
            rate = BASE_RATE * (TRUE_HR[outcome] if group != "Control" else 1)
            day = int(rng.exponential(365.25 / rate)) + 1
            if day <= follow_up:
                add_visit(child, birth, day, codes)

    enc = pd.DataFrame(encounters, columns=["DeID_PatientID", "DeID_EncounterID", "DeID_AdmitDate"])
    enc["DeID_AdmitDate"] = fmt(pd.DatetimeIndex(enc["DeID_AdmitDate"]))
    diag = pd.DataFrame(diagnoses, columns=["DeID_PatientID", "DeID_EncounterID", "TermCodeMapped"])
    return enc, diag


def main():
    pe, gest = OUT / "PE_updated", OUT / "GEST_updated"
    pair, demographics, group = make_pairs()
    files = {
        pe / "pair.csv": pair,
        pe / "Diagnoses_pair.csv": make_maternal_diagnoses(pair),
    }
    folders = {"Pre": [pe], "GHYN": [gest], "Control": [pe, gest]}
    for name, targets in folders.items():
        enc, diag = make_child_records(pair[group == name], name)
        for folder in targets:
            files[folder / f"Encounter{name}.csv"] = enc
            files[folder / f"Diagnose{name}.csv"] = diag
    for folder in (pe, gest):
        folder.mkdir(parents=True, exist_ok=True)
        files[folder / "Demographic_pair.csv"] = demographics
    for path, table in files.items():
        table.to_csv(path, index=False)
        print(f"{path.relative_to(OUT.parent)}: {len(table)} rows")


if __name__ == "__main__":
    main()
