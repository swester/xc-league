# create file that sorts pilots based on
# xcontest-points from the last 2 seasons
#
# 28.11.2024, updated 04.12.2026 (season 2026: 2 years instead of 3)
# Stephanie Westerhuis

# input files
#############
# the rankings are read directly from the CCC league export
# (no manual preparation needed):
#   "Liga CCC Ranking <year>.xlsx"
#   sheets used: "PG Open", "PG Sport"
#   header in row 3 with (among others) the columns
#     Nachname  Vorname  Total Score  XContest ID
# the XContest ID is used as unique pilot ID
#
# usage:
#   python selektionen.py [folder containing the rankings]
# the rankings are excluded from git (personal data)

# python packages: pandas, openpyxl

import sys
from pathlib import Path

import pandas as pd

#####################################################

print("--- Running selections")

# folder containing the rankings (default: current folder)
folder = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(".")

# define years taken into consideration
y1 = 2026
y2 = y1-1

# specify factors
factor_sport = 1.07
factor_y1 = 1.0
factor_y2 = 0.5

# number of pilots written to the output file
n_out = 300

# names of files containing rankings
r1 = folder / f"Liga CCC Ranking {y1}.xlsx"
r2 = folder / f"Liga CCC Ranking {y2}.xlsx"


def read_class(ranking, sheet):
    """
    reads one class (sheet) of the CCC league export
    and returns the columns ID, Nachname, Vorname, score
    """
    df = pd.read_excel(ranking, sheet_name=sheet, header=2)
    # drop empty rows (e.g. the blank line below the header)
    df = df.dropna(subset=["XContest ID", "Total Score"])
    df = df.rename(columns={"XContest ID": "ID", "Total Score": "score"})
    df["ID"] = df["ID"].astype(int)
    return df[["ID", "Nachname", "Vorname", "score"]]


def read_and_combine_classes(ranking, factor_sport=1.07):
    """
    reads in ranking of a specific year
    and combines the open and sport category
    assumption: sport is a sub-class of open
    """

    print(f"--- Reading in: {ranking}")
    pg_open = read_class(ranking, "PG Open")
    pg_sport = read_class(ranking, "PG Sport")[["ID", "score"]]
    combined = pd.merge(pg_open, pg_sport,
            how='left',
            on="ID",
            suffixes=['_open', '_sport'])

    print(f"--- Apply factor for weighting sports class: {factor_sport}")
    combined["score_weighted"] = combined["score_sport"] * factor_sport
    combined["score_comb"] = combined[["score_open",
        "score_weighted"]].max(axis=1)

    return combined[["ID", "Vorname", "Nachname", "score_open",
            "score_sport", "score_comb"]]


# prepare two dataframes with rankings for each year
rdf1 = read_and_combine_classes(r1, factor_sport)
print(f"--- Apply factor for weighting current year: {factor_y1}")
rdf1["combo_weighted"] = rdf1["score_comb"] * factor_y1

rdf2 = read_and_combine_classes(r2, factor_sport)
print(f"--- Apply factor for weighting last year: {factor_y2}")
rdf2["combo_weighted"] = rdf2["score_comb"] * factor_y2

# combine yearly rankings
print(f"--- Combine rankings from {y1} and {y2}")
selections = pd.merge(rdf1,
        rdf2,
        how='outer',
        on=["ID"],
        suffixes=(f"_{y1}", f"_{y2}"))

# names: take the current year, fall back to last year
# (pilots who only flew last year)
for col in ["Vorname", "Nachname"]:
    selections[col] = selections[f"{col}_{y1}"].fillna(
            selections[f"{col}_{y2}"])
    selections = selections.drop(columns=[f"{col}_{y1}", f"{col}_{y2}"])

selections["sum"] = selections[[f"combo_weighted_{y1}",
        f"combo_weighted_{y2}"]].sum(axis=1)

selections_sorted = selections.sort_values(by="sum",
        ascending=False).reset_index(drop=True)
selections_sorted.insert(0, "Rang", selections_sorted.index + 1)

# order columns: rank, pilot, sum, then details per year
cols = ["Rang", "ID", "Vorname", "Nachname", "sum"]
for y in (y1, y2):
    cols += [f"score_open_{y}", f"score_sport_{y}",
             f"score_comb_{y}", f"combo_weighted_{y}"]
selections_sorted = selections_sorted[cols]

outfile = folder / f"selections_{y1}.xlsx"
selections_sorted.iloc[0:n_out].to_excel(outfile,
        index=False,
        float_format="%.2f")
print(f"--- Written top {n_out} to: {outfile}")
