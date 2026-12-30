"""
04_ops_analysis_and_manager.py
------------------------------
Module 2 — Operations Analysis & Management:
  1. SPC Control Charts: Xbar-R chart (dynamic balance residual, n=5) with OOC flags
     & p-chart (Hi-Pot/winding defect proportion) split by Day vs. Night shift
  2. Process Capability: Cp, Cpk, Pp, Ppk vs. spec [LSL=2.0, USL=12.0 mg-mm]
  3. Statistical Hypothesis Tests (scipy.stats):
       - Welch two-sample t-test (Day vs. Night defect rate)
       - One-way ANOVA (Breakdown minutes across Shift x Drift Regime)
       - Chi-Square test of independence (Failure Code vs. Shift)
  4. FMEA RPN Pareto (12 failure modes, before vs. after Poka-Yoke)
  5. Kingman's Queueing Approximation (G/G/1 wait time curve) & Little's Law (WIP = TH x LT)
  6. Reliability: MTBF, MTTR, Failure Pareto & Shift Labor Mix (Perm / Flex / OT)

Outputs:
  - outputs/charts/02_ops_spc_capability_anova.png (300 DPI)
  - outputs/charts/03_ops_fmea_kingman_reliability.png (300 DPI)
  - outputs/results/ops_*.csv & summary_ops.json
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "outputs" / "results"
CHARTS_DIR = ROOT / "outputs" / "charts"

NAVY = "#1B365D"
TEAL = "#0D9488"
AMBER = "#D97706"
CORAL = "#DC2626"
BLUE = "#3B82F6"
SLATE = "#64748B"
BG_LIGHT = "#F8FAFC"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "axes.titlesize": 11,
        "axes.titleweight": "bold",
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.8,
        "grid.color": "#E2E8F0",
        "grid.linewidth": 0.6,
    }
)


def compute_spc_and_capability(pl_df: pd.DataFrame) -> dict:
    """Computes Xbar-R (n=5), p-chart, and Cp/Cpk/Pp/Ppk on dynamic balance residual."""
    sub_cols = ["bal_s1_mgmm", "bal_s2_mgmm", "bal_s3_mgmm", "bal_s4_mgmm", "bal_s5_mgmm"]
    mat = pl_df[sub_cols].to_numpy()
    xbars = mat.mean(axis=1)
    ranges = mat.max(axis=1) - mat.min(axis=1)

    # Subgroup size n=5 SPC constants
    A2, D3, D4, d2 = 0.577, 0.0, 2.114, 2.326

    # Calibrate Phase I baseline control limits on first 60 days (120 shifts, pre-drift)
    xbar_cl = float(xbars[:120].mean())
    r_cl = float(ranges[:120].mean())
    xbar_ucl = xbar_cl + A2 * r_cl
    xbar_lcl = xbar_cl - A2 * r_cl
    r_ucl = D4 * r_cl
    r_lcl = D3 * r_cl

    ooc_rule1 = (xbars > xbar_ucl) | (xbars < xbar_lcl)
    # Rule 2 (Western Electric-style): 7+ consecutive points above or below CL
    run_ooc = np.zeros(len(xbars), dtype=bool)
    above = xbars > xbar_cl
    streak = 1
    for i in range(1, len(xbars)):
        if above[i] == above[i - 1]:
            streak += 1
        else:
            streak = 1
        if streak >= 7:
            run_ooc[i] = True

    # p-chart on reject proportion
    p_i = pl_df["rework_units"].to_numpy() / pl_df["total_produced"].to_numpy()
    n_i = pl_df["total_produced"].to_numpy()
    p_bar = float(pl_df["rework_units"].sum() / pl_df["total_produced"].sum())
    p_ucl = p_bar + 3.0 * np.sqrt(p_bar * (1.0 - p_bar) / n_i)
    p_lcl = np.maximum(0.0, p_bar - 3.0 * np.sqrt(p_bar * (1.0 - p_bar) / n_i))
    p_ooc = (p_i > p_ucl) | (p_i < p_lcl)

    # Capability indices (Indian fan rotor balance spec: LSL=3.0, USL=10.0 mg-mm)
    lsl, usl = 3.0, 10.0
    all_vals = mat.ravel()
    sigma_within = r_cl / d2  # Phase I within-subgroup sigma
    sigma_overall = float(all_vals.std(ddof=1))
    mu_overall = float(all_vals.mean())
    mu_day = float(mat[pl_df["shift"].to_numpy() == "Day"].mean())
    sd_day = float(mat[pl_df["shift"].to_numpy() == "Day"].std(ddof=1))
    mu_night = float(mat[pl_df["shift"].to_numpy() == "Night"].mean())
    sd_night = float(mat[pl_df["shift"].to_numpy() == "Night"].std(ddof=1))

    cp = (usl - lsl) / (6.0 * sigma_within)
    cpk = min((usl - mu_overall) / (3.0 * sigma_within), (mu_overall - lsl) / (3.0 * sigma_within))
    pp = (usl - lsl) / (6.0 * sigma_overall)
    ppk = min((usl - mu_overall) / (3.0 * sigma_overall), (mu_overall - lsl) / (3.0 * sigma_overall))
    cpk_day = min((usl - mu_day) / (3.0 * sd_day), (mu_day - lsl) / (3.0 * sd_day))
    cpk_night = min((usl - mu_night) / (3.0 * sd_night), (mu_night - lsl) / (3.0 * sd_night))
    oos_pct = float(((all_vals > usl) | (all_vals < lsl)).mean() * 100.0)

    return {
        "xbars": xbars,
        "ranges": ranges,
        "xbar_cl": xbar_cl,
        "xbar_ucl": xbar_ucl,
        "xbar_lcl": xbar_lcl,
        "r_cl": r_cl,
        "r_ucl": r_ucl,
        "r_lcl": r_lcl,
        "ooc_rule1": ooc_rule1,
        "ooc_run7": run_ooc,
        "p_i": p_i,
        "p_bar": p_bar,
        "p_ucl": p_ucl,
        "p_lcl": p_lcl,
        "p_ooc": p_ooc,
        "all_vals": all_vals,
        "lsl": lsl,
        "usl": usl,
        "stats": {
            "xbar_cl": round(xbar_cl, 3),
            "xbar_ucl": round(xbar_ucl, 3),
            "xbar_lcl": round(xbar_lcl, 3),
            "r_cl": round(r_cl, 3),
            "xbar_ooc_count": int(ooc_rule1.sum()),
            "xbar_run7_count": int(run_ooc.sum()),
            "p_bar_pct": round(p_bar * 100.0, 2),
            "p_ooc_count": int(p_ooc.sum()),
            "cp": round(cp, 2),
            "cpk_overall": round(cpk, 2),
            "pp": round(pp, 2),
            "ppk_overall": round(ppk, 2),
            "cpk_day": round(cpk_day, 2),
            "cpk_night": round(cpk_night, 2),
            "oos_pct": round(oos_pct, 2),
            "mu_overall": round(mu_overall, 2),
            "sigma_overall": round(sigma_overall, 2),
        },
    }


def run_hypothesis_tests(pl_df: pd.DataFrame) -> dict:
    """Welch t-test, one-way ANOVA (4 Shift x Regime groups), Chi-Square (Failure vs Shift)."""
    df = pl_df.copy()
    df["reject_pct"] = (df["rework_units"] / df["total_produced"]) * 100.0
    df["regime"] = np.where(df["day_num"] <= 60, "Baseline (D1-60)", "Drift (D61-90)")
    df["group"] = df["shift"] + " - " + df["regime"]

    day_rej = df.loc[df["shift"] == "Day", "reject_pct"]
    night_rej = df.loc[df["shift"] == "Night", "reject_pct"]
    t_stat, t_pval = stats.ttest_ind(night_rej, day_rej, equal_var=False)

    # One-way ANOVA on breakdown minutes across 4 groups
    groups = [
        df.loc[df["group"] == "Day - Baseline (D1-60)", "breakdown_min"],
        df.loc[df["group"] == "Day - Drift (D61-90)", "breakdown_min"],
        df.loc[df["group"] == "Night - Baseline (D1-60)", "breakdown_min"],
        df.loc[df["group"] == "Night - Drift (D61-90)", "breakdown_min"],
    ]
    f_stat, anova_pval = stats.f_oneway(*groups)

    # Chi-Square test of independence: primary failure code vs. shift
    ct = pd.crosstab(df["shift"], df["primary_failure_code"])
    chi2_stat, chi2_pval, chi2_dof, _ = stats.chi2_contingency(ct)

    return {
        "welch_t_reject_pct": {
            "day_mean_pct": round(float(day_rej.mean()), 2),
            "night_mean_pct": round(float(night_rej.mean()), 2),
            "diff_pct_pts": round(float(night_rej.mean() - day_rej.mean()), 2),
            "t_stat": round(float(t_stat), 3),
            "p_value": float(t_pval),
            "significant_0_05": bool(t_pval < 0.05),
        },
        "anova_breakdown_shift_regime": {
            "f_stat": round(float(f_stat), 3),
            "p_value": float(anova_pval),
            "significant_0_05": bool(anova_pval < 0.05),
            "group_means_min": {
                g: round(float(df.loc[df["group"] == g, "breakdown_min"].mean()), 1)
                for g in [
                    "Day - Baseline (D1-60)",
                    "Day - Drift (D61-90)",
                    "Night - Baseline (D1-60)",
                    "Night - Drift (D61-90)",
                ]
            },
        },
        "chi2_failure_vs_shift": {
            "chi2_stat": round(float(chi2_stat), 3),
            "dof": int(chi2_dof),
            "p_value": float(chi2_pval),
            "significant_0_05": bool(chi2_pval < 0.05),
        },
        "_df_with_groups": df,
    }


def compute_kingman_and_reliability(pl_df: pd.DataFrame) -> dict:
    """Kingman's G/G/1 queueing curve, Little's Law, MTBF/MTTR, and Labor Shift Mix."""
    # Kingman approximation: Wq = (rho / (1 - rho)) * ((ca^2 + cs^2) / 2) * t_s
    t_s_min = 0.60  # 36.0 sec/unit = 0.60 min/unit ideal service time
    rho_vals = np.linspace(0.50, 0.96, 47)

    # Baseline high variability (unplanned breakdowns + batch changeovers)
    ca_b, cs_b = 0.85, 0.95
    # Post-turnaround reduced variability (level-loaded FTL + SMED + TPM)
    ca_a, cs_a = 0.45, 0.40

    wq_before = (rho_vals / (1.0 - rho_vals)) * ((ca_b**2 + cs_b**2) / 2.0) * t_s_min
    wq_after = (rho_vals / (1.0 - rho_vals)) * ((ca_a**2 + cs_a**2) / 2.0) * t_s_min

    # Example operating point at 90% utilization
    wq_90_b = float((0.90 / 0.10) * ((ca_b**2 + cs_b**2) / 2.0) * t_s_min)
    wq_90_a = float((0.90 / 0.10) * ((ca_a**2 + cs_a**2) / 2.0) * t_s_min)

    # Little's Law: WIP = TH * LT
    th_day_b = float(pl_df["good_units"].mean() * 2.0)
    lt_days_b = 32.0  # crisis baseline total plant+FG days
    wip_b = th_day_b * lt_days_b

    th_day_a = 1200.0
    lt_days_a = 14.0
    wip_a = th_day_a * lt_days_a

    # Reliability MTBF / MTTR (Winding bottleneck)
    # Approx 2.2 unplanned stoppage events per shift baseline; 1.0 post-TPM
    tot_op_min = float(pl_df["operating_min"].sum())
    tot_bd_min = float(pl_df["breakdown_min"].sum())
    est_failures = len(pl_df) * 2.2
    mtbf_min = tot_op_min / est_failures
    mttr_min = tot_bd_min / est_failures
    inherent_avail = mtbf_min / (mtbf_min + mttr_min)

    # Post-TPM targets
    mtbf_post = 285.0
    mttr_post = 16.0

    # Labor Shift Mix economics (INR/month estimated: Perm INR 26k, Flex INR 21k, OT INR 185/hr)
    shift_mix = (
        pl_df.groupby("shift")
        .agg(
            avg_perm=("perm_operators", "mean"),
            avg_flex=("flex_operators", "mean"),
            avg_ot_hrs_shift=("overtime_hours", "mean"),
            total_ot_hrs_90d=("overtime_hours", "sum"),
        )
        .reset_index()
    )
    monthly_ot_hrs = float(pl_df["overtime_hours"].sum()) / (90.0 / 25.0)
    monthly_ot_cost_lakh = round(monthly_ot_hrs * 185.0 / 100000.0, 2)

    return {
        "rho_vals": rho_vals,
        "wq_before": wq_before,
        "wq_after": wq_after,
        "metrics": {
            "kingman_wq_90pct_before_min": round(wq_90_b, 2),
            "kingman_wq_90pct_after_min": round(wq_90_a, 2),
            "kingman_wait_reduction_pct": round((1.0 - wq_90_a / wq_90_b) * 100.0, 1),
            "littles_law_wip_before_units": round(wip_b, 0),
            "littles_law_wip_after_units": round(wip_a, 0),
            "mtbf_before_min": round(mtbf_min, 1),
            "mttr_before_min": round(mttr_min, 1),
            "inherent_avail_before_pct": round(inherent_avail * 100.0, 1),
            "mtbf_after_min": mtbf_post,
            "mttr_after_min": mttr_post,
            "monthly_ot_hours_baseline": round(monthly_ot_hrs, 0),
            "monthly_ot_cost_baseline_lakh": monthly_ot_cost_lakh,
        },
        "shift_mix_df": shift_mix.round(2),
    }


def make_chart_spc(pl_df: pd.DataFrame, spc: dict, tests: dict) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.5), facecolor="white")
    fig.suptitle(
        "Module 2A (Ops Analysis): SPC Control Charts, Process Capability & Shift Statistical Diagnostics",
        fontsize=14,
        fontweight="bold",
        color=NAVY,
        y=0.98,
    )
    x = np.arange(1, len(pl_df) + 1)

    # Panel A: Xbar chart (Dynamic Balance Residual)
    ax = axes[0, 0]
    xb = spc["xbars"]
    ax.plot(x, xb, color=NAVY, linewidth=0.9, alpha=0.85, label="Subgroup Mean (n=5)")
    ax.axhline(spc["xbar_cl"], color=TEAL, linestyle="-", linewidth=1.4, label=f"CL = {spc['xbar_cl']:.2f}")
    ax.axhline(spc["xbar_ucl"], color=CORAL, linestyle="--", linewidth=1.3, label=f"UCL = {spc['xbar_ucl']:.2f}")
    ax.axhline(spc["xbar_lcl"], color=CORAL, linestyle="--", linewidth=1.3, label=f"LCL = {spc['xbar_lcl']:.2f}")
    ax.axvline(120.5, color=AMBER, linestyle=":", linewidth=1.5, label="Drift Start (Day 61)")
    ooc = spc["ooc_rule1"]
    if ooc.any():
        ax.scatter(x[ooc], xb[ooc], color=CORAL, s=36, zorder=5, label=f"OOC Rule-1 ({ooc.sum()})")
    run7 = spc["ooc_run7"] & ~ooc
    if run7.any():
        ax.scatter(x[run7], xb[run7], color=AMBER, s=26, marker="^", zorder=4, label=f"Run>=7 Flag ({run7.sum()})")
    ax.set_xlabel("Shift Sequence (Day 1–90, 2 shifts/day)")
    ax.set_ylabel("Balance Residual Mean (mg-mm)")
    ax.set_title("A. X̄ Control Chart — Dynamic Balance (Phase I Limits: D1–60)")
    ax.legend(loc="upper left", fontsize=7.5, ncol=2, frameon=True, facecolor=BG_LIGHT)
    ax.grid(alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel B: p-chart Reject Proportion by Shift
    ax = axes[0, 1]
    p_pct = spc["p_i"] * 100.0
    is_night = pl_df["shift"].to_numpy() == "Night"
    ax.plot(x[~is_night], p_pct[~is_night], color=BLUE, marker="o", markersize=3, linewidth=0.8, label="Day Shift")
    ax.plot(x[is_night], p_pct[is_night], color=AMBER, marker="s", markersize=3, linewidth=0.8, label="Night Shift")
    ax.axhline(spc["p_bar"] * 100.0, color=TEAL, linewidth=1.4, label=f"p̄ = {spc['p_bar']*100:.2f}%")
    ax.plot(x, spc["p_ucl"] * 100.0, color=CORAL, linestyle="--", linewidth=1.0, label="UCL (3σ)")
    ax.plot(x, spc["p_lcl"] * 100.0, color=CORAL, linestyle="--", linewidth=1.0)
    po = spc["p_ooc"]
    if po.any():
        ax.scatter(x[po], p_pct[po], facecolors="none", edgecolors=CORAL, s=60, linewidths=1.5, zorder=5, label=f"OOC ({po.sum()})")
    wt = tests["welch_t_reject_pct"]
    ax.text(
        0.02, 0.95,
        f"Welch t-test (Night vs Day)\nDay: {wt['day_mean_pct']:.2f}% | Night: {wt['night_mean_pct']:.2f}%\nt = {wt['t_stat']:.2f}, p = {wt['p_value']:.2e}",
        transform=ax.transAxes, va="top", fontsize=7.8,
        bbox=dict(boxstyle="round,pad=0.35", facecolor=BG_LIGHT, edgecolor=NAVY, linewidth=0.8),
    )
    ax.set_xlabel("Shift Sequence")
    ax.set_ylabel("Hi-Pot / Winding Reject Rate (%)")
    ax.set_title("B. p-Chart: Defect Rate by Shift (Night-Shift Variance Signal)")
    ax.legend(loc="upper right", fontsize=7.5, frameon=True, facecolor=BG_LIGHT)
    ax.grid(alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel C: Capability Histogram (Cp/Cpk)
    ax = axes[1, 0]
    vals = spc["all_vals"]
    ax.hist(vals, bins=28, density=True, color=BLUE, alpha=0.45, edgecolor="white", label="Observed Samples (n=900)")
    xs = np.linspace(vals.min() - 0.5, max(vals.max(), 13.0) + 0.5, 200)
    ax.plot(xs, stats.norm.pdf(xs, vals.mean(), vals.std(ddof=1)), color=NAVY, linewidth=2.0, label="Fitted Normal")
    ax.axvline(spc["lsl"], color=CORAL, linestyle="--", linewidth=1.6, label=f"LSL={spc['lsl']:.1f} / USL={spc['usl']:.1f}")
    ax.axvline(spc["usl"], color=CORAL, linestyle="--", linewidth=1.6)
    ax.axvline(6.5, color=TEAL, linestyle=":", linewidth=1.5, label="Target=6.5")
    st = spc["stats"]
    ax.text(
        0.97, 0.94,
        f"Cp  = {st['cp']:.2f}\nCpk = {st['cpk_overall']:.2f} (Pp={st['pp']:.2f}, Ppk={st['ppk_overall']:.2f})\nDay Cpk:   {st['cpk_day']:.2f}\nNight Cpk: {st['cpk_night']:.2f}\nOut-of-Spec: {st['oos_pct']:.2f}%",
        transform=ax.transAxes, ha="right", va="top", fontsize=8.0,
        bbox=dict(boxstyle="round,pad=0.4", facecolor=BG_LIGHT, edgecolor=CORAL if st["cpk_overall"] < 1.33 else TEAL, linewidth=0.9),
    )
    ax.set_xlabel("Dynamic Balance Residual (mg-mm)")
    ax.set_ylabel("Density")
    ax.set_title("C. Process Capability — Dynamic Balance (Target Cpk ≥ 1.33)")
    ax.legend(loc="upper left", fontsize=7.6, frameon=True, facecolor=BG_LIGHT)
    ax.grid(alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel D: ANOVA Boxplot of Breakdown Minutes across Shift x Drift Regime
    ax = axes[1, 1]
    gdf = tests["_df_with_groups"]
    order = ["Day - Baseline (D1-60)", "Day - Drift (D61-90)", "Night - Baseline (D1-60)", "Night - Drift (D61-90)"]
    data_list = [gdf.loc[gdf["group"] == g, "breakdown_min"].to_numpy() for g in order]
    bp = ax.boxplot(data_list, patch_artist=True, tick_labels=["Day\nD1–60", "Day\nD61–90", "Night\nD1–60", "Night\nD61–90"], widths=0.52)
    bcolors = [BLUE, TEAL, AMBER, CORAL]
    for patch, c in zip(bp["boxes"], bcolors):
        patch.set_facecolor(c)
        patch.set_alpha(0.75)
    for median in bp["medians"]:
        median.set_color("black")
        median.set_linewidth(1.5)
    an = tests["anova_breakdown_shift_regime"]
    c2 = tests["chi2_failure_vs_shift"]
    ax.text(
        0.02, 0.95,
        f"One-Way ANOVA: F = {an['f_stat']:.2f}, p = {an['p_value']:.2e}\nChi² (Failure×Shift): χ² = {c2['chi2_stat']:.2f}, p = {c2['p_value']:.3f}",
        transform=ax.transAxes, va="top", fontsize=7.8,
        bbox=dict(boxstyle="round,pad=0.35", facecolor=BG_LIGHT, edgecolor=NAVY, linewidth=0.8),
    )
    ax.set_ylabel("Breakdown Minutes / Shift")
    ax.set_title("D. Breakdown Downtime by Shift & Drift Regime (ANOVA)")
    ax.grid(axis="y", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout(rect=[0, 0.01, 1, 0.95])
    out_path = CHARTS_DIR / "02_ops_spc_capability_anova.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[OPS]  Saved chart -> {out_path.name}")


def make_chart_fmea_kingman(fmea_df: pd.DataFrame, king: dict, pl_df: pd.DataFrame) -> None:
    fig, axes = plt.subplots(1, 3, figsize=(16.0, 5.8), facecolor="white")
    fig.suptitle(
        "Module 2B (Ops Mgmt): FMEA RPN Reduction, Kingman's Queueing Curve & Downtime Reliability Pareto",
        fontsize=13.5,
        fontweight="bold",
        color=NAVY,
        y=0.99,
    )

    # Panel 1: FMEA RPN Before vs After
    ax = axes[0]
    fs = fmea_df.sort_values("rpn_before", ascending=True).reset_index(drop=True)
    y = np.arange(len(fs))
    ax.barh(y - 0.19, fs["rpn_before"], height=0.36, color=CORAL, alpha=0.88, label="Before RPN")
    ax.barh(y + 0.19, fs["rpn_after"], height=0.36, color=TEAL, alpha=0.92, label="Assumed Target RPN")
    ax.axvline(100, color=NAVY, linestyle="--", linewidth=1.2, label="Action Threshold (100)")
    for i, r in fs.iterrows():
        ax.text(r["rpn_before"] + 4, i - 0.19, f"{int(r['rpn_before'])}", va="center", fontsize=6.8, color="#7F1D1D")
        ax.text(r["rpn_after"] + 4, i + 0.19, f"{int(r['rpn_after'])}", va="center", fontsize=6.8, color=TEAL, fontweight="bold")
    ax.set_yticks(y)
    ax.set_yticklabels([f"{r.item_id}: {r.description[:22]}" for r in fs.itertuples()], fontsize=7.2)
    ax.set_xlabel("Risk Priority Number (S × O × D)")
    ax.set_xlim(0, 390)
    ax.set_title("A. FMEA RPN Before vs. After (12 Modes)")
    ax.legend(loc="lower right", fontsize=7.5, frameon=True, facecolor=BG_LIGHT)
    ax.grid(axis="x", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel 2: Kingman's Queueing Curve
    ax = axes[1]
    rho_pct = king["rho_vals"] * 100.0
    ax.plot(rho_pct, king["wq_before"], color=CORAL, linewidth=2.3, label="Baseline (ca=0.85, cs=0.95)")
    ax.plot(rho_pct, king["wq_after"], color=TEAL, linewidth=2.3, label="Assumed Target (ca=0.45, cs=0.40)")
    ax.axvline(90, color=NAVY, linestyle="--", linewidth=1.1, label="90% Utilization")
    m = king["metrics"]
    ax.scatter([90, 90], [m["kingman_wq_90pct_before_min"], m["kingman_wq_90pct_after_min"]], color=[CORAL, TEAL], s=50, zorder=5)
    ax.annotate(f"{m['kingman_wq_90pct_before_min']:.1f} min", xy=(90, m["kingman_wq_90pct_before_min"]), xytext=(75, m["kingman_wq_90pct_before_min"] + 1.2), fontsize=8, fontweight="bold", color=CORAL)
    ax.annotate(f"{m['kingman_wq_90pct_after_min']:.1f} min", xy=(90, m["kingman_wq_90pct_after_min"]), xytext=(75, m["kingman_wq_90pct_after_min"] + 1.4), fontsize=8, fontweight="bold", color=TEAL)
    ax.text(
        0.03, 0.94,
        f"Little's Law WIP = TH × LT\nBaseline: {int(m['littles_law_wip_before_units']):,} units\nAssumed Target: {int(m['littles_law_wip_after_units']):,} units\nProjected wait cut @90% ρ: −{m['kingman_wait_reduction_pct']:.1f}%",
        transform=ax.transAxes, va="top", fontsize=7.6,
        bbox=dict(boxstyle="round,pad=0.35", facecolor=BG_LIGHT, edgecolor=NAVY, linewidth=0.8),
    )
    ax.set_xlabel("Bottleneck Utilization ρ (%)")
    ax.set_ylabel("Expected Queue Wait Time Wq (min/unit)")
    ax.set_ylim(0, 14.0)
    ax.set_title("B. Kingman G/G/1 Queueing Variability Curve")
    ax.legend(loc="center left", bbox_to_anchor=(0.01, 0.56), fontsize=7.4, frameon=True, facecolor=BG_LIGHT)
    ax.grid(alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel 3: Failure Code Pareto + MTBF / MTTR
    ax = axes[2]
    pareto = (
        pl_df.groupby("primary_failure_code")["breakdown_min"]
        .sum()
        .sort_values(ascending=False)
        .reset_index()
    )
    pareto["cum_pct"] = pareto["breakdown_min"].cumsum() / pareto["breakdown_min"].sum() * 100.0
    xp = np.arange(len(pareto))
    ax.bar(xp, pareto["breakdown_min"], color=BLUE, alpha=0.88, width=0.62, label="Total Breakdown Min (90d)")
    ax2 = ax.twinx()
    ax2.plot(xp, pareto["cum_pct"], color=CORAL, marker="o", linewidth=2.0, label="Cumulative %")
    ax2.axhline(80, color=AMBER, linestyle=":", linewidth=1.2)
    ax2.set_ylim(0, 110)
    ax2.set_ylabel("Cumulative Share (%)", color=CORAL)
    ax2.tick_params(axis="y", colors=CORAL)
    ax.set_xticks(xp)
    ax.set_xticklabels([c.replace("_", "\n") for c in pareto["primary_failure_code"]], fontsize=7.0)
    ax.set_ylabel("Breakdown Minutes (90 days)")
    ax.set_title("C. Failure-Code Pareto & MTBF / MTTR")
    ax.text(
        0.50, 0.96,
        f"MTBF: {m['mtbf_before_min']:.0f} → {m['mtbf_after_min']:.0f} min (target) | MTTR: {m['mttr_before_min']:.1f} → {m['mttr_after_min']:.0f} min (target)\nMonthly OT: {m['monthly_ot_hours_baseline']:.0f} hr (INR {m['monthly_ot_cost_baseline_lakh']:.2f} L)",
        transform=ax.transAxes, ha="center", va="top", fontsize=7.4,
        bbox=dict(boxstyle="round,pad=0.32", facecolor=BG_LIGHT, edgecolor=TEAL, linewidth=0.8),
    )
    ax.set_ylim(0, pareto["breakdown_min"].max() * 1.24)
    ax.grid(axis="y", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax2.spines["top"].set_visible(False)

    plt.tight_layout(rect=[0, 0.01, 1, 0.94])
    out_path = CHARTS_DIR / "03_ops_fmea_kingman_reliability.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[OPS]  Saved chart -> {out_path.name}")


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    pl_df = pd.read_csv(DATA_DIR / "production_logs_90d.csv")
    sf_df = pd.read_csv(DATA_DIR / "smed_and_fmea.csv")
    fmea_df = sf_df[sf_df["record_type"] == "FMEA"].copy()

    spc = compute_spc_and_capability(pl_df)
    tests = run_hypothesis_tests(pl_df)
    king = compute_kingman_and_reliability(pl_df)

    # Save FMEA & Shift Mix CSVs
    fmea_out = fmea_df[
        ["item_id", "description", "station_or_class_before", "class_after",
         "severity_before", "occurrence_before", "detection_before", "rpn_before",
         "severity_after", "occurrence_after", "detection_after", "rpn_after", "action_or_control"]
    ].sort_values("rpn_before", ascending=False)
    fmea_out.to_csv(RESULTS_DIR / "ops_fmea_summary.csv", index=False)
    king["shift_mix_df"].to_csv(RESULTS_DIR / "ops_shift_labor_mix.csv", index=False)

    # Save SPC series for Excel reporting
    spc_ts = pd.DataFrame(
        {
            "day_num": pl_df["day_num"],
            "shift": pl_df["shift"],
            "bal_xbar": np.round(spc["xbars"], 3),
            "bal_range": np.round(spc["ranges"], 3),
            "xbar_ooc": spc["ooc_rule1"].astype(int),
            "reject_pct": np.round(spc["p_i"] * 100.0, 2),
            "p_ooc": spc["p_ooc"].astype(int),
            "breakdown_min": pl_df["breakdown_min"],
        }
    )
    spc_ts.to_csv(RESULTS_DIR / "ops_spc_series.csv", index=False)

    rpn_avg_before = round(float(fmea_df["rpn_before"].mean()), 1)
    rpn_avg_after = round(float(fmea_df["rpn_after"].mean()), 1)
    rpn_max_before = int(fmea_df["rpn_before"].max())
    rpn_max_after = int(fmea_df["rpn_after"].max())

    summary = {
        "spc_capability": spc["stats"],
        "hypothesis_tests": {k: v for k, v in tests.items() if not k.startswith("_")},
        "fmea": {
            "avg_rpn_before": rpn_avg_before,
            "avg_rpn_after": rpn_avg_after,
            "max_rpn_before": rpn_max_before,
            "max_rpn_after": rpn_max_after,
            "rpn_reduction_pct": round((1.0 - rpn_avg_after / rpn_avg_before) * 100.0, 1),
        },
        "queueing_reliability": king["metrics"],
    }
    (RESULTS_DIR / "summary_ops.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    make_chart_spc(pl_df, spc, tests)
    make_chart_fmea_kingman(fmea_df, king, pl_df)
    print(
        f"[OPS]  Cpk={spc['stats']['cpk_overall']:.2f} | OOC Xbar={spc['stats']['xbar_ooc_count']} | "
        f"Welch p={tests['welch_t_reject_pct']['p_value']:.2e} | "
        f"ANOVA p={tests['anova_breakdown_shift_regime']['p_value']:.2e} | "
        f"FMEA Avg RPN {rpn_avg_before:.1f}->{rpn_avg_after:.1f}"
    )


if __name__ == "__main__":
    main()
