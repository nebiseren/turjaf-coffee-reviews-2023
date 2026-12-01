#!/usr/bin/env python3
"""Redraw the five manuscript figures from archived title-audited numeric outputs."""
import argparse
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
FORMS = ["whole_bean", "ground", "instant", "capsules_pods", "ready_drink"]
LABELS = ["Whole bean", "Ground", "Instant", "Capsules/pods", "Ready-to-drink"]
OUTCOMES = ["freshness", "packaging", "sensory"]
OUTLABELS = ["Freshness", "Packaging", "Sensory (taste/aroma)"]

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--input", type=Path, default=ROOT / "results_2026-11-28_title_audit")
    p.add_argument("--out", type=Path, default=ROOT / "figures_reproduced")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    rates = pd.read_csv(a.input / "corrected_review_product_rates.csv")
    counts = pd.read_csv(a.input / "corrected_sample_and_low_ratings.csv")
    if (counts.n_reviews.sum(), counts.n_products.sum(), counts.n_low.sum()) != (784408, 16773, 136261):
        raise ValueError("Expected the final title-audited cohort")
    sen = pd.read_csv(a.input / "minimum_reviews_sensitivity_low_rating.csv")
    boot = pd.read_csv(a.input / "product_cluster_bootstrap_2000.csv")
    mod = pd.read_csv(a.input / "adjusted_model_main_terms.csv")
    if not boot.reps.eq(2000).all():
        raise ValueError("Expected 2,000 bootstrap replicates")
    x = np.arange(len(FORMS))
    plt.rcParams.update({"font.size": 10, "axes.spines.top": False, "axes.spines.right": False, "svg.fonttype": "none"})
    def finish(fig, ax, name, ylabel=None, categories=True):
        if categories:
            ax.set_xticks(x, LABELS, rotation=12, ha="right")
        if ylabel:
            ax.set_ylabel(ylabel)
        fig.tight_layout()
        for ext in ("svg", "png"):
            fig.savefig(a.out / (name + "." + ext), dpi=300, bbox_inches="tight")
        plt.close(fig)
    def ordered(df, outcome):
        return df.loc[df.outcome.eq(outcome)].set_index("format").loc[FORMS]
    def grouped(ax, values, labels, width):
        colors = ["white", "0.45", "0.75"]
        hatches = ["///", "", "..."]
        for j, (v, lab) in enumerate(zip(values, labels)):
            ax.bar(x + (j - (len(values)-1)/2)*width, v, width, label=lab,
                   color=colors[j], edgecolor="black", hatch=hatches[j], linewidth=.7)
        ax.legend(frameon=False)
    g = ordered(rates, "low_rating")
    fig, ax = plt.subplots(figsize=(8, 4.5))
    grouped(ax, [100*g.review_weighted, 100*g.product_weighted], ["Review-weighted", "Product-weighted"], .35)
    finish(fig, ax, "figure_1_low_rating_weights", "1–2-star reviews (%)")
    fig, ax = plt.subplots(figsize=(8, 4.5))
    grouped(ax, [sen.loc[sen.min_reviews.eq(n)].set_index("format").loc[FORMS, "difference_pp"]
                 for n in (1, 5, 10)], ["At least 1 review", "At least 5 reviews", "At least 10 reviews"], .25)
    ax.axhline(0, color="black", linewidth=.8)
    finish(fig, ax, "figure_2_minimum_review_thresholds", "Product minus review weighting (pp)")
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    f = ["ground", "instant", "ready_drink", "whole_bean"]
    m = mod.set_index("term").loc(["C(coffee_form)[T." + k + "]" for k in f]]
    y = np.arange(len(f))
    orr = m.odds_ratio.to_numpy()
    ax.errorbar(orr, y, xerr=[orr-m.OR_lo.to_numpy(), m.OR_hi.to_numpy()-orr],
                fmt="o", color="black", capsize=3)
    ax.axvline(1, color="0.4", linestyle="--")
    ax.set_yticks(y, [LABELS[FORMS.index(k)] for k in f])
    ax.invert_yaxis()
    ax.set_xlabel("Adjusted odds ratio vs capsules/pods (95% CI)")
    finish(fig, ax, "figure_3_adjusted_odds_ratios", categories=False)
    fig, ax = plt.subplots(figsize=(8, 4.5))
    grouped(ax, [100*ordered(rates, k).review_weighted for k in OUTCOMES], OUTLABELS, .25)
    finish(fig, ax, "figure_4_review_weighted_matches", "Lexical matches (%)")
    fig, ax = plt.subplots(figsize=(8, 4.5))
    for j, k in enumerate(OUTCOMES):
        b = ordered(boot, k)
        v = 100*b.product_weighted.to_numpy()
        lo = 100*b.product_CI_lo.to_numpy()
        hi = 100*b.product_CI_hi.to_numpy()
        ax.errorbar(x+(j-1)*.20, v, yerr=[v-lo, hi-v], fmt=["o","s","^"][j],
                    color=["black","0.4","0.65"][j], capsize=3, label=OUTLABELS[j])
    ax.legend(frameon=False)
    finish(fig, ax, "figure_5_product_weighted_matches", "Lexical matches (%) with 95% CI")

if __name__ == "__main__":
    main()
