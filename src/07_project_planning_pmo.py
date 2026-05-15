"""
07_project_planning_pmo.py
--------------------------
Module 5 — Project Planning, Scheduling & PMO Governance (Zero-OR):
  1. Pure-Python DAG CPM (ES, EF, LS, LF, Total Float, Free Float, Critical Path)
  2. PERT Probabilistic Scheduling (expected t_e, variance, P(finish <= 16 wks)
     via scipy.stats.norm.cdf)
  3. Greedy Analytical Time-Cost Crashing Curve (crashing 16 -> 14 weeks)
  4. Resource Histogram & Float-Based Leveling Heuristic (zero schedule slip)
  5. Week-8 Earned Value Management (PV, EV, AC, SV, CV, SPI, CPI, EAC, ETC, VAC, TCPI)
     + S-Curve
  6. Risk Register Matrix Summary

Outputs:
  - outputs/charts/06_project_gantt_pert_crashing_evm.png (300 DPI)
  - outputs/results/pmo_*.csv & summary_pmo.json
"""

from __future__ import annotations

import json
import math
from collections import deque
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.stats import norm
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches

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


def parse_preds(val: object) -> list[str]:
    if pd.isna(val) or str(val).strip() == "":
        return []
    return [p.strip() for p in str(val).split(",") if p.strip()]


