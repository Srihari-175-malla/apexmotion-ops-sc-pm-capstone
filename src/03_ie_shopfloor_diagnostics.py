"""
03_ie_shopfloor_diagnostics.py
------------------------------
Module 1 — Industrial Engineering & Shopfloor Diagnostics:
  1. Time Study (Observed -> Normal -> Standard Time, sample adequacy check)
  2. Takt Time vs. Station Effective Cycle Time (baseline & assumed target)
  3. From-To Material Flow Spaghetti Distance (baseline vs. assumed U-cell layout)
  4. Manual Helgeson-Birnie Ranked Positional Weight (RPW) Line Balancing
  5. OEE & Six Big Losses Waterfall / Pareto (Winding bottleneck)
  6. SMED Internal -> External Changeover Audit (assumed targets)
  7. Value Stream Mapping (VSM) Lead Time vs. VA Time & PCE (assumed targets)

Outputs:
  - outputs/charts/01_ie_takt_oee_smed_vsm.png (300 DPI)
  - outputs/results/ie_*.csv & summary_ie.json
"""

from __future__ import annotations

import json
import math
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
RESULTS_DIR = ROOT / "outputs" / "results"
CHARTS_DIR = ROOT / "outputs" / "charts"

# Cohesive palette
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


def compute_time_study(ts_df: pd.DataFrame) -> pd.DataFrame:
    """Normal Time = Observed * RF; Standard Time = Normal * (1 + PFD/100)."""
    df = ts_df.copy()
    df["normal_time_sec"] = df["observed_time_sec"] * df["rating_factor"]
    df["standard_time_sec"] = df["normal_time_sec"] * (1.0 + df["pfd_allowance_pct"] / 100.0)

    summary = (
        df.groupby(["station_id", "station_name"], sort=False)
        .agg(
            n_cycles=("cycle_no", "count"),
            mean_obs_sec=("observed_time_sec", "mean"),
            std_obs_sec=("observed_time_sec", "std"),
            avg_rf=("rating_factor", "mean"),
            pfd_pct=("pfd_allowance_pct", "first"),
            mean_nt_sec=("normal_time_sec", "mean"),
            mean_st_sec=("standard_time_sec", "mean"),
            ideal_ct_sec=("design_ideal_ct_sec", "first"),
            trips_per_day=("trips_per_day", "first"),
            dist_before_m=("distance_before_m", "first"),
            dist_after_m=("distance_after_m", "first"),
        )
        .reset_index()
    )
    # Sample adequacy formula (95% confidence, +/-5% accuracy): n = ((40 * sqrt(n*sum(x^2)-(sum x)^2)) / sum x)^2
    # Approximated equivalently via z=1.96, e=0.05 -> (1.96 * cv / 0.05)^2
    summary["cv_pct"] = (summary["std_obs_sec"] / summary["mean_obs_sec"]) * 100.0
    summary["req_n_95_5pct"] = np.ceil((1.96 * (summary["std_obs_sec"] / summary["mean_obs_sec"]) / 0.05) ** 2).astype(int)
    summary["daily_travel_before_m"] = summary["trips_per_day"] * summary["dist_before_m"]
    summary["daily_travel_after_m"] = summary["trips_per_day"] * summary["dist_after_m"]
    return summary.round(2)


