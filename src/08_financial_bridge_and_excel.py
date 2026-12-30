"""
08_financial_bridge_and_excel.py
--------------------------------
Financial Bridge, Sensitivity Analysis, Fair Capex Tests & 9-Tab Excel Scorecard:
  1. Cost-to-Serve Waterfall (INR/unit): Baseline -> Assumed Target
  2. Sensitivity Analysis at 0%, 25%, 50%, 75%, 100% of assumed gains
     (scaling A, P, Q, OpEx savings, and WC release consistently; FULL INR 80 L cost)
     PLUS ex-WC (recurring OpEx only) check
  3. Exact Break-Even Shares:
       - Minimum share of assumed gains to reach 1,200 good units/day
       - Minimum share for NPV > 0 (incl. 75% WC release and OpEx-only ex-WC)
  4. Fair Comparison Audit for Option C (INR 4.5 Cr New Winding Line):
       - Documents every assumption behind Option C's previously coded cash flows
       - Tests 5 apples-to-apples cases (Original, Equal WC & OpEx, +70% Y3 residual,
         5-yr horizon w/ and w/o 50% residual, Original upside + Eq WC + Residual)
       - Computes break-even extra annual margin needed for C to tie B
  5. Formatted 9-tab Excel Workbook:
       outputs/results/ApexMotion_Master_Scorecard.xlsx
     Tabs:
       1. Executive_Summary
       2. Sensitivity_Capex_Tests (live Excel formulas!)
       3. IE_OEE_SMED_VSM
       4. Ops_SPC_Stats
       5. SC_ABCXYZ_MRP
       6. Logistics_OTIF_Freight
       7. Project_CPM_PERT
       8. Project_EVM_Risks
       9. Financial_Capex_Bridge
  6. Chart: outputs/charts/07_cost_to_serve_and_capex_bridge.png (2x2, 300 DPI)
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "outputs" / "results"
CHARTS_DIR = ROOT / "outputs" / "charts"

NAVY = "#1B365D"
TEAL = "#0D9488"
AMBER = "#D97706"
CORAL = "#DC2626"
BLUE = "#3B82F6"
SLATE = "#64748B"
BG_LIGHT = "#F8FAFC"

# Excel styling primitives
HEADER_FILL = PatternFill("solid", fgColor="1B365D")
ALT_FILL = PatternFill("solid", fgColor="F1F5F9")
HIGHLIGHT_FILL = PatternFill("solid", fgColor="DCFCE7")
WARN_FILL = PatternFill("solid", fgColor="FEF3C7")
HEADER_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
TITLE_FONT = Font(name="Calibri", size=13, bold=True, color="1B365D")
BODY_FONT = Font(name="Calibri", size=9.5, color="0F172A")
BOLD_FONT = Font(name="Calibri", size=9.5, bold=True, color="0F172A")
THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 9,
        "axes.titlesize": 10.5,
        "axes.titleweight": "bold",
        "axes.edgecolor": "#CBD5E1",
        "axes.linewidth": 0.8,
        "grid.color": "#E2E8F0",
        "grid.linewidth": 0.6,
    }
)


def load_summaries() -> dict:
    return {
        "ie": json.loads((RESULTS_DIR / "summary_ie.json").read_text(encoding="utf-8")),
        "ops": json.loads((RESULTS_DIR / "summary_ops.json").read_text(encoding="utf-8")),
        "sc": json.loads((RESULTS_DIR / "summary_sc.json").read_text(encoding="utf-8")),
        "log": json.loads((RESULTS_DIR / "summary_logistics.json").read_text(encoding="utf-8")),
        "pmo": json.loads((RESULTS_DIR / "summary_pmo.json").read_text(encoding="utf-8")),
    }


def npv_calc(cfs: list[float], rate: float) -> float:
    return sum(c / ((1.0 + rate) ** t) for t, c in enumerate(cfs))


def payback_years(cfs: list[float]) -> float | None:
    cum = cfs[0]
    if cum >= 0:
        return 0.0
    for t in range(1, len(cfs)):
        prev = cum
        cum += cfs[t]
        if cum >= 0 and cfs[t] > 0:
            return round((t - 1) + abs(prev) / cfs[t], 2)
    return None


def compute_sensitivity(s: dict, opex100: float, wc100: float, wacc: float = 0.12) -> dict:
    """
    Scales ALL assumed gains consistently from baseline (f=0) to assumed target (f=1),
    keeping the FULL INR 80.0 L Year-0 investment.
    """
    ie = s["ie"]["oee"]
    a0 = ie["baseline_availability_pct"] / 100.0
    a1 = ie["post_availability_pct"] / 100.0
    p0 = ie["baseline_performance_pct"] / 100.0
    p1 = ie["post_performance_pct"] / 100.0
    q0 = ie["baseline_quality_pct"] / 100.0
    q1 = ie["post_quality_pct"] / 100.0
    max_units_day = (ie["available_min_per_shift"] * 2.0 * 60.0) / ie["ideal_ct_sec"]  # 1,500 u/day

    def eval_at(f: float) -> dict:
        a = a0 + f * (a1 - a0)
        p = p0 + f * (p1 - p0)
        q = q0 + f * (q1 - q0)
        oee = a * p * q
        good = max_units_day * oee
        opex = opex100 * f
        wc = wc100 * f
        # Same ramp as baseline Option B: 72% OpEx in Y1, 100% Y2/Y3; WC 50% Y1 + 25% Y2 (=75% total)
        y1 = opex * 0.72 + wc * 0.50
        y2 = opex + wc * 0.25
        y3 = opex
        cfs = [-80.0, y1, y2, y3]
        npv = npv_calc(cfs, wacc)
        pb = payback_years(cfs)

        # Ex-WC sensitivity (recurring OpEx savings only, zero one-time WC credit)
        cfs_ex = [-80.0, opex * 0.72, opex, opex]
        npv_ex = npv_calc(cfs_ex, wacc)
        pb_ex = payback_years(cfs_ex)
        return {
            "gain_share_pct": round(f * 100.0, 1),
            "availability_pct": round(a * 100.0, 2),
            "performance_pct": round(p * 100.0, 2),
            "quality_pct": round(q * 100.0, 2),
            "oee_pct": round(oee * 100.0, 2),
            "good_units_day": round(good, 1),
            "annual_opex_saving_lakh": round(opex, 2),
            "wc_release_100_lakh": round(wc, 1),
            "wc_realized_75_lakh": round(wc * 0.75, 1),
            "capex_lakh": 80.0,
            "npv_incl_wc_lakh": round(npv, 2),
            "payback_incl_wc_yrs": pb,
            "npv_ex_wc_lakh": round(npv_ex, 2),
            "payback_ex_wc_yrs": pb_ex,
        }

    grid = [eval_at(pct / 100.0) for pct in (0, 25, 50, 75, 100)]

    # Exact break-even share for 1,200 good units/day (closed-form bisection, zero solver deps)
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if eval_at(mid)["good_units_day"] < 1200.0:
            lo = mid
        else:
            hi = mid
    f_1200 = (lo + hi) / 2.0
    ev_1200 = eval_at(f_1200)

    # Exact break-even share for NPV = 0 (strictly linear in f!)
    pv_100_incl = eval_at(1.0)["npv_incl_wc_lakh"] + 80.0
    pv_100_ex = eval_at(1.0)["npv_ex_wc_lakh"] + 80.0
    f_npv_incl = 80.0 / pv_100_incl
    f_npv_ex = 80.0 / pv_100_ex

    return {
        "table_0_to_100": grid,
        "breakeven": {
            "min_share_1200_uday_pct": round(f_1200 * 100.0, 1),
            "oee_at_1200_uday_pct": ev_1200["oee_pct"],
            "npv_at_1200_uday_lakh": ev_1200["npv_incl_wc_lakh"],
            "min_share_npv_pos_incl_wc_pct": round(f_npv_incl * 100.0, 1),
            "oee_at_npv_pos_incl_wc_pct": eval_at(f_npv_incl)["oee_pct"],
            "good_at_npv_pos_incl_wc_uday": eval_at(f_npv_incl)["good_units_day"],
            "min_share_npv_pos_ex_wc_pct": round(f_npv_ex * 100.0, 1),
            "oee_at_npv_pos_ex_wc_pct": eval_at(f_npv_ex)["oee_pct"],
            "good_at_npv_pos_ex_wc_uday": eval_at(f_npv_ex)["good_units_day"],
        },
        "fine_curve": {
            "shares": [round(x, 1) for x in np.linspace(0, 100, 101)],
            "good_units": [eval_at(x / 100.0)["good_units_day"] for x in np.linspace(0, 100, 101)],
            "npv_incl_wc": [eval_at(x / 100.0)["npv_incl_wc_lakh"] for x in np.linspace(0, 100, 101)],
            "npv_ex_wc": [eval_at(x / 100.0)["npv_ex_wc_lakh"] for x in np.linspace(0, 100, 101)],
        },
    }


def compute_fair_capex_tests(opex100: float, wc100: float, wacc: float = 0.12) -> dict:
    """
    Tests whether Option C (INR 4.5 Cr new line) was compared fairly against Option B (INR 80 L).
    All cash flows are pre-tax, unlevered, INR Lakh.
    """
    b_3y = [-80.0, round(opex100 * 0.72 + wc100 * 0.50, 2), round(opex100 + wc100 * 0.25, 2), round(opex100, 2)]
    c_orig = [-450.0, round(opex100 * 0.25, 2), round(opex100 * 1.18 + 38.0, 2), round(opex100 * 1.25 + 52.0, 2)]

    # Case 2: Equal WC release (75%, delayed 1 yr for C due to 12-mo build) & equal OpEx (no arbitrary +38/+52 or 1.18/1.25)
    c_eq_3y = [-450.0, round(opex100 * 0.25, 2), round(opex100 + wc100 * 0.50, 2), round(opex100 + wc100 * 0.25, 2)]

    # Case 3: Equal WC & OpEx + 70% straight-line Y3 residual on C (7/10 of 10-yr useful life = INR 315 L; 0% on B)
    c_res70_3y = [-450.0, c_eq_3y[1], c_eq_3y[2], round(c_eq_3y[3] + 315.0, 2)]

    # Case 4: 5-year horizon, equal WC & OpEx, no residual (then +50% residual on C = INR 225 L)
    b_5y = b_3y + [round(opex100, 2), round(opex100, 2)]
    c_5y_nores = c_eq_3y + [round(opex100, 2), round(opex100, 2)]
    c_5y_res50 = c_eq_3y + [round(opex100, 2), round(opex100 + 225.0, 2)]

    # Case 5: Original C upside multipliers (+1.18/+38, +1.25/+52) + Equal WC + 70% Y3 residual
    c_upside_full = [-450.0, round(opex100 * 0.25, 2), round(opex100 * 1.18 + 38.0 + wc100 * 0.50, 2), round(opex100 * 1.25 + 52.0 + wc100 * 0.25 + 315.0, 2)]

    cases = [
        {
            "case_id": "C1_Original_3yr_Asymmetric",
            "label": "1. Original 3-yr\n(as coded; no WC on C)",
            "horizon_yrs": 3,
            "b_cfs": b_3y,
            "c_cfs": c_orig,
            "b_npv_lakh": round(npv_calc(b_3y, wacc), 1),
            "c_npv_lakh": round(npv_calc(c_orig, wacc), 1),
            "notes": "Original baseline: excludes WC release from C, no residual value, includes unbacked Y2/Y3 add-ons (+38/+52 L, 1.18x/1.25x).",
        },
        {
            "case_id": "C2_Equal_WC_OpEx_3yr",
            "label": "2. Equal WC & OpEx\n(3-yr, no add-ons)",
            "horizon_yrs": 3,
            "b_cfs": b_3y,
            "c_cfs": c_eq_3y,
            "b_npv_lakh": round(npv_calc(b_3y, wacc), 1),
            "c_npv_lakh": round(npv_calc(c_eq_3y, wacc), 1),
            "notes": "Removes arbitrary add-ons; gives C same 75% WC release (delayed 1 yr for 12-mo build). Still no residual value.",
        },
        {
            "case_id": "C3_Equal_WC_Res70_3yr",
            "label": "3. +70% Y3 Residual\n(3-yr, 10-yr line life)",
            "horizon_yrs": 3,
            "b_cfs": b_3y,
            "c_cfs": c_res70_3y,
            "b_npv_lakh": round(npv_calc(b_3y, wacc), 1),
            "c_npv_lakh": round(npv_calc(c_res70_3y, wacc), 1),
            "notes": "Adds straight-line Year-3 residual on C (7/10 × 450 L = INR 315 L); B tooling/racking kept at INR 0 residual.",
        },
        {
            "case_id": "C4_Equal_WC_5yr_NoRes",
            "label": "4. 5-yr Horizon\n(Equal WC, no resid.)",
            "horizon_yrs": 5,
            "b_cfs": b_5y,
            "c_cfs": c_5y_nores,
            "b_npv_lakh": round(npv_calc(b_5y, wacc), 1),
            "c_npv_lakh": round(npv_calc(c_5y_nores, wacc), 1),
            "notes": "Extends evaluation to 5 years with equal recurring OpEx & 75% WC release; no residual credit on either option.",
        },
        {
            "case_id": "C5_Equal_WC_5yr_Res50",
            "label": "5. 5-yr + 50% Resid.\n(C 5/10 life left)",
            "horizon_yrs": 5,
            "b_cfs": b_5y,
            "c_cfs": c_5y_res50,
            "b_npv_lakh": round(npv_calc(b_5y, wacc), 1),
            "c_npv_lakh": round(npv_calc(c_5y_res50, wacc), 1),
            "notes": "5-year horizon plus straight-line residual on C (5/10 × 450 L = INR 225 L); B kept at INR 0 residual.",
        },
        {
            "case_id": "C6_OrigUpside_EqWC_Res70",
            "label": "6. Orig Upside +\nEq WC + 70% Resid.",
            "horizon_yrs": 3,
            "b_cfs": b_3y,
            "c_cfs": c_upside_full,
            "b_npv_lakh": round(npv_calc(b_3y, wacc), 1),
            "c_npv_lakh": round(npv_calc(c_upside_full, wacc), 1),
            "notes": "Most favorable test for C: keeps original 1.18x/+38 L & 1.25x/+52 L upside AND adds equal WC release + INR 315 L residual.",
        },
    ]

    # Break-even extra annual contribution margin (INR Lakh/yr) needed for C to match B NPV
    ann_y2_3 = sum(1.0 / ((1.0 + wacc) ** t) for t in range(2, 4))
    ann_y2_5 = sum(1.0 / ((1.0 + wacc) ** t) for t in range(2, 6))
    gap_3y_eq = npv_calc(b_3y, wacc) - npv_calc(c_eq_3y, wacc)
    gap_5y_nores = npv_calc(b_5y, wacc) - npv_calc(c_5y_nores, wacc)
    gap_5y_res50 = npv_calc(b_5y, wacc) - npv_calc(c_5y_res50, wacc)

    return {
        "cases": cases,
        "breakeven_extra_margin_lakh_yr": {
            "c_3yr_eq_wc_y2_y3": round(gap_3y_eq / ann_y2_3, 1),
            "c_5yr_no_res_y2_y5": round(gap_5y_nores / ann_y2_5, 1),
            "c_5yr_res50_y2_y5": round(gap_5y_res50 / ann_y2_5, 1),
        },
        "option_c_assumption_audit": [
            "Pre-tax, unlevered cash flows (@12% WACC); depreciation and tax shields excluded consistently across A, B, and C.",
            "Original Year-1 ramp = 25% of OpEx savings (assumes 12-month build/commissioning vs. 16-week build on Option B).",
            "Original Year-2 = 1.18x OpEx + INR 38.0 L; Year-3 = 1.25x OpEx + INR 52.0 L (typed-in add-ons without demand model backing).",
            "Original 3-year model omitted Working Capital release (INR 230.8 L) from Option C while crediting 75% (INR 173.1 L) to Option B.",
            "Original 3-year model charged 100% of INR 450 L upfront with zero residual value despite typical ~10-year equipment life.",
        ],
    }


def compute_financial_bridge(s: dict) -> dict:
    """Computes Cost-to-Serve INR/unit bridge, 3-Year NPV, Sensitivity & Fair Capex tests."""
    annual_units = 360000.0
    mfg_base = float(s["sc"]["c2c_cycle"]["avg_unit_cost_inr"])
    ot_ineff_base = round(float(s["ops"]["queueing_reliability"]["monthly_ot_cost_baseline_lakh"]) * 12 * 1e5 / annual_units, 1)
    scrap_rework_base = round((float(s["ie"]["oee"]["baseline_rework_units_day"]) * 300.0 * 320.0) / annual_units, 1)
    freight_rush_base = round((float(s["log"]["freight"]["total_base_freight_lakh"]) + float(s["log"]["freight"]["total_rush_surcharge_lakh"])) * 1e5 / annual_units, 1)
    claims_rev_base = round((float(s["log"]["freight"]["total_claims_lakh"]) + float(s["log"]["reverse_logistics"]["triage_cost_inr_lakh"])) * 1e5 / annual_units, 1)

    total_cts_base = round(mfg_base + ot_ineff_base + scrap_rework_base + freight_rush_base + claims_rev_base, 1)

    # Assumed target per-unit savings (100% realization case)
    sav_ot = round(ot_ineff_base * 0.72, 1)
    sav_scrap = round(scrap_rework_base * 0.68, 1)
    sav_freight = round((float(s["log"]["freight"]["projected_annual_rush_savings_lakh"]) + float(s["log"]["freight"]["projected_annual_consol_savings_lakh"]) + float(s["log"]["milk_run"]["annual_savings_inr_lakh"])) * 1e5 / annual_units, 1)
    sav_claims = round(claims_rev_base * 0.42, 1)
    total_sav_unit = round(sav_ot + sav_scrap + sav_freight + sav_claims, 1)
    total_cts_post = round(total_cts_base - total_sav_unit, 1)

    ann_opex_savings_lakh = round(total_sav_unit * annual_units / 1e5, 2)
    wc_release_lakh = round(float(s["sc"]["c2c_cycle"]["dio_cash_released_inr_lakh"]), 1)
    wacc = 0.12

    # Option A: Status Quo (assumed ongoing drift penalties)
    cf_a = [0.0, -32.0, -36.0, -40.0]

    # Option B: INR 80.0 L Turnaround Project (Year 1: 72% ramp OpEx + 50% WC release; Y2: 100% OpEx + 25% WC release; Y3: 100% OpEx)
    capex_b = 80.0
    y1_b = round(ann_opex_savings_lakh * 0.72 + wc_release_lakh * 0.50, 2)
    y2_b = round(ann_opex_savings_lakh + wc_release_lakh * 0.25, 2)
    y3_b = round(ann_opex_savings_lakh, 2)
    cf_b = [-capex_b, y1_b, y2_b, y3_b]

    # Option C (original baseline as previously coded; audited in fair_capex_tests below)
    capex_c = 450.0
    y1_c = round(ann_opex_savings_lakh * 0.25, 2)
    y2_c = round(ann_opex_savings_lakh * 1.18 + 38.0, 2)
    y3_c = round(ann_opex_savings_lakh * 1.25 + 52.0, 2)
    cf_c = [-capex_c, y1_c, y2_c, y3_c]

    sensitivity = compute_sensitivity(s, ann_opex_savings_lakh, wc_release_lakh, wacc=wacc)
    fair_tests = compute_fair_capex_tests(ann_opex_savings_lakh, wc_release_lakh, wacc=wacc)

    return {
        "cts_waterfall_inr_unit": {
            "baseline_mfg_cogs": round(mfg_base, 1),
            "baseline_ot_inefficiency": ot_ineff_base,
            "baseline_scrap_rework": scrap_rework_base,
            "baseline_freight_rush": freight_rush_base,
            "baseline_claims_reverse": claims_rev_base,
            "baseline_total_cts": total_cts_base,
            "saving_ot_cut": sav_ot,
            "saving_quality_scrap": sav_scrap,
            "saving_ftl_milkrun": sav_freight,
            "saving_claims_reverse": sav_claims,
            "total_saving_per_unit": total_sav_unit,
            "post_total_cts": total_cts_post,
            "cts_reduction_pct": round(total_sav_unit / total_cts_base * 100.0, 2),
        },
        "options_3yr_inr_lakh": {
            "wacc_pct": wacc * 100.0,
            "annual_recurring_opex_savings_lakh": ann_opex_savings_lakh,
            "dio_wc_release_lakh": wc_release_lakh,
            "wc_share_realized_in_b_pct": 75.0,
            "status_quo_ot": {
                "capex_lakh": 0.0,
                "cash_flows": cf_a,
                "npv_lakh": round(npv_calc(cf_a, wacc), 1),
                "cum_y3_lakh": round(sum(cf_a), 1),
                "payback_yrs": None,
            },
            "turnaround_80l": {
                "capex_lakh": capex_b,
                "cash_flows": cf_b,
                "npv_lakh": round(npv_calc(cf_b, wacc), 1),
                "cum_y3_lakh": round(sum(cf_b), 1),
                "payback_yrs": payback_years(cf_b),
            },
            "new_line_450l": {
                "capex_lakh": capex_c,
                "cash_flows": cf_c,
                "npv_lakh": round(npv_calc(cf_c, wacc), 1),
                "cum_y3_lakh": round(sum(cf_c), 1),
                "payback_yrs": payback_years(cf_c),
            },
        },
        "sensitivity": {k: v for k, v in sensitivity.items() if k != "fine_curve"},
        "_fine_curve": sensitivity["fine_curve"],
        "fair_capex_tests": fair_tests,
    }


def make_chart(fin: dict) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(15.2, 10.0), facecolor="white")
    fig.suptitle(
        "Capex Decision & Sensitivity: Cost-to-Serve, Gain-Share Break-Even & Fair Option C Tests",
        fontsize=13.5,
        fontweight="bold",
        color=NAVY,
        y=0.98,
    )

    # Panel A: Cost-to-Serve Waterfall (Baseline -> Assumed Target)
    ax = axes[0, 0]
    w = fin["cts_waterfall_inr_unit"]
    labels = ["Baseline\nTotal CTS", "OT &\nLabor Mix", "Scrap &\nRework", "FTL Cal. &\nMilk-Run", "Claims &\nReverse", "Assumed\nTarget CTS"]
    vals = [w["baseline_total_cts"], -w["saving_ot_cut"], -w["saving_quality_scrap"], -w["saving_ftl_milkrun"], -w["saving_claims_reverse"], w["post_total_cts"]]
    bottoms = [0.0]
    heights = [vals[0]]
    colors = [NAVY]
    run = vals[0]
    for v in vals[1:-1]:
        run += v
        bottoms.append(run)
        heights.append(abs(v))
        colors.append(TEAL)
    bottoms.append(0.0)
    heights.append(vals[-1])
    colors.append("#0F766E")
    y_floor = max(0, int((w["post_total_cts"] - 140) // 50 * 50))
    x = np.arange(len(labels))
    for i in range(len(labels)):
        b_plot = max(bottoms[i], y_floor)
        h_plot = (bottoms[i] + heights[i]) - b_plot
        ax.bar(x[i], h_plot, bottom=b_plot, color=colors[i], width=0.60, edgecolor="white", linewidth=0.9)
        y_txt = bottoms[i] + heights[i] + 5
        lbl = f"INR {vals[i]:,.0f}" if i in (0, 5) else f"{vals[i]:+.1f}"
        ax.text(x[i], y_txt, lbl, ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#0F172A" if i in (0, 5) else TEAL)
    ax.text(
        0.5, 0.94,
        f"100% Assumed Target Saving: INR {w['total_saving_per_unit']:.1f}/unit (−{w['cts_reduction_pct']:.1f}%)\n"
        f"Projected Recurring OpEx: INR {fin['options_3yr_inr_lakh']['annual_recurring_opex_savings_lakh']:.1f} L/yr",
        transform=ax.transAxes, ha="center", va="top", fontsize=7.8,
        bbox=dict(boxstyle="round,pad=0.35", facecolor=BG_LIGHT, edgecolor=TEAL, linewidth=0.9),
    )
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.0)
    ax.set_ylabel("All-In Cost-to-Serve (INR / unit)")
    ax.set_ylim(y_floor, w["baseline_total_cts"] + 78)
    ax.set_title(f"A. Cost-to-Serve Waterfall (Zoomed from INR {y_floor}/u)")
    ax.grid(axis="y", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel B: Sensitivity — Good Units/Day vs. 1,200 u/day target
    ax = axes[0, 1]
    fc = fin["_fine_curve"]
    be = fin["sensitivity"]["breakeven"]
    tbl = fin["sensitivity"]["table_0_to_100"]
    ax.plot(fc["shares"], fc["good_units"], color=NAVY, linewidth=2.4, label="Projected Good Output (u/day)")
    ax.scatter([r["gain_share_pct"] for r in tbl], [r["good_units_day"] for r in tbl], color=TEAL, s=55, zorder=5)
    ax.axhline(1200.0, color=CORAL, linestyle="--", linewidth=1.6, label="Demand Target = 1,200 u/day")
    ax.axvline(be["min_share_1200_uday_pct"], color=AMBER, linestyle=":", linewidth=1.6, label=f"Break-Even = {be['min_share_1200_uday_pct']:.1f}% (OEE {be['oee_at_1200_uday_pct']:.1f}%)")
    ax.scatter([be["min_share_1200_uday_pct"]], [1200.0], color=AMBER, s=90, zorder=6, edgecolors=NAVY)
    for r in tbl:
        dy = -16 if r["gain_share_pct"] == 75 else 10
        ax.annotate(f"{r['good_units_day']:.0f}\n({r['oee_pct']:.1f}%)", xy=(r["gain_share_pct"], r["good_units_day"]), xytext=(0, dy), textcoords="offset points", ha="center", fontsize=6.9, fontweight="bold", color="#1E293B")
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("Share of Assumed Gains Realized (%)")
    ax.set_ylabel("Good Output (units / day)")
    ax.set_ylim(860, 1365)
    ax.set_title("B. Sensitivity: Output vs. 1,200 u/day (OEE in Parentheses)")
    ax.legend(loc="upper left", fontsize=7.6, frameon=True, facecolor=BG_LIGHT)
    ax.grid(alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel C: Sensitivity — 3-Yr NPV (incl. 75% WC vs. OpEx-only ex-WC), Full INR 80 L Cost
    ax = axes[1, 0]
    ax.plot(fc["shares"], fc["npv_incl_wc"], color=TEAL, linewidth=2.5, label="3-Yr NPV (incl. 75% WC Release)")
    ax.plot(fc["shares"], fc["npv_ex_wc"], color=BLUE, linewidth=2.2, linestyle="--", label="3-Yr NPV (OpEx Only, ex-WC)")
    ax.scatter([r["gain_share_pct"] for r in tbl], [r["npv_incl_wc_lakh"] for r in tbl], color=TEAL, s=45, zorder=5)
    ax.scatter([r["gain_share_pct"] for r in tbl], [r["npv_ex_wc_lakh"] for r in tbl], color=BLUE, s=40, zorder=5)
    ax.axhline(0, color=NAVY, linewidth=1.2)
    ax.scatter([be["min_share_npv_pos_incl_wc_pct"], be["min_share_npv_pos_ex_wc_pct"]], [0, 0], color=[TEAL, BLUE], s=75, zorder=6, edgecolors=NAVY)
    ax.annotate(f"BE w/ WC\n{be['min_share_npv_pos_incl_wc_pct']:.1f}%", xy=(be["min_share_npv_pos_incl_wc_pct"], 0), xytext=(be["min_share_npv_pos_incl_wc_pct"] - 14, 72), arrowprops=dict(arrowstyle="->", color=TEAL), fontsize=7.3, fontweight="bold", color=TEAL, ha="center")
    ax.annotate(f"BE ex-WC\n{be['min_share_npv_pos_ex_wc_pct']:.1f}%", xy=(be["min_share_npv_pos_ex_wc_pct"], 0), xytext=(be["min_share_npv_pos_ex_wc_pct"] + 16, -98), arrowprops=dict(arrowstyle="->", color=BLUE), fontsize=7.3, fontweight="bold", color=BLUE, ha="center")
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("Share of Assumed Gains Realized (Full INR 80 L Cost)")
    ax.set_ylabel("3-Year NPV @ 12% WACC (INR Lakh)")
    ax.set_ylim(-140, 390)
    ax.set_title("C. Sensitivity: INR 80 L Project NPV (Incl. WC vs. OpEx-Only)")
    ax.legend(loc="upper left", fontsize=7.6, frameon=True, facecolor=BG_LIGHT)
    ax.grid(alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel D: Fair Option C (INR 4.5 Cr) vs. Option B (INR 80 L) NPV Stress Test
    ax = axes[1, 1]
    cases = fin["fair_capex_tests"]["cases"]
    xc = np.arange(len(cases))
    wb = 0.36
    b_npvs = [c["b_npv_lakh"] for c in cases]
    c_npvs = [c["c_npv_lakh"] for c in cases]
    bars_b = ax.bar(xc - wb / 2, b_npvs, wb, color=TEAL, label="Option B: INR 80 L Turnaround")
    bars_c = ax.bar(xc + wb / 2, c_npvs, wb, color=BLUE, label="Option C: INR 4.5 Cr New Line")
    ax.axhline(0, color=NAVY, linewidth=1.1)
    for bar in bars_b:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 10, f"{h:+.0f}", ha="center", va="bottom", fontsize=6.7, fontweight="bold", color=TEAL)
    for bar in bars_c:
        h = bar.get_height()
        va = "bottom" if h >= 0 else "top"
        dy = 10 if h >= 0 else -12
        ax.text(bar.get_x() + bar.get_width() / 2, h + dy, f"{h:+.0f}", ha="center", va=va, fontsize=6.7, fontweight="bold", color=BLUE)
    ax.set_xticks(xc)
    ax.set_xticklabels([f"C{i+1}" for i in range(len(cases))], fontsize=8.5)
    ax.set_xlabel("Comparison Case (C1 Orig · C2 EqWC · C3 +70%Res · C4 5yr · C5 5yr+Res · C6 FullUpside)")
    ax.set_ylabel("NPV @ 12% WACC (INR Lakh)")
    ax.set_ylim(-200, 560)
    ax.set_title("D. Fair Capex Stress Test: INR 80 L vs. INR 4.5 Cr")
    ax.legend(loc="upper left", fontsize=7.6, frameon=True, facecolor=BG_LIGHT)
    ax.grid(axis="y", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout(rect=[0, 0.01, 1, 0.94])
    out_path = CHARTS_DIR / "07_cost_to_serve_and_capex_bridge.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[FIN]  Saved chart -> {out_path.name}")


def style_header_row(ws, row: int, start_col: int, end_col: int, fill=HEADER_FILL) -> None:
    for c in range(start_col, end_col + 1):
        cell = ws.cell(row=row, column=c)
        cell.fill = fill
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = THIN_BORDER
    ws.row_dimensions[row].height = 24


def write_df_to_sheet(ws, df: pd.DataFrame, start_row: int, start_col: int = 1, fmt_map: dict[str, str] | None = None) -> int:
    fmt_map = fmt_map or {}
    for j, col_name in enumerate(df.columns, start=start_col):
        ws.cell(row=start_row, column=j, value=str(col_name))
    style_header_row(ws, start_row, start_col, start_col + len(df.columns) - 1)

    for i, row in enumerate(df.itertuples(index=False), start=start_row + 1):
        fill = ALT_FILL if (i - start_row) % 2 == 0 else None
        for j, (col_name, val) in enumerate(zip(df.columns, row), start=start_col):
            cell = ws.cell(row=i, column=j, value=val)
            cell.font = BODY_FONT
            cell.border = THIN_BORDER
            if fill:
                cell.fill = fill
            if col_name in fmt_map:
                cell.number_format = fmt_map[col_name]
            elif isinstance(val, float):
                cell.number_format = "#,##0.00"
            elif isinstance(val, int):
                cell.number_format = "#,##0"
            cell.alignment = Alignment(horizontal="right" if isinstance(val, (int, float)) else "left", vertical="center")
    return start_row + len(df) + 2


def autofit_columns(ws, max_width: int = 44) -> None:
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        best = 10
        for cell in col:
            val = cell.value
            if val is not None and not (isinstance(val, str) and val.startswith("=")):
                best = max(best, min(len(str(val)) + 3, max_width))
        ws.column_dimensions[col_letter].width = best


def build_excel_scorecard(s: dict, fin: dict) -> Path:
    wb = openpyxl.Workbook()
    wb.remove(wb.active)

    # 1. Executive_Summary
    ws1 = wb.create_sheet("Executive_Summary")
    ws1["A1"] = "ApexMotion Appliances — Winding Bottleneck Turnaround & Capex Decision Scorecard"
    ws1["A1"].font = Font(name="Calibri", size=14, bold=True, color="1B365D")
    ws1["A2"] = "Simulated Data (seed=42) | Pune (Chakan) Plant | All 'After' Values Are Assumed Targets (INR)"
    ws1["A2"].font = Font(name="Calibri", size=10, italic=True, color="475569")

    be = fin["sensitivity"]["breakeven"]
    exec_rows = [
        ("Headline BE", "Min Gain Share for 1,200 u/day (%)", 0.0, be["min_share_1200_uday_pct"], f"Needs {be['oee_at_1200_uday_pct']:.1f}% OEE"),
        ("Headline BE", "Min Gain Share for NPV > 0 (incl. WC)", 0.0, be["min_share_npv_pos_incl_wc_pct"], "Full INR 80 L cost, 75% WC release"),
        ("Headline BE", "Min Gain Share for NPV > 0 (OpEx only)", 0.0, be["min_share_npv_pos_ex_wc_pct"], "Full INR 80 L cost, zero WC credit"),
        ("IE / Bottleneck", "Winding OEE (%)", s["ie"]["oee"]["baseline_oee_pct"], s["ie"]["oee"]["post_oee_pct"], "Assumed target (SMED+TPM+QC)"),
        ("IE / Bottleneck", "Good Output (units/day)", s["ie"]["oee"]["baseline_good_units_day"], s["ie"]["oee"]["post_good_units_day"], "Assumed target vs. 1,200 u/day"),
        ("IE / Bottleneck", "Winding Changeover (min)", s["ie"]["smed"]["internal_before_min"], s["ie"]["smed"]["internal_after_min"], "Assumed target (internal -> external)"),
        ("IE / Bottleneck", "RPW Line Balance Eff. (%)", s["ie"]["rpw"]["baseline_efficiency_pct"], s["ie"]["rpw"]["rpw_efficiency_pct"], "Modeled 6 -> 5 stns @ 45s Takt"),
        ("IE / Bottleneck", "VSM Lead Time (days)", s["ie"]["vsm"]["total_lead_time_before_days"], s["ie"]["vsm"]["total_lead_time_after_days"], "Assumed target queue days"),
        ("Finance", "Cost-to-Serve (INR/unit)", fin["cts_waterfall_inr_unit"]["baseline_total_cts"], fin["cts_waterfall_inr_unit"]["post_total_cts"], f"Assumed target: -{fin['cts_waterfall_inr_unit']['total_saving_per_unit']:.1f}/unit"),
        ("Finance", "3-Yr NPV: INR 80 L vs. 4.5 Cr (Orig)", fin["options_3yr_inr_lakh"]["turnaround_80l"]["npv_lakh"], fin["options_3yr_inr_lakh"]["new_line_450l"]["npv_lakh"], "See Sensitivity_Capex_Tests for fair cases"),
        ("Ops / Quality", "Dynamic Balance Cpk (Simulated)", s["ops"]["spc_capability"]["cpk_overall"], 1.33, "Assumed target; night effect simulated"),
        ("Ops / Quality", "FMEA Avg RPN (12 modes)", s["ops"]["fmea"]["avg_rpn_before"], s["ops"]["fmea"]["avg_rpn_after"], "Assumed target after Poka-Yoke"),
        ("Ops / Quality", "Kingman Wait @90% Util (min)", s["ops"]["queueing_reliability"]["kingman_wq_90pct_before_min"], s["ops"]["queueing_reliability"]["kingman_wq_90pct_after_min"], "Assumed target ca/cs inputs"),
        ("Supply Chain", "Cash-to-Cash Cycle (days)", s["sc"]["c2c_cycle"]["c2c_before_days"], s["sc"]["c2c_cycle"]["c2c_after_days"], f"Assumed target; projects INR {s['sc']['c2c_cycle']['dio_cash_released_inr_lakh']:.1f} L WC"),
        ("Supply Chain", "Portfolio WAPE / MAPE (%)", s["sc"]["forecast"]["portfolio_wape_pct"], s["sc"]["forecast"]["portfolio_mape_pct"], "Simulated 24-mo demand"),
        ("Logistics", "Network OTIF (%)", s["log"]["otif"]["baseline_otif_pct"], s["log"]["otif"]["target_otif_pct"], "Assumed target recovery shares"),
        ("Logistics", "Outbound Cube Util. (%)", s["log"]["freight"]["baseline_cube_util_pct"], s["log"]["freight"]["target_cube_util_pct"], "Assumed target; cube-out @ 175 cases"),
        ("Logistics", "Warehouse Pick Travel (km/d)", s["log"]["slotting"]["daily_travel_before_km"], s["log"]["slotting"]["daily_travel_after_km"], "Assumed target ABC slot distances"),
        ("Project PMO", "16-Wk Turnaround BAC (INR L)", s["pmo"]["evm"]["BAC_lakh"], s["pmo"]["evm"]["EAC_lakh"], f"Wk-8 SPI={s['pmo']['evm']['SPI']:.3f}, CPI={s['pmo']['evm']['CPI']:.3f}"),
    ]
    headers = ["Function", "KPI / Metric", "Baseline / Col-A", "Assumed Target / Col-B", "Delta (Live Formula)", "Basis / Caveat"]
    for j, h in enumerate(headers, start=1):
        ws1.cell(row=4, column=j, value=h)
    style_header_row(ws1, 4, 1, 6)
    for idx, (fn, kpi, b, t, note) in enumerate(exec_rows, start=5):
        ws1.cell(row=idx, column=1, value=fn).font = BOLD_FONT
        ws1.cell(row=idx, column=2, value=kpi).font = BODY_FONT
        c_b = ws1.cell(row=idx, column=3, value=b)
        c_t = ws1.cell(row=idx, column=4, value=t)
        c_d = ws1.cell(row=idx, column=5, value=f"=D{idx}-C{idx}")
        c_n = ws1.cell(row=idx, column=6, value=note)
        for c in (ws1.cell(row=idx, column=1), ws1.cell(row=idx, column=2), c_b, c_t, c_d, c_n):
            c.border = THIN_BORDER
            if idx <= 7:
                c.fill = HIGHLIGHT_FILL
            elif idx % 2 == 0:
                c.fill = ALT_FILL
        c_b.number_format = "#,##0.00"
        c_t.number_format = "#,##0.00"
        c_d.number_format = "+#,##0.00;-#,##0.00;0.00"
        c_n.font = BODY_FONT
    ws1.freeze_panes = "A5"
    autofit_columns(ws1)

    # 2. Sensitivity_Capex_Tests (LIVE EXCEL FORMULAS!)
    ws_sens = wb.create_sheet("Sensitivity_Capex_Tests")
    ws_sens["A1"] = "Gain-Share Sensitivity (Full INR 80 L Cost) & Fair Option C (INR 4.5 Cr) Stress Tests"
    ws_sens["A1"].font = TITLE_FONT
    ws_sens["A2"] = "Assumptions block feeds live formulas below. No assumptions tuned to favor either option."
    ws_sens["A2"].font = Font(name="Calibri", size=9.5, italic=True, color="475569")

    ie = s["ie"]["oee"]
    opts = fin["options_3yr_inr_lakh"]
    ws_sens["A4"] = "Model Parameter"
    ws_sens["B4"] = "Value"
    ws_sens["C4"] = "Basis"
    style_header_row(ws_sens, 4, 1, 3)
    params = [
        ("WACC", 0.12, "Standard pre-tax hurdle rate", "0.0%"),
        ("Option B Capex (INR L)", 80.0, "Full project budget (fixed at all % gains)", "#,##0.00"),
        ("Base A / P / Q", ie["baseline_availability_pct"] / 100.0, "Simulated baseline Availability", "0.00%"),
        ("Target A (Assumed Target)", ie["post_availability_pct"] / 100.0, "SMED/TPM assumed target Availability", "0.00%"),
        ("Base P", ie["baseline_performance_pct"] / 100.0, "Simulated baseline Performance", "0.00%"),
        ("Target P (Assumed Target)", ie["post_performance_pct"] / 100.0, "Assumed target Performance", "0.00%"),
        ("Base Q", ie["baseline_quality_pct"] / 100.0, "Simulated baseline Quality", "0.00%"),
        ("Target Q (Assumed Target)", ie["post_quality_pct"] / 100.0, "Assumed target Quality", "0.00%"),
        ("Max Theoretical Units/Day", 1500.0, "900 min/day / 0.60 min ideal CT", "#,##0"),
        ("100% OpEx Saving (INR L/yr)", opts["annual_recurring_opex_savings_lakh"], "Assumed target recurring savings", "#,##0.00"),
        ("100% WC Release (INR L)", opts["dio_wc_release_lakh"], "Assumed 14-day DIO cut (75% phased Y1/Y2)", "#,##0.00"),
    ]
    for i, (lbl, val, note, nfmt) in enumerate(params, start=5):
        ws_sens.cell(row=i, column=1, value=lbl).font = BOLD_FONT
        cv = ws_sens.cell(row=i, column=2, value=val)
        cv.number_format = nfmt
        cv.fill = WARN_FILL
        ws_sens.cell(row=i, column=3, value=note).font = BODY_FONT
        for col_i in (1, 2, 3):
            ws_sens.cell(row=i, column=col_i).border = THIN_BORDER

    # Live Sensitivity Table (rows 17..22)
    s_hdr = ["Gain Share (%)", "OEE % (Live)", "Good u/day (Live)", "OpEx L/yr (Live)", "WC Realized 75% (Live)", "NPV incl. WC (Live)", "Payback incl. WC", "NPV ex-WC (Live)", "Payback ex-WC"]
    for j, h in enumerate(s_hdr, start=1):
        ws_sens.cell(row=17, column=j, value=h)
    style_header_row(ws_sens, 17, 1, 9)

    for idx, row in enumerate(fin["sensitivity"]["table_0_to_100"], start=18):
        f_val = row["gain_share_pct"] / 100.0
        ws_sens.cell(row=idx, column=1, value=f_val).number_format = "0%"
        # OEE = (A0+f*(A1-A0))*(P0+f*(P1-P0))*(Q0+f*(Q1-Q0))
        ws_sens.cell(row=idx, column=2, value=f"=($B$7+A{idx}*($B$8-$B$7))*($B$9+A{idx}*($B$10-$B$9))*($B$11+A{idx}*($B$12-$B$11))").number_format = "0.00%"
        ws_sens.cell(row=idx, column=3, value=f"=$B$13*B{idx}").number_format = "#,##0.0"
        ws_sens.cell(row=idx, column=4, value=f"=$B$14*A{idx}").number_format = "#,##0.00"
        ws_sens.cell(row=idx, column=5, value=f"=$B$15*A{idx}*0.75").number_format = "#,##0.00"
        # NPV incl. WC: -Capex + (0.72*OpEx + 0.50*WC)/(1+r) + (OpEx + 0.25*WC)/(1+r)^2 + OpEx/(1+r)^3
        ws_sens.cell(row=idx, column=6, value=f"=-$B$6+(0.72*D{idx}+0.5*($B$15*A{idx}))/(1+$B$5)+(D{idx}+0.25*($B$15*A{idx}))/((1+$B$5)^2)+D{idx}/((1+$B$5)^3)").number_format = "+#,##0.00;-#,##0.00;0.00"
        pb_val = row["payback_incl_wc_yrs"] if row["payback_incl_wc_yrs"] is not None else ">3 yr"
        ws_sens.cell(row=idx, column=7, value=pb_val).number_format = "0.00"
        ws_sens.cell(row=idx, column=8, value=f"=-$B$6+(0.72*D{idx})/(1+$B$5)+D{idx}/((1+$B$5)^2)+D{idx}/((1+$B$5)^3)").number_format = "+#,##0.00;-#,##0.00;0.00"
        pb_ex_val = row["payback_ex_wc_yrs"] if row["payback_ex_wc_yrs"] is not None else ">3 yr"
        ws_sens.cell(row=idx, column=9, value=pb_ex_val).number_format = "0.00"
        for col_i in range(1, 10):
            c = ws_sens.cell(row=idx, column=col_i)
            c.border = THIN_BORDER
            if idx % 2 == 0:
                c.fill = ALT_FILL

    # Break-even summary box
    ws_sens.cell(row=24, column=1, value="HEADLINE BREAK-EVEN SHARES").font = BOLD_FONT
    ws_sens.cell(row=25, column=1, value="Min Share -> 1,200 good u/day").font = BOLD_FONT
    ws_sens.cell(row=25, column=2, value=be["min_share_1200_uday_pct"] / 100.0).number_format = "0.0%"
    ws_sens.cell(row=25, column=3, value=f"OEE = {be['oee_at_1200_uday_pct']:.1f}%").font = BODY_FONT
    ws_sens.cell(row=26, column=1, value="Min Share -> NPV > 0 (incl. 75% WC)").font = BOLD_FONT
    ws_sens.cell(row=26, column=2, value=be["min_share_npv_pos_incl_wc_pct"] / 100.0).number_format = "0.0%"
    ws_sens.cell(row=26, column=3, value=f"OEE = {be['oee_at_npv_pos_incl_wc_pct']:.1f}%, {be['good_at_npv_pos_incl_wc_uday']:.0f} u/d").font = BODY_FONT
    ws_sens.cell(row=27, column=1, value="Min Share -> NPV > 0 (OpEx only, ex-WC)").font = BOLD_FONT
    ws_sens.cell(row=27, column=2, value=be["min_share_npv_pos_ex_wc_pct"] / 100.0).number_format = "0.0%"
    ws_sens.cell(row=27, column=3, value=f"OEE = {be['oee_at_npv_pos_ex_wc_pct']:.1f}%, {be['good_at_npv_pos_ex_wc_uday']:.0f} u/d").font = BODY_FONT
    for rr in (25, 26, 27):
        for cc in (1, 2, 3):
            ws_sens.cell(row=rr, column=cc).fill = HIGHLIGHT_FILL
            ws_sens.cell(row=rr, column=cc).border = THIN_BORDER

    # Fair Option C Comparison Table (rows 29+)
    c_hdr = ["Case", "Horizon (Yrs)", "Opt B NPV (Live)", "Opt C NPV (Live)", "B - C Spread", "Method / Fairness Note"]
    for j, h in enumerate(c_hdr, start=1):
        ws_sens.cell(row=29, column=j, value=h)
    style_header_row(ws_sens, 29, 1, 6)
    for idx, case in enumerate(fin["fair_capex_tests"]["cases"], start=30):
        # Put raw B/C cash flows in hidden/reference columns K..P? Simpler: write formula directly with NPV over explicit literal cells in K..P
        ws_sens.cell(row=idx, column=1, value=case["case_id"]).font = BOLD_FONT
        ws_sens.cell(row=idx, column=2, value=case["horizon_yrs"]).number_format = "0"
        # Reference columns K..P (B) and Q..V (C) for live Excel NPV
        for t, v in enumerate(case["b_cfs"]):
            ws_sens.cell(row=idx, column=11 + t, value=v).number_format = "#,##0.0"
        for t, v in enumerate(case["c_cfs"]):
            ws_sens.cell(row=idx, column=17 + t, value=v).number_format = "#,##0.0"
        end_b = get_column_letter(11 + len(case["b_cfs"]) - 1)
        end_c = get_column_letter(17 + len(case["c_cfs"]) - 1)
        ws_sens.cell(row=idx, column=3, value=f"=K{idx}+NPV($B$5,L{idx}:{end_b}{idx})").number_format = "+#,##0.0;-#,##0.0;0.0"
        ws_sens.cell(row=idx, column=4, value=f"=Q{idx}+NPV($B$5,R{idx}:{end_c}{idx})").number_format = "+#,##0.0;-#,##0.0;0.0"
        ws_sens.cell(row=idx, column=5, value=f"=C{idx}-D{idx}").number_format = "+#,##0.0;-#,##0.0;0.0"
        ws_sens.cell(row=idx, column=6, value=case["notes"]).font = BODY_FONT
        for col_i in range(1, 7):
            ws_sens.cell(row=idx, column=col_i).border = THIN_BORDER
            if idx % 2 == 1:
                ws_sens.cell(row=idx, column=col_i).fill = ALT_FILL
    # Label reference cash flow columns
    for t in range(6):
        ws_sens.cell(row=29, column=11 + t, value=f"B_Y{t}")
        ws_sens.cell(row=29, column=17 + t, value=f"C_Y{t}")
    style_header_row(ws_sens, 29, 11, 22)
    ws_sens.freeze_panes = "A5"
    autofit_columns(ws_sens)

    # 3. IE_OEE_SMED_VSM
    ws2 = wb.create_sheet("IE_OEE_SMED_VSM")
    ws2["A1"] = "Industrial Engineering: Time Study, RPW Line Balancing & SMED Audit (After = Assumed Target)"
    ws2["A1"].font = TITLE_FONT
    ts_df = pd.read_csv(RESULTS_DIR / "ie_time_study_summary.csv")
    r2 = write_df_to_sheet(ws2, ts_df, 3)
    smed_df = pd.read_csv(RESULTS_DIR / "ie_smed_audit.csv")
    smed_start = r2
    r2 = write_df_to_sheet(ws2, smed_df, r2)
    tot_r = r2 - 1
    ws2.cell(row=tot_r, column=2, value="TOTAL INTERNAL (Target = Assumed Target)").font = BOLD_FONT
    ws2.cell(row=tot_r, column=5, value=f"=SUM(E{smed_start+1}:E{tot_r-1})").font = BOLD_FONT
    ws2.cell(row=tot_r, column=6, value=f"=SUM(F{smed_start+1}:F{tot_r-1})").font = BOLD_FONT
    ws2.cell(row=tot_r, column=7, value=f"=(F{tot_r}-E{tot_r})/E{tot_r}").number_format = "0.0%"
    ws2.cell(row=tot_r, column=7).font = BOLD_FONT
    rpw_df = pd.read_csv(RESULTS_DIR / "ie_rpw_line_balance.csv")
    write_df_to_sheet(ws2, rpw_df, tot_r + 2)
    ws2.freeze_panes = "A4"
    autofit_columns(ws2)

    # 4. Ops_SPC_Stats
    ws3 = wb.create_sheet("Ops_SPC_Stats")
    ws3["A1"] = "Operations Analysis (Simulated Data; Night Effect Injected): FMEA (After = Assumed Target), Labor & Tests"
    ws3["A1"].font = TITLE_FONT
    fmea_df = pd.read_csv(RESULTS_DIR / "ops_fmea_summary.csv")
    r3 = write_df_to_sheet(ws3, fmea_df, 3)
    ws3.cell(row=r3 - 1, column=2, value="AVG RPN (Live Formula; After = Assumed Target)").font = BOLD_FONT
    ws3.cell(row=r3 - 1, column=8, value=f"=AVERAGE(H4:H{r3-2})").number_format = "0.0"
    ws3.cell(row=r3 - 1, column=12, value=f"=AVERAGE(L4:L{r3-2})").number_format = "0.0"
    ws3.cell(row=r3 - 1, column=8).font = BOLD_FONT
    ws3.cell(row=r3 - 1, column=12).font = BOLD_FONT
    labor_df = pd.read_csv(RESULTS_DIR / "ops_shift_labor_mix.csv")
    r3 = write_df_to_sheet(ws3, labor_df, r3 + 1)
    ht = s["ops"]["hypothesis_tests"]
    stat_rows = pd.DataFrame([
        ("Welch t-test (Night vs Day Reject %)", ht["welch_t_reject_pct"]["t_stat"], ht["welch_t_reject_pct"]["p_value"], ht["welch_t_reject_pct"]["significant_0_05"]),
        ("One-Way ANOVA (Breakdown: Shift x Drift)", ht["anova_breakdown_shift_regime"]["f_stat"], ht["anova_breakdown_shift_regime"]["p_value"], ht["anova_breakdown_shift_regime"]["significant_0_05"]),
        ("Chi-Square (Failure Code vs Shift)", ht["chi2_failure_vs_shift"]["chi2_stat"], ht["chi2_failure_vs_shift"]["p_value"], ht["chi2_failure_vs_shift"]["significant_0_05"]),
    ], columns=["Statistical_Test", "Test_Statistic", "p_value", "Reject_H0_at_0.05"])
    write_df_to_sheet(ws3, stat_rows, r3 + 1, fmt_map={"p_value": "0.00E+00"})
    ws3.freeze_panes = "A4"
    autofit_columns(ws3)

    # 5. SC_ABCXYZ_MRP
    ws4 = wb.create_sheet("SC_ABCXYZ_MRP")
    ws4["A1"] = "Supply Chain: ABC-XYZ Segmentation, Safety Stock, Suppliers & 2-Level MRP (Simulated Data)"
    ws4["A1"].font = TITLE_FONT
    sku_df = pd.read_csv(RESULTS_DIR / "sc_abc_xyz_inventory.csv")
    r4 = write_df_to_sheet(ws4, sku_df, 3)
    mrp_df = pd.read_csv(RESULTS_DIR / "sc_mrp_2level_explosion.csv")
    r4 = write_df_to_sheet(ws4, mrp_df, r4)
    sup_df = pd.read_csv(RESULTS_DIR / "sc_suppliers_kraljic_tlc.csv")
    write_df_to_sheet(ws4, sup_df, r4)
    ws4.freeze_panes = "A4"
    autofit_columns(ws4)

    # 6. Logistics_OTIF_Freight
    ws5 = wb.create_sheet("Logistics_OTIF_Freight")
    ws5["A1"] = "Logistics: Carrier Scorecard, ABC Slotting (After = Assumed Target) & Dispatch Calendar"
    ws5["A1"].font = TITLE_FONT
    car_df = pd.read_csv(RESULTS_DIR / "log_carrier_scorecard.csv")
    r5 = write_df_to_sheet(ws5, car_df, 3)
    slot_df = pd.read_csv(RESULTS_DIR / "log_abc_slotting.csv")
    slot_start = r5
    r5 = write_df_to_sheet(ws5, slot_df, r5)
    ws5.cell(row=r5 - 1, column=2, value="TOTAL TRAVEL m/day (Live; After = Assumed Target)").font = BOLD_FONT
    ws5.cell(row=r5 - 1, column=11, value=f"=SUM(K{slot_start+1}:K{r5-2})").font = BOLD_FONT
    ws5.cell(row=r5 - 1, column=12, value=f"=SUM(L{slot_start+1}:L{r5-2})").font = BOLD_FONT
    ws5.cell(row=r5 - 1, column=13, value=f"=SUM(M{slot_start+1}:M{r5-2})").font = BOLD_FONT
    cal_df = pd.read_csv(RESULTS_DIR / "log_dispatch_calendar.csv")
    write_df_to_sheet(ws5, cal_df, r5 + 1)
    ws5.freeze_panes = "A4"
    autofit_columns(ws5)

    # 7. Project_CPM_PERT
    ws6 = wb.create_sheet("Project_CPM_PERT")
    ws6["A1"] = "Project Planning: 18-Task CPM / PERT Schedule & Greedy Time-Cost Crashing"
    ws6["A1"].font = TITLE_FONT
    cpm_df = pd.read_csv(RESULTS_DIR / "pmo_cpm_pert_schedule.csv")
    r6 = write_df_to_sheet(ws6, cpm_df, 3)
    ws6.cell(row=r6 - 1, column=3, value="TOTAL BAC (Live Formula INR L)").font = BOLD_FONT
    ws6.cell(row=r6 - 1, column=20, value=f"=SUM(T4:T{r6-2})").number_format = "#,##0.00"
    ws6.cell(row=r6 - 1, column=20).font = BOLD_FONT
    crash_df = pd.read_csv(RESULTS_DIR / "pmo_crashing_curve.csv")
    write_df_to_sheet(ws6, crash_df, r6 + 1)
    ws6.freeze_panes = "A4"
    autofit_columns(ws6)

    # 8. Project_EVM_Risks
    ws7 = wb.create_sheet("Project_EVM_Risks")
    ws7["A1"] = "Week-8 Earned Value Management (Live Formulas) & Risk Register"
    ws7["A1"].font = TITLE_FONT
    evm = s["pmo"]["evm"]
    ws7.cell(row=3, column=1, value="EVM Metric")
    ws7.cell(row=3, column=2, value="Value / Live Formula")
    ws7.cell(row=3, column=3, value="Formula / Standard")
    style_header_row(ws7, 3, 1, 3)
    evm_rows = [
        ("BAC (INR Lakh)", evm["BAC_lakh"], "Baseline Budget at Completion", "#,##0.00"),
        ("PV @ Week 8 (INR Lakh)", evm["PV_wk8_lakh"], "Planned Value cumulative", "#,##0.00"),
        ("EV @ Week 8 (INR Lakh)", evm["EV_wk8_lakh"], "Earned Value = SUM(Cost * %Complete)", "#,##0.00"),
        ("AC @ Week 8 (INR Lakh)", evm["AC_wk8_lakh"], "Actual Cost incurred to Wk 8", "#,##0.00"),
        ("SV (INR Lakh)", "=B6-B5", "EV - PV (<0 Behind Schedule)", "+#,##0.00;-#,##0.00;0.00"),
        ("CV (INR Lakh)", "=B6-B7", "EV - AC (<0 Over Budget)", "+#,##0.00;-#,##0.00;0.00"),
        ("SPI", "=B6/B5", "EV / PV", "0.0000"),
        ("CPI", "=B6/B7", "EV / AC", "0.0000"),
        ("EAC (INR Lakh)", "=B4/B11", "BAC / CPI (Typical CPI forecast)", "#,##0.00"),
        ("ETC (INR Lakh)", "=B12-B7", "EAC - AC", "#,##0.00"),
        ("VAC (INR Lakh)", "=B4-B12", "BAC - EAC", "+#,##0.00;-#,##0.00;0.00"),
        ("TCPI (to BAC)", "=(B4-B6)/(B4-B7)", "(BAC - EV) / (BAC - AC)", "0.0000"),
    ]
    for i, (lbl, val, ftxt, nfmt) in enumerate(evm_rows, start=4):
        c1 = ws7.cell(row=i, column=1, value=lbl)
        c2 = ws7.cell(row=i, column=2, value=val)
        c3 = ws7.cell(row=i, column=3, value=ftxt)
        c1.font = BOLD_FONT
        c2.font = BOLD_FONT if i >= 8 else BODY_FONT
        c2.number_format = nfmt
        c3.font = BODY_FONT
        for c in (c1, c2, c3):
            c.border = THIN_BORDER
            if i in (10, 11, 12):
                c.fill = WARN_FILL
            elif i % 2 == 0:
                c.fill = ALT_FILL
    risk_df = pd.read_csv(RESULTS_DIR / "pmo_risk_register.csv")
    write_df_to_sheet(ws7, risk_df, 18)
    ws7.freeze_panes = "A4"
    autofit_columns(ws7)

    # 9. Financial_Capex_Bridge
    ws8 = wb.create_sheet("Financial_Capex_Bridge")
    ws8["A1"] = "3-Year Strategic Capex Baseline (Original As-Coded; See Sensitivity_Capex_Tests for Fair Cases)"
    ws8["A1"].font = TITLE_FONT
    ws8.cell(row=3, column=1, value="Discount Rate (WACC)").font = BOLD_FONT
    ws8.cell(row=3, column=2, value=0.12).number_format = "0.0%"
    ws8.cell(row=3, column=2).fill = WARN_FILL
    ws8.cell(row=3, column=2).border = THIN_BORDER

    comp_headers = ["Strategic Option", "Year 0", "Year 1", "Year 2", "Year 3", "3-Yr Net Cash (SUM)", "NPV @ WACC (Live)", "Payback (Yrs)"]
    for j, h in enumerate(comp_headers, start=1):
        ws8.cell(row=5, column=j, value=h)
    style_header_row(ws8, 5, 1, 8)
    opt_list = [
        ("A. Status Quo Overtime & PTL", opts["status_quo_ot"]["cash_flows"], "Never"),
        ("B. INR 80 L Turnaround (100% Assumed Target)", opts["turnaround_80l"]["cash_flows"], opts["turnaround_80l"]["payback_yrs"]),
        ("C. INR 4.5 Cr Line (Orig; no WC/residual)", opts["new_line_450l"]["cash_flows"], ">3 yr"),
    ]
    for idx, (name, cfs, pb) in enumerate(opt_list, start=6):
        ws8.cell(row=idx, column=1, value=name).font = BOLD_FONT
        for j, cf in enumerate(cfs, start=2):
            c = ws8.cell(row=idx, column=j, value=cf)
            c.number_format = "#,##0.00"
        c_sum = ws8.cell(row=idx, column=6, value=f"=SUM(B{idx}:E{idx})")
        c_npv = ws8.cell(row=idx, column=7, value=f"=B{idx}+NPV($B$3,C{idx}:E{idx})")
        c_pb = ws8.cell(row=idx, column=8, value=pb)
        c_sum.number_format = "#,##0.00"
        c_npv.number_format = "#,##0.00"
        if isinstance(pb, float):
            c_pb.number_format = "0.00"
        for col_i in range(1, 9):
            cell = ws8.cell(row=idx, column=col_i)
            cell.border = THIN_BORDER
            if idx == 7:
                cell.fill = HIGHLIGHT_FILL
                cell.font = BOLD_FONT

    w = fin["cts_waterfall_inr_unit"]
    cts_df = pd.DataFrame([
        ("Baseline Manufacturing COGS", w["baseline_mfg_cogs"]),
        ("Baseline Overtime & Labor Mix", w["baseline_ot_inefficiency"]),
        ("Baseline Scrap & Rework", w["baseline_scrap_rework"]),
        ("Baseline Outbound Freight & Rush", w["baseline_freight_rush"]),
        ("Baseline Claims & Reverse Returns", w["baseline_claims_reverse"]),
        ("Less: OT Saving (Assumed Target 72%)", -w["saving_ot_cut"]),
        ("Less: Quality/Scrap Saving (Assumed Target 68%)", -w["saving_quality_scrap"]),
        ("Less: FTL/Milk-Run Saving (Assumed Target)", -w["saving_ftl_milkrun"]),
        ("Less: Claims/Reverse Saving (Assumed Target 42%)", -w["saving_claims_reverse"]),
    ], columns=["Cost_to_Serve_Component", "INR_per_Unit"])
    r8 = write_df_to_sheet(ws8, cts_df, 11, fmt_map={"INR_per_Unit": "+#,##0.0;-#,##0.0;0.0"})
    ws8.cell(row=r8 - 1, column=1, value="ASSUMED TARGET TOTAL CTS (Live SUM)").font = BOLD_FONT
    ws8.cell(row=r8 - 1, column=2, value=f"=SUM(B12:B{r8-2})").number_format = "#,##0.0"
    ws8.cell(row=r8 - 1, column=2).font = BOLD_FONT
    ws8.cell(row=r8 - 1, column=1).fill = HIGHLIGHT_FILL
    ws8.cell(row=r8 - 1, column=2).fill = HIGHLIGHT_FILL

    ws8.freeze_panes = "A6"
    autofit_columns(ws8)

    out_xlsx = RESULTS_DIR / "ApexMotion_Master_Scorecard.xlsx"
    wb.save(out_xlsx)
    print(f"[XLS]  Saved 9-tab workbook -> {out_xlsx.name}")
    return out_xlsx


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    s = load_summaries()
    fin = compute_financial_bridge(s)

    # Save CSV exports for sensitivity & fair Capex tests
    pd.DataFrame(fin["sensitivity"]["table_0_to_100"]).to_csv(RESULTS_DIR / "fin_sensitivity_table.csv", index=False)
    fair_rows = [
        {
            "case_id": c["case_id"],
            "horizon_yrs": c["horizon_yrs"],
            "b_npv_lakh": c["b_npv_lakh"],
            "c_npv_lakh": c["c_npv_lakh"],
            "spread_b_minus_c_lakh": round(c["b_npv_lakh"] - c["c_npv_lakh"], 1),
            "notes": c["notes"],
        }
        for c in fin["fair_capex_tests"]["cases"]
    ]
    pd.DataFrame(fair_rows).to_csv(RESULTS_DIR / "fin_capex_fairness_tests.csv", index=False)

    # Persist JSON without huge curve array inside master_kpis.json
    fin_json = {k: v for k, v in fin.items() if k != "_fine_curve"}
    (RESULTS_DIR / "summary_finance.json").write_text(json.dumps(fin_json, indent=2), encoding="utf-8")
    master = {**s, "finance": fin_json}
    (RESULTS_DIR / "master_kpis.json").write_text(json.dumps(master, indent=2), encoding="utf-8")

    make_chart(fin)
    build_excel_scorecard(s, fin)

    be = fin["sensitivity"]["breakeven"]
    print(
        f"[FIN]  CTS INR {fin['cts_waterfall_inr_unit']['baseline_total_cts']:.1f} -> "
        f"{fin['cts_waterfall_inr_unit']['post_total_cts']:.1f}/u (assumed target) | "
        f"BE 1,200 u/d={be['min_share_1200_uday_pct']:.1f}% | "
        f"BE NPV>0={be['min_share_npv_pos_incl_wc_pct']:.1f}% (ex-WC: {be['min_share_npv_pos_ex_wc_pct']:.1f}%)"
    )


if __name__ == "__main__":
    main()