def run_cpm(tasks: list[dict], durations: dict[str, float]) -> tuple[dict[str, dict], float, list[str]]:
    """Pure-Python topological DAG Forward & Backward Pass CPM."""
    ids = [t["task_id"] for t in tasks]
    preds = {t["task_id"]: parse_preds(t["predecessors"]) for t in tasks}
    succs: dict[str, list[str]] = {tid: [] for tid in ids}
    indeg: dict[str, int] = {tid: len(preds[tid]) for tid in ids}
    for tid in ids:
        for p in preds[tid]:
            succs[p].append(tid)

    # Kahn topological sort
    q = deque([tid for tid in ids if indeg[tid] == 0])
    topo = []
    while q:
        u = q.popleft()
        topo.append(u)
        for v in succs[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                q.append(v)
    assert len(topo) == len(ids), "Cycle detected in project task DAG!"

    es, ef = {}, {}
    for u in topo:
        es[u] = max((ef[p] for p in preds[u]), default=0.0)
        ef[u] = round(es[u] + durations[u], 4)

    proj_dur = max(ef.values())

    ls, lf = {}, {}
    for u in reversed(topo):
        lf[u] = min((ls[s] for s in succs[u]), default=proj_dur)
        ls[u] = round(lf[u] - durations[u], 4)

    sched = {}
    crit_path = []
    for u in ids:
        tf = round(ls[u] - es[u], 4)
        ff = round((min((es[s] for s in succs[u]), default=proj_dur)) - ef[u], 4)
        is_crit = abs(tf) < 1e-6
        if is_crit:
            crit_path.append(u)
        sched[u] = {
            "dur": durations[u],
            "ES": es[u],
            "EF": ef[u],
            "LS": ls[u],
            "LF": lf[u],
            "TF": tf,
            "FF": ff,
            "is_critical": is_crit,
        }
    return sched, round(proj_dur, 4), crit_path


def run_greedy_crashing(tasks: list[dict], target_dur: float = 14.0) -> list[dict]:
    """
    Manual greedy analytical Time-Cost Crashing:
    At each 1.0-week step, inspect critical tasks with remaining crash_limit > 0
    and crash the lowest crash_cost_per_wk task on each active critical path.
    (Zero-OR heuristic: recomputes CPM after each crash step.)
    """
    tmap = {t["task_id"]: t for t in tasks}
    durs = {t["task_id"]: float(t["ml_m_wk"]) for t in tasks}
    crashed_so_far = {t["task_id"]: 0.0 for t in tasks}
    cum_crash_cost = 0.0
    base_cost = sum(float(t["normal_cost_inr_lakh"]) for t in tasks)

    sched, cur_dur, cp = run_cpm(tasks, durs)
    history = [
        {
            "step": 0,
            "project_dur_wk": cur_dur,
            "crashed_task": "Baseline",
            "inc_crash_cost_lakh": 0.0,
            "cum_crash_cost_lakh": 0.0,
            "total_cost_lakh": round(base_cost, 2),
            "critical_path": " -> ".join(cp),
        }
    ]

    step = 0
    while cur_dur > target_dur + 1e-6 and step < 10:
        step += 1
        # Eligible critical tasks with remaining crash headroom >= 1.0 wk
        candidates = [
            tid for tid in cp
            if (float(tmap[tid]["crash_limit_wk"]) - crashed_so_far[tid]) >= 1.0
        ]
        if not candidates:
            break
        # Pick cheapest crash cost per week
        best_tid = min(candidates, key=lambda tid: float(tmap[tid]["crash_cost_per_wk_lakh"]))
        c_cost = float(tmap[best_tid]["crash_cost_per_wk_lakh"])
        durs[best_tid] -= 1.0
        crashed_so_far[best_tid] += 1.0
        cum_crash_cost += c_cost
        prev_dur = cur_dur
        sched, cur_dur, cp = run_cpm(tasks, durs)

        history.append(
            {
                "step": step,
                "project_dur_wk": cur_dur,
                "crashed_task": f"{best_tid} (−1 wk, saved {prev_dur - cur_dur:.1f}w)",
                "inc_crash_cost_lakh": round(c_cost, 2),
                "cum_crash_cost_lakh": round(cum_crash_cost, 2),
                "total_cost_lakh": round(base_cost + cum_crash_cost, 2),
                "critical_path": " -> ".join(cp),
            }
        )
    return history


def build_resource_load(tasks: list[dict], starts: dict[str, float], durs: dict[str, float], horizon: int = 16) -> np.ndarray:
    """Computes technician count needed per integer week slot [1..horizon]."""
    load = np.zeros(horizon, dtype=float)
    for t in tasks:
        tid = t["task_id"]
        s = starts[tid]
        e = s + durs[tid]
        crew = float(t["technicians_per_wk"])
        for w in range(horizon):
            # Week slot is [w, w+1); overlap check
            if min(e, w + 1.0) - max(s, float(w)) > 1e-6:
                load[w] += crew
    return load


def float_based_resource_leveling(tasks: list[dict], sched: dict[str, dict], horizon: int = 16) -> tuple[np.ndarray, np.ndarray, dict[str, float]]:
    """
    Manual Float-Based Leveling Heuristic:
    Fixes all critical tasks (TF=0). Processes non-critical tasks in ascending TF order,
    evaluating integer/0.5-wk shifts within [ES, LS] respecting predecessor constraints
    to minimize peak technician load (and sum of squared deviations).
    Zero schedule slip!
    """
    durs = {t["task_id"]: float(t["ml_m_wk"]) for t in tasks}
    preds = {t["task_id"]: parse_preds(t["predecessors"]) for t in tasks}
    es_starts = {t["task_id"]: sched[t["task_id"]]["ES"] for t in tasks}
    lvl_starts = dict(es_starts)

    before_load = build_resource_load(tasks, es_starts, durs, horizon)

    non_crit = sorted(
        [t for t in tasks if not sched[t["task_id"]]["is_critical"]],
        key=lambda t: (sched[t["task_id"]]["TF"], -float(t["technicians_per_wk"])),
    )

    for _ in range(2):  # 2 greedy passes converge cleanly
        for t in non_crit:
            tid = t["task_id"]
            min_s = max((lvl_starts[p] + durs[p] for p in preds[tid]), default=0.0)
            # Also must finish before any successor's current start
            succs_of_t = [x["task_id"] for x in tasks if tid in preds[x["task_id"]]]
            max_end = min((lvl_starts[s] for s in succs_of_t), default=float(horizon))
            max_s = max(min_s, max_end - durs[tid])

            best_s = lvl_starts[tid]
            cur_load = build_resource_load(tasks, lvl_starts, durs, horizon)
            best_score = (float(cur_load.max()), float(np.sum(cur_load**2)))

            cand = min_s
            while cand <= max_s + 1e-6:
                lvl_starts[tid] = round(cand, 2)
                cl = build_resource_load(tasks, lvl_starts, durs, horizon)
                sc = (float(cl.max()), float(np.sum(cl**2)))
                if sc < best_score:
                    best_score = sc
                    best_s = round(cand, 2)
                cand += 0.5
            lvl_starts[tid] = best_s

    after_load = build_resource_load(tasks, lvl_starts, durs, horizon)
    return before_load, after_load, lvl_starts


def compute_evm(tasks: list[dict], sched: dict[str, dict], status_wk: int = 8) -> tuple[dict, pd.DataFrame]:
    """
    Exact linear time-phased PV, Week-8 EV & AC, and standard PMI EVM indices:
      SPI = EV / PV, CPI = EV / AC, EAC = BAC / CPI, ETC = EAC - AC,
      VAC = BAC - EAC, TCPI = (BAC - EV) / (BAC - AC)
    """
    bac = sum(float(t["normal_cost_inr_lakh"]) for t in tasks)
    weeks = list(range(1, 17))
    pv_cum = []
    ev_wk8 = 0.0
    ac_wk8 = 0.0

    for w in weeks:
        pv_w = 0.0
        for t in tasks:
            tid = t["task_id"]
            es = sched[tid]["ES"]
            ef = sched[tid]["EF"]
            dur = ef - es
            cost = float(t["normal_cost_inr_lakh"])
            if w <= es:
                frac = 0.0
            elif w >= ef:
                frac = 1.0
            else:
                frac = (w - es) / dur
            pv_w += cost * frac
        pv_cum.append(round(pv_w, 3))

    for t in tasks:
        cost = float(t["normal_cost_inr_lakh"])
        ev_wk8 += cost * (float(t["wk8_pct_complete"]) / 100.0)
        ac_wk8 += float(t["wk8_actual_cost_inr_lakh"])

    pv_wk8 = pv_cum[status_wk - 1]
    sv = ev_wk8 - pv_wk8
    cv = ev_wk8 - ac_wk8
    spi = ev_wk8 / pv_wk8
    cpi = ev_wk8 / ac_wk8
    eac = bac / cpi
    etc = eac - ac_wk8
    vac = bac - eac
    tcpi = (bac - ev_wk8) / (bac - ac_wk8)

    # Build S-curve dataframe (actual EV/AC tracked W1..W8 proportional to PV ramp)
    ev_curve = [None] * 16
    ac_curve = [None] * 16
    for w in range(1, status_wk + 1):
        ratio_pv = pv_cum[w - 1] / pv_wk8
        ev_curve[w - 1] = round(ev_wk8 * ratio_pv, 2)
        ac_curve[w - 1] = round(ac_wk8 * ratio_pv, 2)

    eac_proj = [None] * 16
    for w in range(status_wk, 17):
        frac_rem = (w - status_wk) / (16 - status_wk)
        eac_proj[w - 1] = round(ac_wk8 + etc * frac_rem, 2)

    scurve_df = pd.DataFrame(
        {
            "week": weeks,
            "PV_cum_lakh": [round(x, 2) for x in pv_cum],
            "EV_cum_lakh": ev_curve,
            "AC_cum_lakh": ac_curve,
            "EAC_forecast_lakh": eac_proj,
        }
    )

    evm = {
        "status_week": status_wk,
        "BAC_lakh": round(bac, 2),
        "PV_wk8_lakh": round(pv_wk8, 2),
        "EV_wk8_lakh": round(ev_wk8, 2),
        "AC_wk8_lakh": round(ac_wk8, 2),
        "SV_lakh": round(sv, 2),
        "CV_lakh": round(cv, 2),
        "SPI": round(spi, 4),
        "CPI": round(cpi, 4),
        "EAC_lakh": round(eac, 2),
        "ETC_lakh": round(etc, 2),
        "VAC_lakh": round(vac, 2),
        "TCPI": round(tcpi, 4),
        "est_completion_wk_at_spi": round(16.0 / spi, 1),
    }
    return evm, scurve_df


def make_chart(
    wbs_df: pd.DataFrame,
    sched: dict[str, dict],
    load_bef: np.ndarray,
    load_aft: np.ndarray,
    pert_mu: float,
    pert_sd: float,
    prob_16: float,
    crash_hist: list[dict],
    scurve_df: pd.DataFrame,
    evm: dict,
) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(15.0, 10.0), facecolor="white")
    fig.suptitle(
        "Module 5 (Project Planning & PMO): CPM Gantt, Resource Leveling, PERT/Crashing & Week-8 EVM",
        fontsize=14,
        fontweight="bold",
        color=NAVY,
        y=0.98,
    )

    # Panel A: Critical-Path Gantt Chart w/ Total Float bars
    ax = axes[0, 0]
    y_pos = np.arange(len(wbs_df))
    for i, r in wbs_df.iterrows():
        s = sched[r["task_id"]]
        color = CORAL if s["is_critical"] else BLUE
        ax.barh(i, s["dur"], left=s["ES"], height=0.58, color=color, edgecolor="white", linewidth=0.5, alpha=0.92)
        if s["TF"] > 0.05:
            ax.barh(i, s["TF"], left=s["EF"], height=0.22, color="#CBD5E1", edgecolor=SLATE, linewidth=0.4, hatch="///", alpha=0.85)
    ax.axvline(8.0, color=AMBER, linestyle="--", linewidth=1.4, label="Status Date (Wk 8)")
    ax.axvline(16.0, color=NAVY, linestyle=":", linewidth=1.4, label="Target Finish (Wk 16)")
    ax.set_yticks(y_pos)
    ax.set_yticklabels([f"{r.task_id}: {r.task_name[:25]}" for r in wbs_df.itertuples()], fontsize=6.9)
    ax.invert_yaxis()
    ax.set_xlabel("Project Timeline (Weeks)")
    ax.set_xlim(0, 17.5)
    ax.set_title("A. Critical-Path Gantt Chart (18 Tasks, Total Float Shown)")
    p_c = mpatches.Patch(color=CORAL, label="Critical Path (TF=0)")
    p_nc = mpatches.Patch(color=BLUE, label="Non-Critical")
    p_tf = mpatches.Patch(facecolor="#CBD5E1", edgecolor=SLATE, hatch="///", label="Total Float")
    ax.legend(handles=[p_c, p_nc, p_tf], loc="lower left", fontsize=7.0, frameon=True, facecolor=BG_LIGHT)
    ax.grid(axis="x", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel B: Resource Histogram & Float-Based Leveling
    ax = axes[0, 1]
    wks = np.arange(1, 17)
    w = 0.38
    ax.bar(wks - w / 2, load_bef, w, color=AMBER, alpha=0.88, label=f"Early-Start (Peak = {int(load_bef.max())} tech)")
    ax.bar(wks + w / 2, load_aft, w, color=TEAL, alpha=0.92, label=f"Float-Leveled (Peak = {int(load_aft.max())} tech)")
    ax.axhline(load_bef.max(), color=CORAL, linestyle=":", linewidth=1.0)
    ax.axhline(load_aft.max(), color=TEAL, linestyle="--", linewidth=1.2)
    ax.set_xticks(wks)
    ax.set_xlabel("Project Week")
    ax.set_ylabel("Assigned Technicians / Week")
    ax.set_ylim(0, max(load_bef.max(), 12) * 1.25)
    ax.set_title("B. Crew Resource Histogram: Before vs. Float-Based Leveling")
    ax.legend(loc="upper right", fontsize=8, frameon=True, facecolor=BG_LIGHT)
    ax.grid(axis="y", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel C: Dual — PERT Completion PDF & Greedy Time-Cost Crashing Curve
    ax = axes[1, 0]
    xs = np.linspace(pert_mu - 3.6 * pert_sd, pert_mu + 3.6 * pert_sd, 200)
    pdf = norm.pdf(xs, pert_mu, pert_sd)
    ax.plot(xs, pdf, color=NAVY, linewidth=2.2, label=f"PERT N(μ={pert_mu:.2f}w, σ={pert_sd:.2f}w)")
    ax.fill_between(xs[xs <= 16.0], pdf[xs <= 16.0], color=TEAL, alpha=0.35, label=f"P(≤16 wks) = {prob_16*100:.1f}%")
    ax.axvline(16.0, color=CORAL, linestyle="--", linewidth=1.4, label="16-Wk Deadline")
    ax.set_xlabel("Completion Duration (Weeks)")
    ax.set_ylabel("PERT Probability Density", color=NAVY)
    ax.set_title("C. PERT Finish Probability & Crashing Trade-Off Curve")

    # Inset crash cost curve cleanly placed in upper-right corner without hitting bell peak
    ax.set_xlim(14.3, 19.6)
    ax.set_ylim(0, max(pdf) * 1.32)
    ax_in = ax.inset_axes([0.61, 0.54, 0.36, 0.38])
    ch_d = [h["project_dur_wk"] for h in crash_hist]
    ch_c = [h["total_cost_lakh"] for h in crash_hist]
    ax_in.plot(ch_d, ch_c, marker="o", color=CORAL, linewidth=2.0, markersize=5)
    for d, c in zip(ch_d, ch_c):
        ax_in.text(d, c + 0.42, f"{c:.1f}L", ha="center", fontsize=6.4, fontweight="bold", color=CORAL)
    ax_in.set_title("Crash Curve (16→14w)", fontsize=7.3, fontweight="bold")
    ax_in.set_xlabel("Weeks", fontsize=6.8)
    ax_in.set_ylabel("INR Lakh", fontsize=6.8)
    ax_in.set_xticks(ch_d)
    ax_in.set_xticklabels([f"{int(d)}w" for d in ch_d])
    ax_in.set_ylim(min(ch_c) - 1.0, max(ch_c) + 1.8)
    ax_in.invert_xaxis()
    ax_in.tick_params(labelsize=6.5)
    ax_in.grid(alpha=0.4)
    ax.legend(loc="upper left", fontsize=7.4, frameon=True, facecolor=BG_LIGHT)
    ax.grid(alpha=0.45)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel D: Week-8 EVM S-Curve (PV, EV, AC, EAC forecast)
    ax = axes[1, 1]
    wk = scurve_df["week"]
    ax.plot(wk, scurve_df["PV_cum_lakh"], color=NAVY, linewidth=2.2, label="PV (Planned Value)")
    ev_mask = scurve_df["EV_cum_lakh"].notna()
    ac_mask = scurve_df["AC_cum_lakh"].notna()
    ea_mask = scurve_df["EAC_forecast_lakh"].notna()
    ax.plot(wk[ev_mask], scurve_df.loc[ev_mask, "EV_cum_lakh"], color=TEAL, marker="o", markersize=4.5, linewidth=2.2, label="EV (Earned Value)")
    ax.plot(wk[ac_mask], scurve_df.loc[ac_mask, "AC_cum_lakh"], color=CORAL, marker="s", markersize=4.5, linewidth=2.2, label="AC (Actual Cost)")
    ax.plot(wk[ea_mask], scurve_df.loc[ea_mask, "EAC_forecast_lakh"], color=AMBER, linestyle="--", linewidth=2.0, label=f"EAC Forecast ({evm['EAC_lakh']:.1f} L)")
    ax.axvline(8, color=SLATE, linestyle=":", linewidth=1.2)
    ax.axhline(evm["BAC_lakh"], color=NAVY, linestyle=":", linewidth=1.0, alpha=0.6)
    ax.text(
        0.02, 0.96,
        f"Week-8 EVM Scorecard (BAC = INR {evm['BAC_lakh']:.1f} L)\n"
        f"SPI = {evm['SPI']:.3f}  |  CPI = {evm['CPI']:.3f}\n"
        f"SV  = {evm['SV_lakh']:+.2f} L |  CV  = {evm['CV_lakh']:+.2f} L\n"
        f"EAC = {evm['EAC_lakh']:.2f} L |  VAC = {evm['VAC_lakh']:+.2f} L\n"
        f"TCPI = {evm['TCPI']:.3f}  |  Est. Dur: {evm['est_completion_wk_at_spi']:.1f} wk",
        transform=ax.transAxes, va="top", fontsize=7.6,
        bbox=dict(boxstyle="round,pad=0.38", facecolor=BG_LIGHT, edgecolor=NAVY, linewidth=0.9),
    )
    ax.set_xticks(range(1, 17))
    ax.set_xlabel("Project Week")
    ax.set_ylabel("Cumulative Cost (INR Lakh)")
    ax.set_ylim(0, max(evm["EAC_lakh"], 88) * 1.12)
    ax.set_title("D. Week-8 Earned Value S-Curve (PV · EV · AC · EAC)")
    ax.legend(loc="lower right", fontsize=7.6, frameon=True, facecolor=BG_LIGHT)
    ax.grid(alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout(rect=[0, 0.01, 1, 0.95])
    out_path = CHARTS_DIR / "06_project_gantt_pert_crashing_evm.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[PMO]  Saved chart -> {out_path.name}")


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    wbs_df = pd.read_csv(DATA_DIR / "project_wbs_pert_evm.csv")
    risk_df = pd.read_csv(DATA_DIR / "project_risk_register.csv")
    tasks = wbs_df.to_dict(orient="records")

    # 1. Deterministic CPM on Most Likely duration m
    durs_m = {t["task_id"]: float(t["ml_m_wk"]) for t in tasks}
    sched, proj_dur_m, crit_path = run_cpm(tasks, durs_m)

    # 2. PERT expected duration & variance on Critical Path
    pert_te = {t["task_id"]: (float(t["opt_a_wk"]) + 4 * float(t["ml_m_wk"]) + float(t["pess_b_wk"])) / 6.0 for t in tasks}
    pert_var = {t["task_id"]: ((float(t["pess_b_wk"]) - float(t["opt_a_wk"])) / 6.0) ** 2 for t in tasks}

    pert_mu = sum(pert_te[tid] for tid in crit_path)
    pert_cp_var = sum(pert_var[tid] for tid in crit_path)
    pert_sd = math.sqrt(pert_cp_var)
    prob_16 = float(norm.cdf(16.0, loc=pert_mu, scale=pert_sd))
    prob_17 = float(norm.cdf(17.0, loc=pert_mu, scale=pert_sd))

    # 3. Greedy Crashing down to 14.0 weeks
    crash_hist = run_greedy_crashing(tasks, target_dur=14.0)

    # 4. Float-Based Resource Leveling
    load_bef, load_aft, lvl_starts = float_based_resource_leveling(tasks, sched, horizon=16)

    # 5. Week-8 EVM
    evm, scurve_df = compute_evm(tasks, sched, status_wk=8)

    # Export enriched CPM/PERT schedule CSV
    rows_out = []
    for t in tasks:
        tid = t["task_id"]
        s = sched[tid]
        rows_out.append(
            {
                "task_id": tid,
                "wbs_code": t["wbs_code"],
                "task_name": t["task_name"],
                "workstream": t["workstream"],
                "owner_role": t["owner_role"],
                "predecessors": t["predecessors"] if pd.notna(t["predecessors"]) else "-",
                "opt_a_wk": t["opt_a_wk"],
                "ml_m_wk": t["ml_m_wk"],
                "pess_b_wk": t["pess_b_wk"],
                "pert_te_wk": round(pert_te[tid], 2),
                "pert_var": round(pert_var[tid], 4),
                "ES": s["ES"],
                "EF": s["EF"],
                "LS": s["LS"],
                "LF": s["LF"],
                "TF": s["TF"],
                "FF": s["FF"],
                "leveled_start_wk": lvl_starts[tid],
                "is_critical": "YES" if s["is_critical"] else "NO",
                "normal_cost_inr_lakh": t["normal_cost_inr_lakh"],
                "technicians_per_wk": t["technicians_per_wk"],
                "wk8_pct_complete": t["wk8_pct_complete"],
                "wk8_actual_cost_inr_lakh": t["wk8_actual_cost_inr_lakh"],
            }
        )
    cpm_out_df = pd.DataFrame(rows_out)
    cpm_out_df.to_csv(RESULTS_DIR / "pmo_cpm_pert_schedule.csv", index=False)
    pd.DataFrame(crash_hist).to_csv(RESULTS_DIR / "pmo_crashing_curve.csv", index=False)
    scurve_df.to_csv(RESULTS_DIR / "pmo_evm_scurve.csv", index=False)
    risk_df.to_csv(RESULTS_DIR / "pmo_risk_register.csv", index=False)

    summary = {
        "cpm": {
            "deterministic_duration_wk": proj_dur_m,
            "critical_path": crit_path,
            "critical_path_str": " -> ".join(crit_path),
            "critical_task_count": len(crit_path),
        },
        "pert": {
            "expected_duration_wk": round(pert_mu, 2),
            "cp_variance": round(pert_cp_var, 4),
            "cp_std_dev_wk": round(pert_sd, 3),
            "prob_finish_le_16_wk_pct": round(prob_16 * 100.0, 1),
            "prob_finish_le_17_wk_pct": round(prob_17 * 100.0, 1),
        },
        "crashing": {
            "target_duration_wk": crash_hist[-1]["project_dur_wk"],
            "weeks_saved": round(proj_dur_m - crash_hist[-1]["project_dur_wk"], 1),
            "incremental_crash_cost_lakh": crash_hist[-1]["cum_crash_cost_lakh"],
            "crashed_total_cost_lakh": crash_hist[-1]["total_cost_lakh"],
        },
        "resource_leveling": {
            "peak_before_tech": int(load_bef.max()),
            "peak_after_tech": int(load_aft.max()),
            "peak_reduction_pct": round((1.0 - load_aft.max() / load_bef.max()) * 100.0, 1),
            "variance_before": round(float(np.var(load_bef)), 2),
            "variance_after": round(float(np.var(load_aft)), 2),
        },
        "evm": evm,
        "risks": {
            "total_risks": int(len(risk_df)),
            "critical_high_count": int((risk_df["risk_score"] >= 12).sum()),
            "top_risk": str(risk_df.sort_values("risk_score", ascending=False)["risk_title"].iloc[0]),
            "top_score": int(risk_df["risk_score"].max()),
        },
    }
    (RESULTS_DIR / "summary_pmo.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    make_chart(wbs_df, sched, load_bef, load_aft, pert_mu, pert_sd, prob_16, crash_hist, scurve_df, evm)
    print(
        f"[PMO]  CP={proj_dur_m:.1f}w | PERT={pert_mu:.2f}w (σ={pert_sd:.2f}, P≤16w={prob_16*100:.1f}%) | "
        f"Peak Crew {int(load_bef.max())}->{int(load_aft.max())} | "
        f"EVM SPI={evm['SPI']:.3f}, CPI={evm['CPI']:.3f}, EAC=INR {evm['EAC_lakh']:.2f} L"
    )


if __name__ == "__main__":
    main()