def run_rpw_line_balancing(takt_sec: float = 45.0) -> tuple[pd.DataFrame, dict]:
    """
    Manual Helgeson-Birnie Ranked Positional Weight (RPW) heuristic
    across 14 precedence-linked manufacturing work elements (sum = 193.5s).
    Compares baseline functional assignment (6 stations, imbalanced) vs.
    RPW balanced assignment (5 stations! Saving 1 station headcount/shift or buffering Takt).
    """
    elements = [
        # (id, name, time_sec, predecessors, baseline_station)
        ("E01", "Blank & stack core laminations", 17.5, [], 1),
        ("E02", "Core press & rivet inspect", 12.5, ["E01"], 1),
        ("E03", "Load stator & slot insulation", 11.0, ["E02"], 2),
        ("E04", "Auto-wind copper coils (primary)", 18.0, ["E03"], 2),
        ("E05", "Lead terminate & continuity check", 9.5, ["E04"], 2),
        ("E06", "Varnish dip & flash-cure transfer", 12.5, ["E05"], 2),
        ("E07", "Rotor shaft press-fit", 16.5, ["E02"], 3),
        ("E08", "Bearing mount & runout check", 16.0, ["E07"], 3),
        ("E09", "Insert rotor into stator housing", 18.5, ["E06", "E08"], 4),
        ("E10", "Fasten end-shields & torque check", 15.0, ["E09"], 4),
        ("E11", "Dynamic balance trim", 13.5, ["E10"], 5),
        ("E12", "Hi-Pot & insulation test", 11.0, ["E11"], 5),
        ("E13", "Laser mark & foam pack", 10.5, ["E12"], 6),
        ("E14", "Carton tape, weigh & barcode scan", 9.0, ["E13"], 6),
    ]
    el_map = {e[0]: e for e in elements}
    time_map = {e[0]: e[2] for e in elements}
    preds_map = {e[0]: e[3] for e in elements}

    # Build successors map
    succ_map: dict[str, list[str]] = {e[0]: [] for e in elements}
    for e in elements:
        for p in e[3]:
            succ_map[p].append(e[0])

    # Recursive all-descendants for RPW = t_i + sum(t_descendants)
    def get_descendants(node: str) -> set[str]:
        desc = set()
        for ch in succ_map[node]:
            desc.add(ch)
            desc |= get_descendants(ch)
        return desc

    rpw_vals = {}
    for e in elements:
        desc = get_descendants(e[0])
        rpw_vals[e[0]] = round(time_map[e[0]] + sum(time_map[d] for d in desc), 2)

    # Sort descending by RPW (Helgeson-Birnie rule)
    ordered = sorted(elements, key=lambda x: (-rpw_vals[x[0]], x[0]))

    # Assign greedily to workstations respecting precedence & Takt = 45.0s
    assigned: dict[str, int] = {}
    st_load: dict[int, float] = {}
    remaining = [e[0] for e in ordered]
    cur_st = 1
    st_load[cur_st] = 0.0

    while remaining:
        placed = False
        for eid in list(remaining):
            preds_done = all(p in assigned for p in preds_map[eid])
            if preds_done and (st_load[cur_st] + time_map[eid] <= takt_sec + 1e-9):
                assigned[eid] = cur_st
                st_load[cur_st] = round(st_load[cur_st] + time_map[eid], 2)
                remaining.remove(eid)
                placed = True
        if not placed:
            cur_st += 1
            st_load[cur_st] = 0.0

    # Baseline station loads
    base_loads: dict[int, float] = {}
    for e in elements:
        base_loads[e[4]] = round(base_loads.get(e[4], 0.0) + e[2], 2)

    total_work = round(sum(e[2] for e in elements), 2)
    n_min_theo = math.ceil(total_work / takt_sec)

    base_n = len(base_loads)
    base_ct = max(base_loads.values())
    base_eff = (total_work / (base_n * base_ct)) * 100.0
    base_si = math.sqrt(sum((base_ct - v) ** 2 for v in base_loads.values()))

    rpw_n = len(st_load)
    rpw_ct = max(st_load.values())
    rpw_eff = (total_work / (rpw_n * rpw_ct)) * 100.0
    rpw_si = math.sqrt(sum((rpw_ct - v) ** 2 for v in st_load.values()))

    rows = []
    for e in ordered:
        rows.append(
            {
                "element_id": e[0],
                "element_name": e[1],
                "work_time_sec": e[2],
                "predecessors": ",".join(e[3]) if e[3] else "-",
                "rpw_score_sec": rpw_vals[e[0]],
                "baseline_station": f"ST-{e[4]}",
                "rpw_station": f"WS-{assigned[e[0]]}",
            }
        )

    metrics = {
        "total_work_content_sec": total_work,
        "takt_time_sec": takt_sec,
        "theoretical_min_stations": n_min_theo,
        "baseline_stations": base_n,
        "baseline_bottleneck_ct_sec": base_ct,
        "baseline_efficiency_pct": round(base_eff, 1),
        "baseline_balance_delay_pct": round(100.0 - base_eff, 1),
        "baseline_smoothness_index": round(base_si, 2),
        "rpw_stations": rpw_n,
        "rpw_bottleneck_ct_sec": rpw_ct,
        "rpw_efficiency_pct": round(rpw_eff, 1),
        "rpw_balance_delay_pct": round(100.0 - rpw_eff, 1),
        "rpw_smoothness_index": round(rpw_si, 2),
        "station_loads_before": {f"ST-{k}": v for k, v in sorted(base_loads.items())},
        "station_loads_after": {f"WS-{k}": v for k, v in sorted(st_load.items())},
    }
    return pd.DataFrame(rows), metrics


