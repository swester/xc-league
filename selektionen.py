# create file that sorts pilots based on 
# xcontest-points from the last 3 seasons
#
# 28.11.2024
# Stephanie Westerhuis

# prepare xlsx
##############
# the file has only two pages: "open", "sport"
# remove empty lines at top
# mandatory column names:
#   Nachname Vorname score ID
#   Hans     Joggel  17    34958
# link into folder (exclude rankings from git)
#  path on current laptop:
#  /mnt/c/Users/c7071050/Seafile/SHV/XC-Liga/2026/Liga_CCC_Ranking_2025.xlsx

# python packages
# current python env:
#   conda activate liga 

import numpy as np
import pandas as pd
import ipdb

#####################################################

print("--- Running selections")

# define years taken into consideration
y1 = 2025
y2 = y1-1
y3 = y1-2

# specify factors
factor_sport = 1.07
factor_y1 = 1.0
factor_y2 = 0.6
factor_y3 = 0.3

# names of files containing rankings
r1 = f"Liga_CCC_Ranking_{y1}.xlsx"
r2 = f"Liga_CCC_Ranking_{y2}.xlsx"
r3 = f"Liga_CCC_Ranking_{y3}.xlsx"

def read_and_combine_classes(ranking, factor_sport = 1.07):
    """
    reads in ranking of a specific year
    and combines the open and sport category
    assumption: sport is a sub-class of open
    """

    print(f"--- Reading in: {ranking}")
    pg_open = pd.read_excel(ranking,
            sheet_name="open")[["ID","Nachname","Vorname","score"]]
    pg_sport = pd.read_excel(ranking,
            sheet_name="sport")[["ID","score"]]
    combined = pd.merge(pg_open, pg_sport,
            how='left',
            on="ID",
            suffixes=['_open','_sport'])
    combined.fillna({'score_sport': 0})
    
    print(f"--- Apply factor for weighting sports class: {factor_sport}")
    combined["score_weighted"] = combined["score_sport"] * factor_sport
    combined["score_comb"] = combined[["score_open",
        "score_weighted"]].max(axis=1)

    return combined[["ID","Vorname","Nachname","score_open",
            "score_sport", "score_comb"]]

# prepare three dataframes with rankings for each year
rdf1 = read_and_combine_classes(r1)
print(f"--- Apply factor for weighting current year: {factor_y1}")
rdf1["combo_weighted"] = rdf1["score_comb"] * factor_y1

rdf2 = read_and_combine_classes(r2)
print(f"--- Apply factor for weighting last year: {factor_y2}")
rdf2["combo_weighted"] = rdf2["score_comb"] * factor_y2

rdf3 = read_and_combine_classes(r3)
print(f"--- Apply factor for weighting two years ago: {factor_y3}")
rdf3["combo_weighted"] = rdf3["score_comb"] * factor_y3

#combine yearly rankings
print(f"--- Combine rankings from {y1} and {y2}")
selections = pd.merge(rdf1,
        rdf2.drop(columns=["Vorname","Nachname"]),
        how='outer',
        on=["ID"],
        suffixes=(f"_{y1}", f"_{y2}"))

print(f"--- Add ranking from {y3}")
rdf3 = rdf3.drop(columns=["Nachname", "Vorname"])
rdf3 = rdf3.rename(columns={"score_open": f"score_open_{y3}",
                     "score_sport": f"score_sport_{y3}",
                     "score_comb": f"score_comb_{y3}",
                     "combo_weighted": f"combo_weighted_{y3}"})

selections = selections.merge(rdf3,
        how='outer',
        on=["ID"])


#ipdb.set_trace()
selections["sum"] = selections[[f"combo_weighted_{y1}",
        f"combo_weighted_{y2}",
        f"combo_weighted_{y3}"]].sum(axis=1)

selections_sorted = selections.sort_values(by="sum",
        ascending=False)

selections_sorted.iloc[0:300].to_excel("selections.xlsx",
        float_format="%.2f")





