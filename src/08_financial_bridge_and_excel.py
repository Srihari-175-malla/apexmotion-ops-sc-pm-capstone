"""
08_financial_bridge_and_excel.py
--------------------------------
Financial Bridge, Sensitivity Analysis, Winding-Only & Fair Capex Tests,
and 9-Tab Excel Scorecard:
  1. Cost-to-Serve Waterfall (INR/unit): Baseline -> Assumed Target
     Clearly splits Recurring OpEx Savings into:
       - Winding-Only (OT + scrap/rework): INR 39.96 L/yr (32.2%)
       - Logistics/Claims (FTL + milk-run + claims/reverse): INR 84.24 L/yr (67.8%)
  2. Sensitivity Analysis at 0%, 25%, 50%, 75%, 100% of assumed gains
     (full INR 80.0 L cost held fixed at ALL percentages):
       - Whole Turnaround Programme (incl. 75% WC release)
       - Whole Turnaround Programme (OpEx only, ex-WC)
       - Winding-Only Case (scrap, rework & OT only, NO WC release, 3-yr & 5-yr)
  3. Exact Break-Even Shares:
       - 1,200 good units/day (78.3%, OEE 80.0%)
       - NPV > 0 Whole Programme incl. WC (19.2%)
       - NPV > 0 Whole Programme OpEx-only (29.9%)
       - NPV > 0 Winding-Only 3-yr no WC (93.0%) & 5-yr no WC (59.7%)
  4. Fair Comparison Audit for Option C (INR 4.5 Cr New Winding Line):
       - Cases C1–C6 credit Option C with the SAME INR 84.24 L/yr logistics/claims savings
       - Cases C7–C12 test Option C WITHOUT logistics/claims savings (winding-only OpEx)
  5. 9-tab Excel Workbook: outputs/results/ApexMotion_Master_Scorecard.xlsx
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


def compute_sensitivity(
    s: dict,
    opex100: float,
    wind_opex100: float,
    wc100: float,
    wacc: float = 0.12,
) -> dict:
    """
    Scales ALL assumed gains consistently from baseline (f=0) to assumed target (f=1),
    keeping the FULL INR 80.0 L Year-0 investment fixed at every level.
    """
    ie = s["ie"]["oee"]
    a0 = ie["baseline_availability_pct"] / 100.0
    a1 = ie["post_availability_pct"] / 100.0
    p0 = ie["baseline_performance_pct"] / 100.0
    p1 = ie["post_performance_pct"] / 100.0
    q0 = ie["baseline_quality_pct"] / 100.0
    q1 = ie["post_quality_pct"] / 100.0
    max_units_day = (ie["available_min_per_shift"] * 2.0 * 60.0) / ie["ideal_ct_sec"]

    def eval_at(f: float) -> dict:
        a = a0 + f * (a1 - a0)
        p = p0 + f * (p1 - p0)
        q = q0 + f * (q1 - q0)
        oee = a * p * q
        good = max_units_day * oee

        # Whole Turnaround Programme (includes freight, milk-run, claims/reverse + WC release)
        opex = opex100 * f
        wc = wc100 * f
        cfs_wc = [-80.0, opex * 0.72 + wc * 0.50, opex + wc * 0.25, opex]
        npv_wc = npv_calc(cfs_wc, wacc)
        pb_wc = payback_years(cfs_wc)

        # Whole Turnaround Programme (OpEx only, zero WC credit)
        cfs_ex = [-80.0, opex * 0.72, opex, opex]
        npv_ex = npv_calc(cfs_ex, wacc)
        pb_ex = payback_years(cfs_ex)

        # Winding-Only Case (scrap, rework & OT savings ONLY; NO logistics/claims, NO WC, full 80L cost)
        w_opex = wind_opex100 * f
        cfs_wind_3y = [-80.0, w_opex * 0.72, w_opex, w_opex]
        npv_wind_3y = npv_calc(cfs_wind_3y, wacc)
        pb_wind_3y = payback_years(cfs_wind_3y)

        cfs_wind_5y = [-80.0, w_opex * 0.72, w_opex, w_opex, w_opex, w_opex]
        npv_wind_5y = npv_calc(cfs_wind_5y, wacc)

        return {
            "gain_share_pct": round(f * 100.0, 1),
            "availability_pct": round(a * 100.0, 2),
            "performance_pct": round(p * 100.0, 2),
            "quality_pct": round(q * 100.0, 2),
            "oee_pct": round(oee * 100.0, 2),
            "good_units_day": round(good, 1),
            "annual_opex_saving_lakh": round(opex, 2),
            "winding_only_opex_lakh": round(w_opex, 2),
            "wc_release_100_lakh": round(wc, 1),
            "wc_realized_75_lakh": round(wc * 0.75, 1),
            "capex_lakh": 80.0,
            "npv_incl_wc_lakh": round(npv_wc, 2),
            "payback_incl_wc_yrs": pb_wc,
            "npv_ex_wc_lakh": round(npv_ex, 2),
            "payback_ex_wc_yrs": pb_ex,
            "wind_only_npv_3y_lakh": round(npv_wind_3y, 2),
            "wind_only_payback_3y_yrs": pb_wind_3y,
            "wind_only_npv_5y_lakh": round(npv_wind_5y, 2),
        }

    grid = [eval_at(pct / 100.0) for pct in (0, 25, 50, 75, 100)]

    # Exact break-even share for 1,200 good units/day (closed-form bisection)
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2.0
        if eval_at(mid)["good_units_day"] < 1200.0:
            lo = mid
        else:
            hi = mid
    f_1200 = (lo + hi) / 2.0
    ev_1200 = eval_at(f_1200)

    # Exact linear break-even shares for NPV > 0
    pv100_wc = eval_at(1.0)["npv_incl_wc_lakh"] + 80.0
    pv100_ex = eval_at(1.0)["npv_ex_wc_lakh"] + 80.0
    pv100_wind_3y = eval_at(1.0)["wind_only_npv_3y_lakh"] + 80.0
    pv100_wind_5y = eval_at(1.0)["wind_only_npv_5y_lakh"] + 80.0

    f_wc = 80.0 / pv100_wc
    f_ex = 80.0 / pv100_ex
    f_w3 = 80.0 / pv100_wind_3y
    f_w5 = 80.0 / pv100_wind_5y

    return {
        "table_0_to_100": grid,
        "breakeven": {
            "min_share_1200_uday_pct": round(f_1200 * 100.0, 1),
            "oee_at_1200_uday_pct": ev_1200["oee_pct"],
            "npv_at_1200_uday_lakh": ev_1200["npv_incl_wc_lakh"],
            "min_share_npv_pos_incl_wc_pct": round(f_wc * 100.0, 1),
            "oee_at_npv_pos_incl_wc_pct": eval_at(f_wc)["oee_pct"],
            "good_at_npv_pos_incl_wc_uday": eval_at(f_wc)["good_units_day"],
            "min_share_npv_pos_ex_wc_pct": round(f_ex * 100.0, 1),
            "oee_at_npv_pos_ex_wc_pct": eval_at(f_ex)["oee_pct"],
            "good_at_npv_pos_ex_wc_uday": eval_at(f_ex)["good_units_day"],
            "min_share_wind_only_3y_npv_pos_pct": round(f_w3 * 100.0, 1),
            "oee_at_wind_only_3y_npv_pos_pct": eval_at(f_w3)["oee_pct"],
            "good_at_wind_only_3y_npv_pos_uday": eval_at(f_w3)["good_units_day"],
            "min_share_wind_only_5y_npv_pos_pct": round(f_w5 * 100.0, 1),
            "wind_only_3y_npv_100_lakh": eval_at(1.0)["wind_only_npv_3y_lakh"],
            "wind_only_3y_payback_100_yrs": eval_at(1.0)["wind_only_payback_3y_yrs"],
            "wind_only_5y_npv_100_lakh": eval_at(1.0)["wind_only_npv_5y_lakh"],
        },
        "fine_curve": {
            "shares": [round(x, 1) for x in np.linspace(0, 100, 101)],
            "good_units": [eval_at(x / 100.0)["good_units_day"] for x in np.linspace(0, 100, 101)],
            "npv_incl_wc": [eval_at(x / 100.0)["npv_incl_wc_lakh"] for x in np.linspace(0, 100, 101)],
            "npv_ex_wc": [eval_at(x / 100.0)["npv_ex_wc_lakh"] for x in np.linspace(0, 100, 101)],
            "npv_wind_3y": [eval_at(x / 100.0)["wind_only_npv_3y_lakh"] for x in np.linspace(0, 100, 101)],
        },
    }


def compute_fair_capex_tests(
    opex100: float,
    wind_opex100: float,
    wc100: float,
    wacc: float = 0.12,
) -> dict:
    """
    Tests Option C (INR 4.5 Cr new line) vs. Option B (INR 80 L whole turnaround programme)
    AND separately tests Option C & Option B WITHOUT logistics/claims savings (winding-only OpEx).
    Pre-tax, unlevered cash flows (@12% WACC), INR Lakh.
    """
    # Whole-programme Option B cash flows
    b_3y = [-80.0, round(opex100 * 0.72 + wc100 * 0.50, 2), round(opex100 + wc100 * 0.25, 2), round(opex100, 2)]
    b_5y = b_3y + [round(opex100, 2), round(opex100, 2)]

    # Winding-only Option B cash flows (no logistics/claims, no WC)
    bw_3y = [-80.0, round(wind_opex100 * 0.72, 2), round(wind_opex100, 2), round(wind_opex100, 2)]
    bw_5y = bw_3y + [round(wind_opex100, 2), round(wind_opex100, 2)]

    # Cases C1–C6: CREDIT Option C with the SAME INR 84.24 L/yr logistics/claims savings as Option B
    c_orig = [-450.0, round(opex100 * 0.25, 2), round(opex100 * 1.18 + 38.0, 2), round(opex100 * 1.25 + 52.0, 2)]
    c_eq_3y = [-450.0, round(opex100 * 0.25, 2), round(opex100 + wc100 * 0.50, 2), round(opex100 + wc100 * 0.25, 2)]
    c_res70_3y = [-450.0, c_eq_3y[1], c_eq_3y[2], round(c_eq_3y[3] + 315.0, 2)]
    c_5y_nores = c_eq_3y + [round(opex100, 2), round(opex100, 2)]
    c_5y_res50 = c_eq_3y + [round(opex100, 2), round(opex100 + 225.0, 2)]
    c_upside_full = [-450.0, round(opex100 * 0.25, 2), round(opex100 * 1.18 + 38.0 + wc100 * 0.50, 2), round(opex100 * 1.25 + 52.0 + wc100 * 0.25 + 315.0, 2)]

    # Cases C7–C12: Option C WITHOUT logistics/claims savings (winding-only OpEx = INR 39.96 L/yr)
    cw_orig_nolog = [-450.0, round(wind_opex100 * 0.25, 2), round(wind_opex100 * 1.18 + 38.0, 2), round(wind_opex100 * 1.25 + 52.0, 2)]
    cw_nowc_3y = [-450.0, round(wind_opex100 * 0.25, 2), round(wind_opex100, 2), round(wind_opex100, 2)]
    cw_eqwc_3y = [-450.0, round(wind_opex100 * 0.25, 2), round(wind_opex100 + wc100 * 0.50, 2), round(wind_opex100 + wc100 * 0.25, 2)]
    cw_nowc_res70_3y = [-450.0, cw_nowc_3y[1], cw_nowc_3y[2], round(cw_nowc_3y[3] + 315.0, 2)]
    cw_eqwc_res70_3y = [-450.0, cw_eqwc_3y[1], cw_eqwc_3y[2], round(cw_eqwc_3y[3] + 315.0, 2)]
    cw_nowc_5y_res50 = cw_nowc_3y + [round(wind_opex100, 2), round(wind_opex100 + 225.0, 2)]

    cases = [
        # --- WITH SAME LOGISTICS/CLAIMS SAVINGS (INR 84.24 L/yr) ---
        {
            "case_id": "C1_Original_3yr_InclLog",
            "group": "Incl. Logistics",
            "horizon_yrs": 3,
            "b_cfs": b_3y,
            "c_cfs": c_orig,
            "b_npv_lakh": round(npv_calc(b_3y, wacc), 1),
            "c_npv_lakh": round(npv_calc(c_orig, wacc), 1),
            "notes": "Orig coded (credits C w/ same logistics savings; no WC/residual on C; +38/+52 L add-ons).",
        },
        {
            "case_id": "C2_EqWC_3yr_InclLog",
            "group": "Incl. Logistics",
            "horizon_yrs": 3,
            "b_cfs": b_3y,
            "c_cfs": c_eq_3y,
            "b_npv_lakh": round(npv_calc(b_3y, wacc), 1),
            "c_npv_lakh": round(npv_calc(c_eq_3y, wacc), 1),
            "notes": "Same logistics + 75% WC (delayed 1 yr on C); no add-ons; no residual.",
        },
        {
            "case_id": "C3_EqWC_Res70_3yr_InclLog",
            "group": "Incl. Logistics",
            "horizon_yrs": 3,
            "b_cfs": b_3y,
            "c_cfs": c_res70_3y,
            "b_npv_lakh": round(npv_calc(b_3y, wacc), 1),
            "c_npv_lakh": round(npv_calc(c_res70_3y, wacc), 1),
            "notes": "Same logistics + 75% WC + 70% Y3 residual on C (INR 315 L); B residual = 0.",
        },
        {
            "case_id": "C4_5yr_NoRes_InclLog",
            "group": "Incl. Logistics",
            "horizon_yrs": 5,
            "b_cfs": b_5y,
            "c_cfs": c_5y_nores,
            "b_npv_lakh": round(npv_calc(b_5y, wacc), 1),
            "c_npv_lakh": round(npv_calc(c_5y_nores, wacc), 1),
            "notes": "5-yr equal whole-programme OpEx + 75% WC; no residual.",
        },
        {
            "case_id": "C5_5yr_Res50_InclLog",
            "group": "Incl. Logistics",
            "horizon_yrs": 5,
            "b_cfs": b_5y,
            "c_cfs": c_5y_res50,
            "b_npv_lakh": round(npv_calc(b_5y, wacc), 1),
            "c_npv_lakh": round(npv_calc(c_5y_res50, wacc), 1),
            "notes": "5-yr equal whole-programme OpEx + 75% WC + 50% Y5 residual on C (INR 225 L).",
        },
        {
            "case_id": "C6_OrigUpside_EqWC_Res70_InclLog",
            "group": "Incl. Logistics",
            "horizon_yrs": 3,
            "b_cfs": b_3y,
            "c_cfs": c_upside_full,
            "b_npv_lakh": round(npv_calc(b_3y, wacc), 1),
            "c_npv_lakh": round(npv_calc(c_upside_full, wacc), 1),
            "notes": "Most favorable C w/ logistics: orig 1.18x/+38 & 1.25x/+52 + 75% WC + 70% Y3 residual.",
        },
        # --- WITHOUT LOGISTICS/CLAIMS SAVINGS (WINDING-ONLY OPEX = INR 39.96 L/yr) ---
        {
            "case_id": "C7_NoLog_NoWC_3yr",
            "group": "Excl. Logistics",
            "horizon_yrs": 3,
            "b_cfs": bw_3y,
            "c_cfs": cw_nowc_3y,
            "b_npv_lakh": round(npv_calc(bw_3y, wacc), 1),
            "c_npv_lakh": round(npv_calc(cw_nowc_3y, wacc), 1),
            "notes": "Pure winding-only (OT + scrap/rework = INR 39.96 L/yr); no WC, no residual.",
        },
        {
            "case_id": "C8_NoLog_OrigAddOns_3yr",
            "group": "Excl. Logistics",
            "horizon_yrs": 3,
            "b_cfs": bw_3y,
            "c_cfs": cw_orig_nolog,
            "b_npv_lakh": round(npv_calc(bw_3y, wacc), 1),
            "c_npv_lakh": round(npv_calc(cw_orig_nolog, wacc), 1),
            "notes": "Winding-only OpEx (no WC/residual), C keeps orig 1.18x/+38 & 1.25x/+52 add-ons.",
        },
        {
            "case_id": "C9_NoLog_EqWC_3yr",
            "group": "Excl. Logistics",
            "horizon_yrs": 3,
            "b_cfs": bw_3y,
            "c_cfs": cw_eqwc_3y,
            "b_npv_lakh": round(npv_calc(bw_3y, wacc), 1),
            "c_npv_lakh": round(npv_calc(cw_eqwc_3y, wacc), 1),
            "notes": "Winding-only OpEx on B (no WC) & C (+75% WC delayed 1 yr on C); no residual.",
        },
        {
            "case_id": "C10_NoLog_NoWC_Res70_3yr",
            "group": "Excl. Logistics",
            "horizon_yrs": 3,
            "b_cfs": bw_3y,
            "c_cfs": cw_nowc_res70_3y,
            "b_npv_lakh": round(npv_calc(bw_3y, wacc), 1),
            "c_npv_lakh": round(npv_calc(cw_nowc_res70_3y, wacc), 1),
            "notes": "Winding-only OpEx, no WC; C credited 70% Y3 residual (INR 315 L).",
        },
        {
            "case_id": "C11_NoLog_EqWC_Res70_3yr",
            "group": "Excl. Logistics",
            "horizon_yrs": 3,
            "b_cfs": bw_3y,
            "c_cfs": cw_eqwc_res70_3y,
            "b_npv_lakh": round(npv_calc(bw_3y, wacc), 1),
            "c_npv_lakh": round(npv_calc(cw_eqwc_res70_3y, wacc), 1),
            "notes": "Winding-only OpEx; C credited 75% WC + 70% Y3 residual (B: no WC, 0 residual).",
        },
        {
            "case_id": "C12_NoLog_NoWC_5yr_Res50",
            "group": "Excl. Logistics",
            "horizon_yrs": 5,
            "b_cfs": bw_5y,
            "c_cfs": cw_nowc_5y_res50,
            "b_npv_lakh": round(npv_calc(bw_5y, wacc), 1),
            "c_npv_lakh": round(npv_calc(cw_nowc_5y_res50, wacc), 1),
            "notes": "5-yr winding-only OpEx, no WC; C credited 50% Y5 residual (INR 225 L).",
        },
    ]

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
            "Cases C1–C6 credit Option C with the SAME INR 84.24 L/yr logistics/claims savings (FTL, milk-run, claims/reverse) as Option B.",
            "Cases C7–C12 strip out those logistics/claims savings so Option C is judged purely on winding-only OpEx (INR 39.96 L/yr).",
            "Pre-tax, unlevered cash flows (@12% WACC); depreciation tax shields and added new-line maintenance excluded consistently.",
            "Original Year-1 ramp = 25% of OpEx savings (assumes 12-month build vs. 16-week turnaround on Option B).",
            "Original C1 included unbacked Y2/Y3 add-ons (1.18x + INR 38 L; 1.25x + INR 52 L), zero WC credit, and zero residual value.",
        ],
    }


def compute_financial_bridge(s: dict) -> dict:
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

    # Explicit OpEx split (no assumptions tuned)
    wind_opex_lakh_yr = round((sav_ot + sav_scrap) * annual_units / 1e5, 2)
    log_opex_lakh_yr = round((sav_freight + sav_claims) * annual_units / 1e5, 2)
    ann_opex_savings_lakh = round(total_sav_unit * annual_units / 1e5, 2)
    wc_release_lakh = round(float(s["sc"]["c2c_cycle"]["dio_cash_released_inr_lakh"]), 1)
    wacc = 0.12

    cf_a = [0.0, -32.0, -36.0, -40.0]
    capex_b = 80.0
    cf_b = [-capex_b, round(ann_opex_savings_lakh * 0.72 + wc_release_lakh * 0.50, 2), round(ann_opex_savings_lakh + wc_release_lakh * 0.25, 2), round(ann_opex_savings_lakh, 2)]
    cf_bw = [-capex_b, round(wind_opex_lakh_yr * 0.72, 2), round(wind_opex_lakh_yr, 2), round(wind_opex_lakh_yr, 2)]
    capex_c = 450.0
    cf_c = [-capex_c, round(ann_opex_savings_lakh * 0.25, 2), round(ann_opex_savings_lakh * 1.18 + 38.0, 2), round(ann_opex_savings_lakh * 1.25 + 52.0, 2)]

    sensitivity = compute_sensitivity(s, ann_opex_savings_lakh, wind_opex_lakh_yr, wc_release_lakh, wacc=wacc)
    fair_tests = compute_fair_capex_tests(ann_opex_savings_lakh, wind_opex_lakh_yr, wc_release_lakh, wacc=wacc)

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
        "opex_split_lakh_yr": {
            "winding_only_ot_lakh_yr": round(sav_ot * annual_units / 1e5, 2),
            "winding_only_scrap_rework_lakh_yr": round(sav_scrap * annual_units / 1e5, 2),
            "winding_only_total_lakh_yr": wind_opex_lakh_yr,
            "winding_only_share_pct": round(wind_opex_lakh_yr / ann_opex_savings_lakh * 100.0, 1),
            "logistics_ftl_milkrun_lakh_yr": round(sav_freight * annual_units / 1e5, 2),
            "logistics_claims_reverse_lakh_yr": round(sav_claims * annual_units / 1e5, 2),
            "logistics_total_lakh_yr": log_opex_lakh_yr,
            "logistics_share_pct": round(log_opex_lakh_yr / ann_opex_savings_lakh * 100.0, 1),
            "whole_programme_total_lakh_yr": ann_opex_savings_lakh,
        },
        "options_3yr_inr_lakh": {
            "wacc_pct": wacc * 100.0,
            "annual_recurring_opex_savings_lakh": ann_opex_savings_lakh,
            "winding_only_opex_savings_lakh": wind_opex_lakh_yr,
            "logistics_claims_opex_savings_lakh": log_opex_lakh_yr,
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
                "label": "Whole Turnaround Programme (INR 80 L)",
                "capex_lakh": capex_b,
                "cash_flows": cf_b,
                "npv_lakh": round(npv_calc(cf_b, wacc), 1),
                "cum_y3_lakh": round(sum(cf_b), 1),
                "payback_yrs": payback_years(cf_b),
            },
            "winding_only_80l": {
                "label": "Winding-Only Case (no logistics, no WC, INR 80 L)",
                "capex_lakh": capex_b,
                "cash_flows": cf_bw,
                "npv_lakh": round(npv_calc(cf_bw, wacc), 2),
                "cum_y3_lakh": round(sum(cf_bw), 2),
                "payback_yrs": payback_years(cf_bw),
            },
            "new_line_450l": {
                "label": "Option C Orig (incl. same logistics savings, no WC/res.)",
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
    fig, axes = plt.subplots(2, 2, figsize=(15.4, 10.2), facecolor="white")
    fig.suptitle(
        "Whole Turnaround Programme vs. Winding-Only Case & Fair Option C Tests (INR 80 L vs. INR 4.5 Cr)",
        fontsize=13.2,
        fontweight="bold",
        color=NAVY,
        y=0.98,
    )

    # Panel A: Cost-to-Serve Waterfall (highlighting Winding vs. Logistics split!)
    ax = axes[0, 0]
    w = fin["cts_waterfall_inr_unit"]
    sp = fin["opex_split_lakh_yr"]
    labels = ["Baseline\nTotal CTS", "OT Cut\n(Winding)", "Scrap &\nRework\n(Winding)", "FTL &\nMilk-Run\n(Log.)", "Claims &\nReverse\n(Log.)", "Assumed\nTarget CTS"]
    vals = [w["baseline_total_cts"], -w["saving_ot_cut"], -w["saving_quality_scrap"], -w["saving_ftl_milkrun"], -w["saving_claims_reverse"], w["post_total_cts"]]
    bottoms = [0.0]
    heights = [vals[0]]
    colors = [NAVY]
    bar_cols = [AMBER, AMBER, TEAL, TEAL]
    run = vals[0]
    for v, bc in zip(vals[1:-1], bar_cols):
        run += v
        bottoms.append(run)
        heights.append(abs(v))
        colors.append(bc)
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
        ax.text(x[i], y_txt, lbl, ha="center", va="bottom", fontsize=7.8, fontweight="bold", color="#0F172A" if i in (0, 5) else colors[i])
    ax.text(
        0.5, 0.95,
        f"Whole Programme: INR {sp['whole_programme_total_lakh_yr']:.2f} L/yr (−{w['cts_reduction_pct']:.1f}%)\n"
        f"Winding-Only (amber): {sp['winding_only_total_lakh_yr']:.2f} L/yr ({sp['winding_only_share_pct']:.1f}%) | Logistics (teal): {sp['logistics_total_lakh_yr']:.2f} L/yr ({sp['logistics_share_pct']:.1f}%)",
        transform=ax.transAxes, ha="center", va="top", fontsize=7.3,
        bbox=dict(boxstyle="round,pad=0.35", facecolor=BG_LIGHT, edgecolor=NAVY, linewidth=0.85),
    )
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=7.5)
    ax.set_ylabel("All-In Cost-to-Serve (INR / unit)")
    ax.set_ylim(y_floor, w["baseline_total_cts"] + 82)
    ax.set_title(f"A. Cost-to-Serve Split: Winding vs. Logistics (from INR {y_floor}/u)")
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
        dy = -17 if r["gain_share_pct"] == 75 else 10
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

    # Panel C: Sensitivity — 3 Curves (Whole incl. WC, Whole ex-WC, Winding-Only no WC)
    ax = axes[1, 0]
    ax.plot(fc["shares"], fc["npv_incl_wc"], color=TEAL, linewidth=2.4, label=f"Whole Programme incl. 75% WC (BE {be['min_share_npv_pos_incl_wc_pct']:.1f}%)")
    ax.plot(fc["shares"], fc["npv_ex_wc"], color=BLUE, linewidth=2.1, linestyle="--", label=f"Whole Programme OpEx-Only (BE {be['min_share_npv_pos_ex_wc_pct']:.1f}%)")
    ax.plot(fc["shares"], fc["npv_wind_3y"], color=AMBER, linewidth=2.4, linestyle="-.", label=f"Winding-Only, no WC (BE {be['min_share_wind_only_3y_npv_pos_pct']:.1f}%)")
    ax.scatter([r["gain_share_pct"] for r in tbl], [r["npv_incl_wc_lakh"] for r in tbl], color=TEAL, s=36, zorder=5)
    ax.scatter([r["gain_share_pct"] for r in tbl], [r["npv_ex_wc_lakh"] for r in tbl], color=BLUE, s=32, zorder=5)
    ax.scatter([r["gain_share_pct"] for r in tbl], [r["wind_only_npv_3y_lakh"] for r in tbl], color=AMBER, s=36, zorder=5)
    ax.axhline(0, color=NAVY, linewidth=1.1)
    ax.scatter([be["min_share_npv_pos_incl_wc_pct"], be["min_share_npv_pos_ex_wc_pct"], be["min_share_wind_only_3y_npv_pos_pct"]], [0, 0, 0], color=[TEAL, BLUE, AMBER], s=72, zorder=6, edgecolors=NAVY)
    ax.annotate(f"Winding BE\n{be['min_share_wind_only_3y_npv_pos_pct']:.1f}%", xy=(be["min_share_wind_only_3y_npv_pos_pct"], 0), xytext=(80, -68), arrowprops=dict(arrowstyle="->", color=AMBER), fontsize=7.3, fontweight="bold", color="#92400E", ha="center")
    ax.set_xticks([0, 25, 50, 75, 100])
    ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
    ax.set_xlabel("Share of Assumed Gains Realized (Full INR 80 L Cost)")
    ax.set_ylabel("3-Year NPV @ 12% WACC (INR Lakh)")
    ax.set_ylim(-120, 395)
    ax.set_title("C. Sensitivity: Whole Programme vs. Winding-Only 3-Yr NPV")
    ax.legend(loc="upper left", fontsize=7.2, frameon=True, facecolor=BG_LIGHT)
    ax.grid(alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel D: Fair Option C NPV — With Same Logistics (C1–C6) vs. Without Logistics (C7–C12)
    ax = axes[1, 1]
    cases = fin["fair_capex_tests"]["cases"]
    # Plot 6 key contrasting pairs: C1, C3, C5 (incl. logistics) vs C7, C10, C11 (excl. logistics)
    pick_ids = [
        "C1_Original_3yr_InclLog",
        "C3_EqWC_Res70_3yr_InclLog",
        "C5_5yr_Res50_InclLog",
        "C7_NoLog_NoWC_3yr",
        "C10_NoLog_NoWC_Res70_3yr",
        "C11_NoLog_EqWC_Res70_3yr",
    ]
    short_lbls = ["C1 Orig\n(incl. Log)", "C3 +70%Res\n(incl. Log)", "C5 5yr+Res\n(incl. Log)", "C7 NoLog\n(noWC/Res)", "C10 NoLog\n(+70%Res)", "C11 NoLog\n(+WC+Res)"]
    picked = [next(c for c in cases if c["case_id"] == pid) for pid in pick_ids]
    xc = np.arange(len(picked))
    wb = 0.36
    b_npvs = [c["b_npv_lakh"] for c in picked]
    c_npvs = [c["c_npv_lakh"] for c in picked]
    bars_b = ax.bar(xc - wb / 2, b_npvs, wb, color=TEAL, label="Option B: INR 80 L (Whole / Wind-Only)")
    bars_c = ax.bar(xc + wb / 2, c_npvs, wb, color=[BLUE, BLUE, BLUE, CORAL, CORAL, CORAL], label="Option C: INR 4.5 Cr (Blue=incl.Log, Red=ex-Log)")
    ax.axhline(0, color=NAVY, linewidth=1.1)
    ax.axvline(2.5, color=SLATE, linestyle=":", linewidth=1.3)
    for bar in bars_b:
        h = bar.get_height()
        ax.text(bar.get_x() + bar.get_width() / 2, h + 10, f"{h:+.0f}", ha="center", va="bottom", fontsize=6.6, fontweight="bold", color=TEAL)
    for bar in bars_c:
        h = bar.get_height()
        va = "bottom" if h >= 0 else "top"
        dy = 10 if h >= 0 else -12
        ax.text(bar.get_x() + bar.get_width() / 2, h + dy, f"{h:+.0f}", ha="center", va=va, fontsize=6.6, fontweight="bold", color="#1E293B")
    ax.set_xticks(xc)
    ax.set_xticklabels(short_lbls, fontsize=7.0)
    ax.set_ylabel("NPV @ 12% WACC (INR Lakh)")
    ax.set_ylim(-440, 565)
    ax.set_title("D. Option C Stress Test: Incl. vs. Excl. Logistics Savings")
    ax.legend(loc="upper right", fontsize=6.9, frameon=True, facecolor=BG_LIGHT)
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

    be = fin["sensitivity"]["breakeven"]
    sp = fin["opex_split_lakh_yr"]
    ie = s["ie"]["oee"]
    opts = fin["options_3yr_inr_lakh"]

    # 1. Executive_Summary
    ws1 = wb.create_sheet("Executive_Summary")
    ws1["A1"] = "ApexMotion Appliances — Whole Turnaround Programme vs. Winding-Only & Capex Scorecard"
    ws1["A1"].font = Font(name="Calibri", size=14, bold=True, color="1B365D")
    ws1["A2"] = "Simulated Data (seed=42) | Night Effect Injected | All 'After' Values Are Assumed Targets (INR)"
    ws1["A2"].font = Font(name="Calibri", size=10, italic=True, color="475569")

    exec_rows = [
        ("Headline BE", "Min Gain Share -> 1,200 u/day (%)", 0.0, be["min_share_1200_uday_pct"], f"Needs {be['oee_at_1200_uday_pct']:.1f}% OEE"),
        ("Headline BE", "Whole Programme NPV>0 (incl. 75% WC)", 0.0, be["min_share_npv_pos_incl_wc_pct"], "Incl. freight, milk-run, claims & WC"),
        ("Headline BE", "Whole Programme NPV>0 (OpEx-only)", 0.0, be["min_share_npv_pos_ex_wc_pct"], "Incl. freight, milk-run & claims; no WC"),
        ("Headline BE", "Winding-Only 3-Yr NPV>0 (no WC)", 0.0, be["min_share_wind_only_3y_npv_pos_pct"], "Scrap, rework & OT only; full INR 80 L"),
        ("OpEx Split", "Winding-Only OpEx Saving (INR L/yr)", 0.0, sp["winding_only_total_lakh_yr"], f"{sp['winding_only_share_pct']:.1f}% of whole programme"),
        ("OpEx Split", "Logistics & Claims Saving (INR L/yr)", 0.0, sp["logistics_total_lakh_yr"], f"{sp['logistics_share_pct']:.1f}% of whole programme"),
        ("IE / Bottleneck", "Winding OEE (%)", ie["baseline_oee_pct"], ie["post_oee_pct"], "Assumed target (SMED+TPM+QC)"),
        ("IE / Bottleneck", "Good Output (units/day)", ie["baseline_good_units_day"], ie["post_good_units_day"], "Assumed target vs. 1,200 u/day"),
        ("IE / Bottleneck", "Winding Changeover (min)", s["ie"]["smed"]["internal_before_min"], s["ie"]["smed"]["internal_after_min"], "Assumed target (internal -> external)"),
        ("IE / Bottleneck", "RPW Line Balance Eff. (%)", s["ie"]["rpw"]["baseline_efficiency_pct"], s["ie"]["rpw"]["rpw_efficiency_pct"], "Modeled 6 -> 5 stns @ 45s Takt"),
        ("Finance", "Whole Programme 3-Yr NPV (INR L)", 0.0, opts["turnaround_80l"]["npv_lakh"], f"PB {opts['turnaround_80l']['payback_yrs']:.2f} yr (incl. WC & logistics)"),
        ("Finance", "Winding-Only 3-Yr NPV (INR L)", 0.0, opts["winding_only_80l"]["npv_lakh"], f"PB {opts['winding_only_80l']['payback_yrs']:.2f} yr (no logistics, no WC)"),
        ("Finance", "Option C Orig 3-Yr NPV (incl. Log.)", 0.0, opts["new_line_450l"]["npv_lakh"], "Credited same logistics; see tab 2 for ex-Log"),
        ("Ops / Quality", "Dynamic Balance Cpk (Simulated)", s["ops"]["spc_capability"]["cpk_overall"], 1.33, "Assumed target; night effect injected"),
        ("Ops / Quality", "FMEA Avg RPN (12 modes)", s["ops"]["fmea"]["avg_rpn_before"], s["ops"]["fmea"]["avg_rpn_after"], "Assumed target after Poka-Yoke"),
        ("Supply Chain", "Cash-to-Cash Cycle (days)", s["sc"]["c2c_cycle"]["c2c_before_days"], s["sc"]["c2c_cycle"]["c2c_after_days"], f"Assumed target; projects INR {s['sc']['c2c_cycle']['dio_cash_released_inr_lakh']:.1f} L WC"),
        ("Logistics", "Network OTIF (%)", s["log"]["otif"]["baseline_otif_pct"], s["log"]["otif"]["target_otif_pct"], "Assumed target recovery shares"),
        ("Project PMO", "16-Wk Turnaround BAC (INR L)", s["pmo"]["evm"]["BAC_lakh"], s["pmo"]["evm"]["EAC_lakh"], f"Wk-8 SPI={s['pmo']['evm']['SPI']:.3f}, CPI={s['pmo']['evm']['CPI']:.3f}"),
    ]
    headers = ["Function", "KPI / Metric", "Baseline", "Assumed Target / Projected", "Delta (Live Formula)", "Basis / Caveat"]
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
            if idx <= 8:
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
    ws_sens["A1"] = "Whole Turnaround Programme vs. Winding-Only Sensitivity & Option C Tests (Incl./Excl. Logistics)"
    ws_sens["A1"].font = TITLE_FONT
    ws_sens["A2"] = "Full INR 80.0 L cost held fixed. No assumptions tuned. All 'after' values are assumed targets."
    ws_sens["A2"].font = Font(name="Calibri", size=9.5, italic=True, color="475569")

    ws_sens["A4"] = "Model Parameter"
    ws_sens["B4"] = "Value"
    ws_sens["C4"] = "Basis"
    style_header_row(ws_sens, 4, 1, 3)
    params = [
        ("WACC", 0.12, "Pre-tax hurdle rate", "0.0%"),
        ("Option B Capex (INR L)", 80.0, "Full project budget (fixed at all % gains)", "#,##0.00"),
        ("Base A", ie["baseline_availability_pct"] / 100.0, "Simulated baseline Availability", "0.00%"),
        ("Target A (Assumed Target)", ie["post_availability_pct"] / 100.0, "Assumed target Availability", "0.00%"),
        ("Base P", ie["baseline_performance_pct"] / 100.0, "Simulated baseline Performance", "0.00%"),
        ("Target P (Assumed Target)", ie["post_performance_pct"] / 100.0, "Assumed target Performance", "0.00%"),
        ("Base Q", ie["baseline_quality_pct"] / 100.0, "Simulated baseline Quality", "0.00%"),
        ("Target Q (Assumed Target)", ie["post_quality_pct"] / 100.0, "Assumed target Quality", "0.00%"),
        ("Max Theoretical Units/Day", 1500.0, "900 min/day / 0.60 min ideal CT", "#,##0"),
        ("100% Whole Prog. OpEx (INR L/yr)", opts["annual_recurring_opex_savings_lakh"], "OT+Scrap+FTL+Milk-Run+Claims/Reverse", "#,##0.00"),
        ("100% Winding-Only OpEx (INR L/yr)", opts["winding_only_opex_savings_lakh"], "OT + scrap/rework ONLY (32.2% of total)", "#,##0.00"),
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

    # Live Sensitivity Table (rows 18..23)
    s_hdr = [
        "Gain Share (%)", "OEE % (Live)", "Good u/day (Live)",
        "Whole OpEx L/yr", "Whole NPV incl. WC (Live)", "Whole NPV ex-WC (Live)",
        "Wind-Only OpEx L/yr", "Wind-Only 3Y NPV (Live)", "Wind-Only 3Y PB",
    ]
    for j, h in enumerate(s_hdr, start=1):
        ws_sens.cell(row=18, column=j, value=h)
    style_header_row(ws_sens, 18, 1, 9)

    for idx, row in enumerate(fin["sensitivity"]["table_0_to_100"], start=19):
        f_val = row["gain_share_pct"] / 100.0
        ws_sens.cell(row=idx, column=1, value=f_val).number_format = "0%"
        ws_sens.cell(row=idx, column=2, value=f"=($B$7+A{idx}*($B$8-$B$7))*($B$9+A{idx}*($B$10-$B$9))*($B$11+A{idx}*($B$12-$B$11))").number_format = "0.00%"
        ws_sens.cell(row=idx, column=3, value=f"=$B$13*B{idx}").number_format = "#,##0.0"
        ws_sens.cell(row=idx, column=4, value=f"=$B$14*A{idx}").number_format = "#,##0.00"
        ws_sens.cell(row=idx, column=5, value=f"=-$B$6+(0.72*D{idx}+0.5*($B$16*A{idx}))/(1+$B$5)+(D{idx}+0.25*($B$16*A{idx}))/((1+$B$5)^2)+D{idx}/((1+$B$5)^3)").number_format = "+#,##0.00;-#,##0.00;0.00"
        ws_sens.cell(row=idx, column=6, value=f"=-$B$6+(0.72*D{idx})/(1+$B$5)+D{idx}/((1+$B$5)^2)+D{idx}/((1+$B$5)^3)").number_format = "+#,##0.00;-#,##0.00;0.00"
        ws_sens.cell(row=idx, column=7, value=f"=$B$15*A{idx}").number_format = "#,##0.00"
        ws_sens.cell(row=idx, column=8, value=f"=-$B$6+(0.72*G{idx})/(1+$B$5)+G{idx}/((1+$B$5)^2)+G{idx}/((1+$B$5)^3)").number_format = "+#,##0.00;-#,##0.00;0.00"
        pb_w = row["wind_only_payback_3y_yrs"] if row["wind_only_payback_3y_yrs"] is not None else ">3 yr"
        ws_sens.cell(row=idx, column=9, value=pb_w).number_format = "0.00"
        for col_i in range(1, 10):
            c = ws_sens.cell(row=idx, column=col_i)
            c.border = THIN_BORDER
            if idx % 2 == 0:
                c.fill = ALT_FILL

    # Break-even summary box
    ws_sens.cell(row=25, column=1, value="HEADLINE BREAK-EVEN SHARES").font = BOLD_FONT
    be_rows = [
        ("Min Share -> 1,200 good u/day", be["min_share_1200_uday_pct"] / 100.0, f"OEE = {be['oee_at_1200_uday_pct']:.1f}%"),
        ("Whole Prog. NPV > 0 (incl. 75% WC)", be["min_share_npv_pos_incl_wc_pct"] / 100.0, f"OEE = {be['oee_at_npv_pos_incl_wc_pct']:.1f}%, {be['good_at_npv_pos_incl_wc_uday']:.0f} u/d"),
        ("Whole Prog. NPV > 0 (OpEx only)", be["min_share_npv_pos_ex_wc_pct"] / 100.0, f"OEE = {be['oee_at_npv_pos_ex_wc_pct']:.1f}%, {be['good_at_npv_pos_ex_wc_uday']:.0f} u/d"),
        ("Winding-Only 3-Yr NPV > 0 (no WC)", be["min_share_wind_only_3y_npv_pos_pct"] / 100.0, f"OEE = {be['oee_at_wind_only_3y_npv_pos_pct']:.1f}%, {be['good_at_wind_only_3y_npv_pos_uday']:.0f} u/d"),
        ("Winding-Only 5-Yr NPV > 0 (no WC)", be["min_share_wind_only_5y_npv_pos_pct"] / 100.0, f"100% 5-Yr NPV = +{be['wind_only_5y_npv_100_lakh']:.2f} L"),
    ]
    for offset, (lbl, val, note) in enumerate(be_rows, start=26):
        ws_sens.cell(row=offset, column=1, value=lbl).font = BOLD_FONT
        ws_sens.cell(row=offset, column=2, value=val).number_format = "0.0%"
        ws_sens.cell(row=offset, column=3, value=note).font = BODY_FONT
        for cc in (1, 2, 3):
            ws_sens.cell(row=offset, column=cc).fill = WARN_FILL if "Winding-Only 3-Yr" in lbl else HIGHLIGHT_FILL
            ws_sens.cell(row=offset, column=cc).border = THIN_BORDER

    # Fair Option C Comparison Table (C1–C12, LIVE EXCEL NPV!)
    c_hdr = ["Case ID", "Logistics?", "Horizon", "Opt B NPV (Live)", "Opt C NPV (Live)", "B - C Spread", "Method / Fairness Note"]
    for j, h in enumerate(c_hdr, start=1):
        ws_sens.cell(row=32, column=j, value=h)
    style_header_row(ws_sens, 32, 1, 7)
    for t in range(6):
        ws_sens.cell(row=32, column=11 + t, value=f"B_Y{t}")
        ws_sens.cell(row=32, column=17 + t, value=f"C_Y{t}")
    style_header_row(ws_sens, 32, 11, 22)

    for idx, case in enumerate(fin["fair_capex_tests"]["cases"], start=33):
        ws_sens.cell(row=idx, column=1, value=case["case_id"]).font = BOLD_FONT
        ws_sens.cell(row=idx, column=2, value=case["group"]).font = BODY_FONT
        ws_sens.cell(row=idx, column=3, value=case["horizon_yrs"]).number_format = "0"
        for t, v in enumerate(case["b_cfs"]):
            ws_sens.cell(row=idx, column=11 + t, value=v).number_format = "#,##0.0"
        for t, v in enumerate(case["c_cfs"]):
            ws_sens.cell(row=idx, column=17 + t, value=v).number_format = "#,##0.0"
        end_b = get_column_letter(11 + len(case["b_cfs"]) - 1)
        end_c = get_column_letter(17 + len(case["c_cfs"]) - 1)
        ws_sens.cell(row=idx, column=4, value=f"=K{idx}+NPV($B$5,L{idx}:{end_b}{idx})").number_format = "+#,##0.0;-#,##0.0;0.0"
        ws_sens.cell(row=idx, column=5, value=f"=Q{idx}+NPV($B$5,R{idx}:{end_c}{idx})").number_format = "+#,##0.0;-#,##0.0;0.0"
        ws_sens.cell(row=idx, column=6, value=f"=D{idx}-E{idx}").number_format = "+#,##0.0;-#,##0.0;0.0"
        ws_sens.cell(row=idx, column=7, value=case["notes"]).font = BODY_FONT
        for col_i in range(1, 8):
            ws_sens.cell(row=idx, column=col_i).border = THIN_BORDER
            if case["group"] == "Excl. Logistics":
                ws_sens.cell(row=idx, column=col_i).fill = WARN_FILL
            elif idx % 2 == 0:
                ws_sens.cell(row=idx, column=col_i).fill = ALT_FILL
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
    ws8["A1"] = "3-Yr Capex Baseline: Whole Turnaround Programme vs. Winding-Only vs. Option C (Incl. Logistics)"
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
        ("B1. Whole Turnaround Programme (INR 80 L, incl. Log.+WC)", opts["turnaround_80l"]["cash_flows"], opts["turnaround_80l"]["payback_yrs"]),
        ("B2. Winding-Only Case (INR 80 L, OT+Scrap, no Log./WC)", opts["winding_only_80l"]["cash_flows"], opts["winding_only_80l"]["payback_yrs"]),
        ("C. Option C Orig (INR 4.5 Cr, incl. same Log., no WC/res.)", opts["new_line_450l"]["cash_flows"], ">3 yr"),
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
            elif idx == 8:
                cell.fill = WARN_FILL

    w = fin["cts_waterfall_inr_unit"]
    cts_df = pd.DataFrame([
        ("Baseline Manufacturing COGS", w["baseline_mfg_cogs"]),
        ("Baseline Overtime & Labor Mix", w["baseline_ot_inefficiency"]),
        ("Baseline Scrap & Rework", w["baseline_scrap_rework"]),
        ("Baseline Outbound Freight & Rush", w["baseline_freight_rush"]),
        ("Baseline Claims & Reverse Returns", w["baseline_claims_reverse"]),
        ("Less: OT Saving (Winding; Assumed Target 72%)", -w["saving_ot_cut"]),
        ("Less: Quality/Scrap Saving (Winding; Assumed Target 68%)", -w["saving_quality_scrap"]),
        ("Less: FTL/Milk-Run Saving (Logistics; Assumed Target)", -w["saving_ftl_milkrun"]),
        ("Less: Claims/Reverse Saving (Logistics; Assumed Target 42%)", -w["saving_claims_reverse"]),
    ], columns=["Cost_to_Serve_Component", "INR_per_Unit"])
    r8 = write_df_to_sheet(ws8, cts_df, 12, fmt_map={"INR_per_Unit": "+#,##0.0;-#,##0.0;0.0"})
    ws8.cell(row=r8 - 1, column=1, value="ASSUMED TARGET TOTAL CTS (Live SUM)").font = BOLD_FONT
    ws8.cell(row=r8 - 1, column=2, value=f"=SUM(B13:B{r8-2})").number_format = "#,##0.0"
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

    pd.DataFrame(fin["sensitivity"]["table_0_to_100"]).to_csv(RESULTS_DIR / "fin_sensitivity_table.csv", index=False)
    fair_rows = [
        {
            "case_id": c["case_id"],
            "group": c["group"],
            "horizon_yrs": c["horizon_yrs"],
            "b_npv_lakh": c["b_npv_lakh"],
            "c_npv_lakh": c["c_npv_lakh"],
            "spread_b_minus_c_lakh": round(c["b_npv_lakh"] - c["c_npv_lakh"], 1),
            "notes": c["notes"],
        }
        for c in fin["fair_capex_tests"]["cases"]
    ]
    pd.DataFrame(fair_rows).to_csv(RESULTS_DIR / "fin_capex_fairness_tests.csv", index=False)

    fin_json = {k: v for k, v in fin.items() if k != "_fine_curve"}
    (RESULTS_DIR / "summary_finance.json").write_text(json.dumps(fin_json, indent=2), encoding="utf-8")
    master = {**s, "finance": fin_json}
    (RESULTS_DIR / "master_kpis.json").write_text(json.dumps(master, indent=2), encoding="utf-8")

    make_chart(fin)
    build_excel_scorecard(s, fin)

    be = fin["sensitivity"]["breakeven"]
    sp = fin["opex_split_lakh_yr"]
    print(
        f"[FIN]  Whole={sp['whole_programme_total_lakh_yr']:.2f} L/yr "
        f"(Wind={sp['winding_only_total_lakh_yr']:.2f} L [{sp['winding_only_share_pct']:.1f}%] | "
        f"Log={sp['logistics_total_lakh_yr']:.2f} L [{sp['logistics_share_pct']:.1f}%]) | "
        f"Wind-Only 3Y NPV={be['wind_only_3y_npv_100_lakh']:+.2f} L (BE {be['min_share_wind_only_3y_npv_pos_pct']:.1f}%)"
    )


if __name__ == "__main__":
    main()