def compute_oee_six_losses(pl_df: pd.DataFrame) -> dict:
    """Computes baseline Winding OEE and Six Big Losses vs. Post-Turnaround target."""
    avail_min = float(pl_df["available_min"].mean())
    co_min = float(pl_df["changeover_min"].mean())
    bd_min = float(pl_df["breakdown_min"].mean())
    ms_min = float(pl_df["minor_stop_min"].mean())
    op_min = float(pl_df["operating_min"].mean())
    ideal_ct = float(pl_df["ideal_ct_sec"].iloc[0])

    # Convert to % of scheduled available time (450 min/shift)
    avail = op_min / avail_min
    tot_prod = float(pl_df["total_produced"].mean())
    good_u = float(pl_df["good_units"].mean())
    rework_u = float(pl_df["rework_units"].mean())

    theo_run = op_min * (60.0 / ideal_ct)
    perf = tot_prod / theo_run
    qual = good_u / tot_prod
    oee = avail * perf * qual

    # Convert speed loss & quality loss into equivalent lost minutes per shift
    speed_loss_min = op_min * (1.0 - perf)
    net_prod_min = op_min - speed_loss_min
    qual_loss_min = net_prod_min * (1.0 - qual)
    val_op_min = net_prod_min - qual_loss_min

    # Post-turnaround projections (SMED 40->15 min, TPM breakdowns -60%, minor stops -68%, speed loss 12%->4%, rejects 5%->1.5%)
    co_post = 15.0
    bd_post = 18.0
    ms_post = 10.0
    op_post = avail_min - (co_post + bd_post + ms_post)
    avail_post = op_post / avail_min
    perf_post = 0.960
    qual_post = 0.985
    oee_post = avail_post * perf_post * qual_post
    good_day_post = (avail_min * 2 * 60.0 / ideal_ct) * oee_post

    return {
        "takt_time_sec": 45.0,
        "available_min_per_shift": round(avail_min, 1),
        "ideal_ct_sec": ideal_ct,
        "baseline_changeover_min": round(co_min, 1),
        "baseline_breakdown_min": round(bd_min, 1),
        "baseline_minor_stop_min": round(ms_min, 1),
        "baseline_operating_min": round(op_min, 1),
        "baseline_speed_loss_min": round(speed_loss_min, 1),
        "baseline_quality_loss_min": round(qual_loss_min, 1),
        "baseline_value_add_min": round(val_op_min, 1),
        "baseline_availability_pct": round(avail * 100.0, 2),
        "baseline_performance_pct": round(perf * 100.0, 2),
        "baseline_quality_pct": round(qual * 100.0, 2),
        "baseline_oee_pct": round(oee * 100.0, 2),
        "baseline_good_units_day": round(good_u * 2.0, 0),
        "baseline_eff_ct_sec": round(54000.0 / (good_u * 2.0), 1),
        "post_changeover_min": co_post,
        "post_breakdown_min": bd_post,
        "post_minor_stop_min": ms_post,
        "post_availability_pct": round(avail_post * 100.0, 2),
        "post_performance_pct": round(perf_post * 100.0, 2),
        "post_quality_pct": round(qual_post * 100.0, 2),
        "post_oee_pct": round(oee_post * 100.0, 2),
        "post_good_units_day": round(good_day_post, 0),
        "post_eff_ct_sec": round(54000.0 / good_day_post, 1),
        "baseline_rework_units_day": round(rework_u * 2.0, 1),
    }


