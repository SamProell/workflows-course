#!/usr/bin/env python3
import argparse
import time

import numpy as np
import pandas as pd
import pymc as pm


# Use this fit unchanged throughout the exercise.
def fit(gene, is_cohort, score, cohort):
    is_cohort, score = np.asarray(is_cohort, dtype=float), np.asarray(score, dtype=float)
    n_cohort = int(is_cohort.sum())

    with pm.Model():
        baseline = pm.Normal("baseline")
        difference = pm.Normal("difference")
        pm.Normal("score", baseline + difference * is_cohort, pm.HalfNormal("sigma"), observed=score)
        draws = pm.sample(500, tune=500, chains=4, cores=1, random_seed=42, progressbar=False)

    lower, median, upper = np.quantile(draws.posterior["difference"].values, [0.025, 0.5, 0.975])
    return dict(gene=gene, cohort=cohort, n_luad=len(score) - n_cohort, n_cohort=n_cohort,
                lower=lower, median=median, upper=upper)

parser = argparse.ArgumentParser()
parser.add_argument("cohort", type=str, help="Cohort's OncotreeCode")
parser.add_argument("genes", nargs='+', type=str, help="Any Genes to include")

# GENES = ("KRAS", "PIK3CA")
# COHORT = "BRCA"

if __name__ == "__main__":
    args = parser.parse_args()
    COHORT = args.cohort
    GENES = args.genes

    models = pd.read_csv("../data/Model.csv", sep=",")
    models = models[["ModelID", "OncotreeCode"]]
    models: pd.DataFrame = models.query(f"OncotreeCode in ('LUAD', '{COHORT}')")

    effects = pd.read_csv("../data/CRISPRGeneEffect.csv", sep=",", index_col=0)
    effects.columns = [label.partition(" (")[0] for label in effects.columns]
    effects = effects[list(GENES)]
    for col in effects.columns:
        effects[col] = pd.to_numeric(effects[col], errors="coerce")

    data: pd.DataFrame = models.merge(
        effects, left_on="ModelID", right_index=True, validate="1:1"
    )

    long_data = data.melt(
        id_vars=(
            "ModelID",
            "OncotreeCode",
        ),
        value_vars=GENES,
        var_name="gene",
        value_name="score",
    )
    long_data = long_data.dropna(subset=["score", "OncotreeCode"])

    tick = time.perf_counter()
    results = []
    for gene, df in long_data.groupby("gene"):
        is_cohort = df["OncotreeCode"].eq(COHORT).astype(int)
        results.append(fit(gene, is_cohort, df["score"], COHORT))
    tock = time.perf_counter()
    print("Elapsed time:", tock - tick)

    pd.DataFrame(results).to_csv(f"compare_dependency-{COHORT}.tsv", sep="\t")