def compute_vsm_metrics() -> dict:
    """Value Stream Map timeline (raw material -> FG dock dispatch), Baseline vs. Post-Turnaround."""
    # Days of inventory / waiting at each step (NVA) + seconds of actual processing (VA)
    steps_before = [
        ("RM Receiving", 4.5, 18),
        ("S1 Stamping", 2.8, 30),
        ("S2 Winding (BN)", 9.2, 36),
        ("S3 Rotor/Shaft", 3.4, 33),
        ("S4 Final Assy", 4.1, 38),
        ("S5 Test", 2.2, 31),
        ("S6 FG Pack/Dock", 5.8, 26),
    ]
    # Post-turnaround WIP cap + ABC racking + scheduled FTL cuts NVA days sharply
    steps_after = [
        ("RM Receiving", 2.5, 16),
        ("S1 Stamping", 1.2, 28),
        ("S2 Winding (BN)", 3.0, 34),
        ("S3 Rotor/Shaft", 1.5, 31),
        ("S4 Final Assy", 1.8, 35),
        ("S5 Test", 1.0, 29),
        ("S6 FG Pack/Dock", 3.0, 24),
    ]
    nva_b_days = sum(x[1] for x in steps_before)
    va_b_sec = sum(x[2] for x in steps_before)
    nva_a_days = sum(x[1] for x in steps_after)
    va_a_sec = sum(x[2] for x in steps_after)
    # 1 working day = 900 min = 54,000 sec (2 shifts)
    pce_b = (va_b_sec / (nva_b_days * 54000.0 + va_b_sec)) * 100.0
    pce_a = (va_a_sec / (nva_a_days * 54000.0 + va_a_sec)) * 100.0
    return {
        "steps_before": steps_before,
        "steps_after": steps_after,
        "total_lead_time_before_days": round(nva_b_days, 1),
        "total_va_before_sec": va_b_sec,
        "pce_before_pct": round(pce_b, 4),
        "total_lead_time_after_days": round(nva_a_days, 1),
        "total_va_after_sec": va_a_sec,
        "pce_after_pct": round(pce_a, 4),
        "lead_time_reduction_pct": round((1.0 - nva_a_days / nva_b_days) * 100.0, 1),
    }


def make_chart(
    ts_sum: pd.DataFrame,
    oee: dict,
    smed_df: pd.DataFrame,
    vsm: dict,
    rpw_metrics: dict,
) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.6), facecolor="white")
    fig.suptitle(
        "Module 1 (IE): Takt vs. Effective Cycle Time, OEE Loss Waterfall, SMED Audit & VSM Lead Time",
        fontsize=14,
        fontweight="bold",
        color=NAVY,
        y=0.98,
    )

    # Panel 1: Station Cycle Time vs Takt (Before vs After at Bottleneck)
    ax = axes[0, 0]
    st_labels = ts_sum["station_id"].tolist()
    x = np.arange(len(st_labels))
    before_ct = ts_sum["mean_st_sec"].to_numpy().copy()
    after_ct = before_ct.copy()
    # Replace S2 Winding with effective cycle time reflecting OEE losses
    s2_idx = st_labels.index("S2")
    before_ct[s2_idx] = oee["baseline_eff_ct_sec"]
    after_ct[s2_idx] = oee["post_eff_ct_sec"]
    # Minor Kaizen reductions elsewhere
    for i in range(len(after_ct)):
        if i != s2_idx:
            after_ct[i] = round(before_ct[i] * 0.94, 1)

    w = 0.36
    b1 = ax.bar(x - w / 2, before_ct, w, color=[CORAL if i == s2_idx else SLATE for i in range(len(x))], label="Before (S2 Effective CT)", edgecolor="white")
    b2 = ax.bar(x + w / 2, after_ct, w, color=TEAL, label="Assumed Target (Post-Turnaround)", edgecolor="white")
    ax.axhline(45.0, color=NAVY, linestyle="--", linewidth=1.8, label="Takt Time = 45.0 s/unit")
    for bar in b1:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 1.0, f"{h:.1f}", ha="center", va="bottom", fontsize=7.5, color="#334155")
    for bar in b2:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 1.0, f"{h:.1f}", ha="center", va="bottom", fontsize=7.5, color=TEAL, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{r.station_id}\n{r.station_name.split('&')[0].strip()[:10]}" for r in ts_sum.itertuples()], fontsize=8)
    ax.set_ylabel("Cycle Time (sec/unit)")
    ax.set_ylim(0, 72)
    ax.set_title("A. Station Cycle Time vs. 45.0s Takt (S2 Bottleneck)")
    ax.legend(loc="upper right", fontsize=8, frameon=True, facecolor=BG_LIGHT)
    ax.grid(axis="y", alpha=0.6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel 2: OEE Six Big Losses Waterfall (450 min/shift -> Value-Adding min)
    ax = axes[0, 1]
    wf_labels = ["Avail.\nTime", "Change-\novers", "Break-\ndowns", "Minor\nStops", "Speed\nLoss", "Quality\nLoss", "Net VA\nTime"]
    vals = [
        oee["available_min_per_shift"],
        -oee["baseline_changeover_min"],
        -oee["baseline_breakdown_min"],
        -oee["baseline_minor_stop_min"],
        -oee["baseline_speed_loss_min"],
        -oee["baseline_quality_loss_min"],
        oee["baseline_value_add_min"],
    ]
    running = oee["available_min_per_shift"]
    bottoms = [0.0]
    heights = [vals[0]]
    colors = [NAVY]
    for v in vals[1:-1]:
        running += v
        bottoms.append(running)
        heights.append(abs(v))
        colors.append(CORAL if abs(v) >= 40 else AMBER)
    bottoms.append(0.0)
    heights.append(vals[-1])
    colors.append(TEAL)

    xw = np.arange(len(wf_labels))
    bars = ax.bar(xw, heights, bottom=bottoms, color=colors, width=0.64, edgecolor="white", linewidth=0.8)
    for idx, (bar, v) in enumerate(zip(bars, vals)):
        y_top = bottoms[idx] + heights[idx]
        lbl = f"{v:.0f}m" if idx in (0, len(vals) - 1) else f"{v:.0f}m"
        ax.text(bar.get_x() + bar.get_width() / 2, y_top + 7, lbl, ha="center", va="bottom", fontsize=8, fontweight="bold", color="#1E293B")
    # Summary callout box
    ax.text(
        0.98, 0.94,
        f"Baseline OEE: {oee['baseline_oee_pct']:.1f}%\n(A:{oee['baseline_availability_pct']:.1f}% | P:{oee['baseline_performance_pct']:.1f}% | Q:{oee['baseline_quality_pct']:.1f}%)\n"
        f"Assumed Target OEE: {oee['post_oee_pct']:.1f}%\nProjected: {int(oee['baseline_good_units_day'])} → {int(oee['post_good_units_day'])} u/day",
        transform=ax.transAxes,
        ha="right",
        va="top",
        fontsize=8,
        bbox=dict(boxstyle="round,pad=0.45", facecolor=BG_LIGHT, edgecolor=NAVY, linewidth=0.9),
    )
    ax.set_xticks(xw)
    ax.set_xticklabels(wf_labels, fontsize=8)
    ax.set_ylabel("Minutes per Shift (Net 450 min)")
    ax.set_ylim(0, 520)
    ax.set_title("B. Winding OEE Six Big Losses Waterfall (Baseline)")
    ax.grid(axis="y", alpha=0.6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel 3: SMED Internal -> External Changeover Audit
    ax = axes[1, 0]
    smed_sub = smed_df[smed_df["time_before_min"] > 0].copy().reset_index(drop=True)
    ys = np.arange(len(smed_sub))
    ax.barh(ys - 0.18, smed_sub["time_before_min"], height=0.35, color=SLATE, label="Before (Internal = 40.0 min)")
    after_colors = [TEAL if c == "External" else BLUE for c in smed_sub["class_after"]]
    ax.barh(ys + 0.18, smed_sub["time_after_min"], height=0.35, color=after_colors, label="Assumed Target Internal = 15.0 min (−62.5%)")
    for i, r in smed_sub.iterrows():
        ax.text(r["time_before_min"] + 0.12, i - 0.18, f"{r['time_before_min']:.1f}", va="center", fontsize=7.5, color="#334155")
        tag = "EXT" if r["class_after"] == "External" else f"{r['time_after_min']:.1f}"
        ax.text(r["time_after_min"] + 0.12, i + 0.18, tag, va="center", fontsize=7.5, fontweight="bold", color=TEAL if tag == "EXT" else BLUE)
    ax.set_yticks(ys)
    ax.set_yticklabels([f"{r.item_id}: {r.description[:28]}" for r in smed_sub.itertuples()], fontsize=7.6)
    ax.invert_yaxis()
    ax.set_xlabel("Internal Machine-Stopped Time (min)")
    ax.set_xlim(0, 8.0)
    ax.set_title("C. SMED Winding Changeover: Internal → External")
    p_bef = mpatches.Patch(color=SLATE, label="Before (40.0 min)")
    p_int = mpatches.Patch(color=BLUE, label="Assumed Target: Internal")
    p_ext = mpatches.Patch(color=TEAL, label="Assumed Target: External (EXT)")
    ax.legend(handles=[p_bef, p_int, p_ext], loc="lower right", fontsize=7.6, frameon=True, facecolor=BG_LIGHT)
    ax.grid(axis="x", alpha=0.6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel 4: VSM Lead Time (NVA Queue Days) Before vs Assumed Target
    ax = axes[1, 1]
    v_labels = [s[0] for s in vsm["steps_before"]]
    vb = [s[1] for s in vsm["steps_before"]]
    va = [s[1] for s in vsm["steps_after"]]
    xv = np.arange(len(v_labels))
    w = 0.36
    b_v1 = ax.bar(xv - w / 2, vb, w, color=AMBER, label=f"Baseline ({vsm['total_lead_time_before_days']:.1f} d | VA {vsm['total_va_before_sec']}s)")
    b_v2 = ax.bar(xv + w / 2, va, w, color=TEAL, label=f"Assumed Target ({vsm['total_lead_time_after_days']:.1f} d | −{vsm['lead_time_reduction_pct']:.1f}%)")
    for bar in b_v1:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.18, f"{bar.get_height():.1f}", ha="center", va="bottom", fontsize=7.5)
    for bar in b_v2:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.18, f"{bar.get_height():.1f}", ha="center", va="bottom", fontsize=7.5, color=TEAL, fontweight="bold")
    ax.text(
        0.50, 0.95,
        f"PCE Baseline: {vsm['pce_before_pct']:.3f}%  |  Target: {vsm['pce_after_pct']:.3f}%\nRPW Line Eff: {rpw_metrics['baseline_efficiency_pct']:.1f}% → {rpw_metrics['rpw_efficiency_pct']:.1f}% ({rpw_metrics['baseline_stations']}→{rpw_metrics['rpw_stations']} stns)",
        transform=ax.transAxes,
        ha="center",
        va="top",
        fontsize=7.6,
        bbox=dict(boxstyle="round,pad=0.38", facecolor=BG_LIGHT, edgecolor=TEAL, linewidth=0.9),
    )
    ax.set_xticks(xv)
    ax.set_xticklabels([lbl.replace(" ", "\n") for lbl in v_labels], fontsize=7.6)
    ax.set_ylabel("Inventory / Queue Wait (Days)")
    ax.set_ylim(0, 12.2)
    ax.set_title("D. VSM End-to-End Lead Time (NVA Queue Days)")
    ax.legend(loc="upper right", bbox_to_anchor=(0.99, 0.78), fontsize=7.6, frameon=True, facecolor=BG_LIGHT)
    ax.grid(axis="y", alpha=0.6)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout(rect=[0, 0.01, 1, 0.95])
    out_path = CHARTS_DIR / "01_ie_takt_oee_smed_vsm.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[IE]   Saved chart -> {out_path.name}")


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    ts_raw = pd.read_csv(DATA_DIR / "time_study_and_layout.csv")
    pl_raw = pd.read_csv(DATA_DIR / "production_logs_90d.csv")
    smed_raw = pd.read_csv(DATA_DIR / "smed_and_fmea.csv")
    smed_df = smed_raw[smed_raw["record_type"] == "SMED"].copy()

    ts_sum = compute_time_study(ts_raw)
    rpw_df, rpw_metrics = run_rpw_line_balancing(takt_sec=45.0)
    oee_metrics = compute_oee_six_losses(pl_raw)
    vsm_metrics = compute_vsm_metrics()

    # From-To Spaghetti travel distance reduction
    travel_before = float(ts_sum["daily_travel_before_m"].sum())
    travel_after = float(ts_sum["daily_travel_after_m"].sum())
    travel_red_pct = round((1.0 - travel_after / travel_before) * 100.0, 1)

    # SMED totals
    smed_int_before = float(smed_df["time_before_min"].sum())
    smed_int_after = float(smed_df["time_after_min"].sum())
    smed_red_pct = round((1.0 - smed_int_after / smed_int_before) * 100.0, 1)

    # Save CSVs
    ts_sum.to_csv(RESULTS_DIR / "ie_time_study_summary.csv", index=False)
    rpw_df.to_csv(RESULTS_DIR / "ie_rpw_line_balance.csv", index=False)
    smed_df[["item_id", "description", "station_or_class_before", "class_after", "time_before_min", "time_after_min", "action_or_control"]].to_csv(
        RESULTS_DIR / "ie_smed_audit.csv", index=False
    )

    summary = {
        "oee": oee_metrics,
        "rpw": rpw_metrics,
        "smed": {
            "internal_before_min": round(smed_int_before, 1),
            "internal_after_min": round(smed_int_after, 1),
            "reduction_pct": smed_red_pct,
            "externalized_elements": int(((smed_df["station_or_class_before"] == "Internal") & (smed_df["class_after"] == "External")).sum()),
        },
        "spaghetti_layout": {
            "daily_travel_before_m": round(travel_before, 1),
            "daily_travel_after_m": round(travel_after, 1),
            "reduction_pct": travel_red_pct,
        },
        "vsm": {
            k: v for k, v in vsm_metrics.items() if not k.startswith("steps_")
        },
    }
    (RESULTS_DIR / "summary_ie.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    make_chart(ts_sum, oee_metrics, smed_df, vsm_metrics, rpw_metrics)
    print(
        f"[IE]   OEE {oee_metrics['baseline_oee_pct']:.1f}% -> {oee_metrics['post_oee_pct']:.1f}% | "
        f"Good/day {oee_metrics['baseline_good_units_day']:.0f} -> {oee_metrics['post_good_units_day']:.0f} | "
        f"SMED {smed_int_before:.1f}->{smed_int_after:.1f}m | "
        f"RPW Eff {rpw_metrics['baseline_efficiency_pct']:.1f}%->{rpw_metrics['rpw_efficiency_pct']:.1f}%"
    )


if __name__ == "__main__":
    main()
