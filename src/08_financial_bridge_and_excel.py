"""
08_financial_bridge_and_excel.py
--------------------------------
Financial Bridge, 3-Year Capex Comparison & 8-Tab Master Excel Scorecard (Zero-OR):
  1. Cost-to-Serve Waterfall (INR/unit): Baseline -> Post-Turnaround
  2. 3-Year Cash Flow, NPV (@12% WACC), Simple Payback comparing:
       (a) Status Quo Overtime & PTL Rush
       (b) INR 80.0 L Turnaround & ABC Racking Project (Recommended)
       (c) INR 450.0 L (INR 4.5 Cr) New Winding & Assembly Line
  3. Formatted 8-tab Excel Workbook:
       outputs/results/ApexMotion_Master_Scorecard.xlsx
     Tabs:
       1. Executive_Summary
       2. IE_OEE_SMED_VSM
       3. Ops_SPC_Stats
       4. SC_ABCXYZ_MRP
       5. Logistics_OTIF_Freight
       6. Project_CPM_PERT
       7. Project_EVM_Risks
       8. Financial_Capex_Bridge
     With clean navy headers, alternating row shading, INR number formats,
     column autofit, freeze panes, and LIVE Excel formulas (SUM, AVERAGE,
     ratios, PV/EV/AC -> SPI/CPI/EAC/ETC/VAC/TCPI, Payback, NPV).
  4. Chart: outputs/charts/07_cost_to_serve_and_capex_bridge.png (300 DPI)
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
SUBHDR_FILL = PatternFill("solid", fgColor="0D9488")
ALT_FILL = PatternFill("solid", fgColor="F1F5F9")
HIGHLIGHT_FILL = PatternFill("solid", fgColor="DCFCE7")
WARN_FILL = PatternFill("solid", fgColor="FEF3C7")
HEADER_FONT = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
TITLE_FONT = Font(name="Calibri", size=13, bold=True, color="1B365D")
SEC_FONT = Font(name="Calibri", size=10.5, bold=True, color="FFFFFF")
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
        "axes.titlesize": 11,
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


def compute_financial_bridge(s: dict) -> dict:
    """Computes Cost-to-Serve INR/unit bridge and 3-Year NPV / Payback across 3 strategic options."""
    # Baseline Cost-to-Serve (INR/unit) on 360,000 units/year
    annual_units = 360000.0
    mfg_base = float(s["sc"]["c2c_cycle"]["avg_unit_cost_inr"])  # weighted avg unit COGS (~INR 1,590)
    ot_ineff_base = round(float(s["ops"]["queueing_reliability"]["monthly_ot_cost_baseline_lakh"]) * 12 * 1e5 / annual_units, 1)
    scrap_rework_base = round((float(s["ie"]["oee"]["baseline_rework_units_day"]) * 300.0 * 320.0) / annual_units, 1)
    freight_rush_base = round((float(s["log"]["freight"]["total_base_freight_lakh"]) + float(s["log"]["freight"]["total_rush_surcharge_lakh"])) * 1e5 / annual_units, 1)
    claims_rev_base = round((float(s["log"]["freight"]["total_claims_lakh"]) + float(s["log"]["reverse_logistics"]["triage_cost_inr_lakh"])) * 1e5 / annual_units, 1)

    total_cts_base = round(mfg_base + ot_ineff_base + scrap_rework_base + freight_rush_base + claims_rev_base, 1)

    # Per-unit savings post-turnaround
    sav_ot = round(ot_ineff_base * 0.72, 1)
    sav_scrap = round(scrap_rework_base * 0.68, 1)
    sav_freight = round((float(s["log"]["freight"]["projected_annual_rush_savings_lakh"]) + float(s["log"]["freight"]["projected_annual_consol_savings_lakh"]) + float(s["log"]["milk_run"]["annual_savings_inr_lakh"])) * 1e5 / annual_units, 1)
    sav_claims = round(claims_rev_base * 0.42, 1)
    total_sav_unit = round(sav_ot + sav_scrap + sav_freight + sav_claims, 1)
    total_cts_post = round(total_cts_base - total_sav_unit, 1)

    # Annual recurring OpEx benefit (INR Lakh/yr)
    ann_opex_savings_lakh = round(total_sav_unit * annual_units / 1e5, 2)
    # One-time working capital release (14 days DIO reduction)
    wc_release_lakh = round(float(s["sc"]["c2c_cycle"]["dio_cash_released_inr_lakh"]), 1)

    # Three Strategic Options (INR Lakh, 12% WACC, 3-Year Horizon)
    wacc = 0.12

    # Option A: Status Quo (no capex, ongoing overtime + PTL rush + lost margin penalty vs baseline = 0 incremental benefit, negative drift)
    cf_a = [0.0, -32.0, -36.0, -40.0]

    # Option B: INR 80.0 L Turnaround Project (Capex Year 0 = -80 L; Year 1 includes 70% ramp opex + 50% WC release; Y2/Y3 full recurring savings)
    capex_b = 80.0
    y1_b = round(ann_opex_savings_lakh * 0.72 + wc_release_lakh * 0.50, 2)
    y2_b = round(ann_opex_savings_lakh + wc_release_lakh * 0.25, 2)
    y3_b = round(ann_opex_savings_lakh, 2)
    cf_b = [-capex_b, y1_b, y2_b, y3_b]

    # Option C: INR 450.0 L (INR 4.5 Cr) New Winding Line (12-month build, benefits start partial Y1, higher depr/maint, unlocks growth headroom)
    capex_c = 450.0
    y1_c = round(ann_opex_savings_lakh * 0.25, 2)
    y2_c = round(ann_opex_savings_lakh * 1.18 + 38.0, 2)  # extra capacity margin in Y2
    y3_c = round(ann_opex_savings_lakh * 1.25 + 52.0, 2)  # growth upside in Y3
    cf_c = [-capex_c, y1_c, y2_c, y3_c]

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
    }


def make_chart(fin: dict) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(14.6, 5.8), facecolor="white")
    fig.suptitle(
        "Financial Decision Bridge: Cost-to-Serve Waterfall (INR/unit) & 3-Year Capex Comparison",
        fontsize=13.5,
        fontweight="bold",
        color=NAVY,
        y=0.98,
    )

    # Panel A: Cost-to-Serve Waterfall (showing operational cost delta cleanly!)
    ax = axes[0]
    w = fin["cts_waterfall_inr_unit"]
    labels = [
        "Baseline\nTotal CTS",
        "OT &\nLabor Mix",
        "Scrap &\nRework",
        "FTL Cal. &\nMilk-Run",
        "Claims &\nReverse",
        "Post-Proj\nTotal CTS",
    ]
    vals = [
        w["baseline_total_cts"],
        -w["saving_ot_cut"],
        -w["saving_quality_scrap"],
        -w["saving_ftl_milkrun"],
        -w["saving_claims_reverse"],
        w["post_total_cts"],
    ]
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

    # Zoom y-axis slightly to make operational deltas crystal clear
    y_floor = max(0, int((w["post_total_cts"] - 140) // 50 * 50))
    x = np.arange(len(labels))
    for i in range(len(labels)):
        b_plot = max(bottoms[i], y_floor)
        h_plot = (bottoms[i] + heights[i]) - b_plot
        ax.bar(x[i], h_plot, bottom=b_plot, color=colors[i], width=0.60, edgecolor="white", linewidth=0.9)
        y_txt = bottoms[i] + heights[i] + 5
        lbl = f"INR {vals[i]:,.0f}" if i in (0, 5) else f"{vals[i]:+.1f}"
        ax.text(x[i], y_txt, lbl, ha="center", va="bottom", fontsize=8.0, fontweight="bold", color="#0F172A" if i in (0, 5) else TEAL)

    ax.text(
        0.5, 0.94,
        f"Total Operational Saving: INR {w['total_saving_per_unit']:.1f}/unit (−{w['cts_reduction_pct']:.1f}%)\n"
        f"Annual Recurring Saving: INR {fin['options_3yr_inr_lakh']['annual_recurring_opex_savings_lakh']:.1f} L/yr",
        transform=ax.transAxes, ha="center", va="top", fontsize=8.0,
        bbox=dict(boxstyle="round,pad=0.38", facecolor=BG_LIGHT, edgecolor=TEAL, linewidth=0.9),
    )
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8.2)
    ax.set_ylabel("All-In Cost-to-Serve (INR / unit)")
    ax.set_ylim(y_floor, w["baseline_total_cts"] + 75)
    ax.set_title(f"A. Cost-to-Serve Waterfall (Zoomed from INR {y_floor}/u)")
    ax.grid(axis="y", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel B: 3-Year Cumulative Cash Flow Comparison
    ax = axes[1]
    opts = fin["options_3yr_inr_lakh"]
    yrs = np.array([0, 1, 2, 3])
    cum_a = np.cumsum(opts["status_quo_ot"]["cash_flows"])
    cum_b = np.cumsum(opts["turnaround_80l"]["cash_flows"])
    cum_c = np.cumsum(opts["new_line_450l"]["cash_flows"])

    ax.plot(yrs, cum_a, marker="s", color=CORAL, linewidth=2.2, linestyle="--", label=f"Status Quo OT (NPV {opts['status_quo_ot']['npv_lakh']:+.0f} L)")
    ax.plot(yrs, cum_b, marker="o", color=TEAL, linewidth=2.8, label=f"INR 80 L Turnaround (NPV {opts['turnaround_80l']['npv_lakh']:+.0f} L, PB {opts['turnaround_80l']['payback_yrs']:.2f} yr)")
    ax.plot(yrs, cum_c, marker="^", color=BLUE, linewidth=2.2, label=f"INR 4.5 Cr New Line (NPV {opts['new_line_450l']['npv_lakh']:+.0f} L)")
    ax.axhline(0, color=NAVY, linewidth=1.1, linestyle="-")
    for arr, col in [(cum_a, CORAL), (cum_b, TEAL), (cum_c, BLUE)]:
        for yr, val in zip(yrs, arr):
            if arr is cum_c and yr == 3:
                off = 14
            elif arr is cum_a and yr == 3:
                off = -18
            elif arr is cum_c and yr == 0:
                off = 12
            elif arr is cum_b and yr == 0:
                off = -16
            else:
                off = 12
            ax.annotate(f"{val:+.0f}L", xy=(yr, val), xytext=(0, off), textcoords="offset points", ha="center", fontsize=7.5, fontweight="bold", color=col)
    ax.set_xticks(yrs)
    ax.set_xticklabels(["Year 0\n(Capex)", "Year 1", "Year 2", "Year 3"])
    ax.set_ylabel("Cumulative Net Cash Flow (INR Lakh)")
    ax.set_ylim(-515, max(cum_b.max(), 260) + 125)
    ax.set_title("B. 3-Year Cumulative Cash Flow (Recommended: INR 80 L First)")
    ax.legend(loc="lower right", fontsize=7.7, frameon=True, facecolor=BG_LIGHT)
    ax.grid(alpha=0.5)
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
    """Writes a DataFrame with styled header and alternating row fills. Returns next free row."""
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


def autofit_columns(ws, max_width: int = 40) -> None:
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
    # Remove default sheet
    wb.remove(wb.active)

    # 1. Executive_Summary
    ws1 = wb.create_sheet("Executive_Summary")
    ws1.views.sheetView[0].showGridLines = True
    ws1["A1"] = "ApexMotion Appliances — Integrated IE, Ops, SC, Logistics & Project Turnaround"
    ws1["A1"].font = Font(name="Calibri", size=14, bold=True, color="1B365D")
    ws1["A2"] = "Independent Zero-OR Capstone Case Study | Pune (Chakan) Plant | Simulated Benchmarks (INR)"
    ws1["A2"].font = Font(name="Calibri", size=10, italic=True, color="475569")

    exec_rows = [
        ("IE / Shopfloor", "Winding OEE (%)", s["ie"]["oee"]["baseline_oee_pct"], s["ie"]["oee"]["post_oee_pct"], "SMED + TPM + Poka-Yoke"),
        ("IE / Shopfloor", "Good Output (units/day)", s["ie"]["oee"]["baseline_good_units_day"], s["ie"]["oee"]["post_good_units_day"], "Beats 1,200 u/day demand"),
        ("IE / Shopfloor", "Winding Changeover (min)", s["ie"]["smed"]["internal_before_min"], s["ie"]["smed"]["internal_after_min"], "Internal -> External audit"),
        ("IE / Shopfloor", "RPW Line Balance Eff. (%)", s["ie"]["rpw"]["baseline_efficiency_pct"], s["ie"]["rpw"]["rpw_efficiency_pct"], "6 -> 5 stations @ 45s Takt"),
        ("IE / Shopfloor", "VSM Lead Time (days)", s["ie"]["vsm"]["total_lead_time_before_days"], s["ie"]["vsm"]["total_lead_time_after_days"], "WIP cap + ABC flow"),
        ("Ops / Quality", "Dynamic Balance Cpk", s["ops"]["spc_capability"]["cpk_overall"], 1.33, "Target post-SPC control"),
        ("Ops / Quality", "FMEA Avg RPN (12 modes)", s["ops"]["fmea"]["avg_rpn_before"], s["ops"]["fmea"]["avg_rpn_after"], "Poka-Yoke interlocks"),
        ("Ops / Quality", "Kingman Wait @90% Util (min)", s["ops"]["queueing_reliability"]["kingman_wq_90pct_before_min"], s["ops"]["queueing_reliability"]["kingman_wq_90pct_after_min"], "Variability reduction"),
        ("Supply Chain", "Cash-to-Cash Cycle (days)", s["sc"]["c2c_cycle"]["c2c_before_days"], s["sc"]["c2c_cycle"]["c2c_after_days"], f"DIO 32->18d unlocks INR {s['sc']['c2c_cycle']['dio_cash_released_inr_lakh']:.1f} L"),
        ("Supply Chain", "Portfolio WAPE / MAPE (%)", s["sc"]["forecast"]["portfolio_wape_pct"], s["sc"]["forecast"]["portfolio_mape_pct"], "MAPE trap highlighted"),
        ("Logistics", "Network OTIF (%)", s["log"]["otif"]["baseline_otif_pct"], s["log"]["otif"]["target_otif_pct"], "Fixed FTL + OEE + pack QC"),
        ("Logistics", "Outbound Cube Util. (%)", s["log"]["freight"]["baseline_cube_util_pct"], s["log"]["freight"]["target_cube_util_pct"], "Cube-out @ 175 cases"),
        ("Logistics", "Warehouse Pick Travel (km/d)", s["log"]["slotting"]["daily_travel_before_km"], s["log"]["slotting"]["daily_travel_after_km"], "ABC Golden-Zone racking"),
        ("Project PMO", "16-Wk Turnaround BAC (INR L)", s["pmo"]["evm"]["BAC_lakh"], s["pmo"]["evm"]["EAC_lakh"], f"Wk-8 SPI={s['pmo']['evm']['SPI']:.3f}, CPI={s['pmo']['evm']['CPI']:.3f}"),
        ("Finance", "Cost-to-Serve (INR/unit)", fin["cts_waterfall_inr_unit"]["baseline_total_cts"], fin["cts_waterfall_inr_unit"]["post_total_cts"], f"Saves INR {fin['cts_waterfall_inr_unit']['total_saving_per_unit']:.1f}/unit"),
        ("Finance", "3-Yr NPV: INR 80 L Project", fin["options_3yr_inr_lakh"]["turnaround_80l"]["npv_lakh"], fin["options_3yr_inr_lakh"]["new_line_450l"]["npv_lakh"], "Col C=80L vs Col D=4.5Cr"),
    ]
    ws1.append([])
    headers = ["Function", "KPI / Metric", "Baseline / Col-A", "Target / Post / Col-B", "Delta / Ratio (Formula)", "Strategic Note"]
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
            if idx % 2 == 0:
                c.fill = ALT_FILL
        c_b.number_format = "#,##0.00"
        c_t.number_format = "#,##0.00"
        c_d.number_format = "+#,##0.00;-#,##0.00;0.00"
        c_n.font = BODY_FONT
    ws1.freeze_panes = "A5"
    autofit_columns(ws1)

    # 2. IE_OEE_SMED_VSM
    ws2 = wb.create_sheet("IE_OEE_SMED_VSM")
    ws2["A1"] = "Industrial Engineering: Time Study, RPW Line Balancing & SMED Audit"
    ws2["A1"].font = TITLE_FONT
    ts_df = pd.read_csv(RESULTS_DIR / "ie_time_study_summary.csv")
    r2 = write_df_to_sheet(ws2, ts_df, 3)
    smed_df = pd.read_csv(RESULTS_DIR / "ie_smed_audit.csv")
    smed_start = r2
    r2 = write_df_to_sheet(ws2, smed_df, r2)
    # Live Excel SUM formulas for SMED
    tot_r = r2 - 1
    ws2.cell(row=tot_r, column=2, value="TOTAL INTERNAL (Live Formula)").font = BOLD_FONT
    ws2.cell(row=tot_r, column=5, value=f"=SUM(E{smed_start+1}:E{tot_r-1})").font = BOLD_FONT
    ws2.cell(row=tot_r, column=6, value=f"=SUM(F{smed_start+1}:F{tot_r-1})").font = BOLD_FONT
    ws2.cell(row=tot_r, column=7, value=f"=(F{tot_r}-E{tot_r})/E{tot_r}").number_format = "0.0%"
    ws2.cell(row=tot_r, column=7).font = BOLD_FONT
    rpw_df = pd.read_csv(RESULTS_DIR / "ie_rpw_line_balance.csv")
    write_df_to_sheet(ws2, rpw_df, tot_r + 2)
    ws2.freeze_panes = "A4"
    autofit_columns(ws2)

    # 3. Ops_SPC_Stats
    ws3 = wb.create_sheet("Ops_SPC_Stats")
    ws3["A1"] = "Operations Analysis: FMEA RPN Table, Shift Labor Mix & Hypothesis Tests"
    ws3["A1"].font = TITLE_FONT
    fmea_df = pd.read_csv(RESULTS_DIR / "ops_fmea_summary.csv")
    r3 = write_df_to_sheet(ws3, fmea_df, 3)
    ws3.cell(row=r3 - 1, column=2, value="AVG RPN (Live Formula)").font = BOLD_FONT
    ws3.cell(row=r3 - 1, column=8, value=f"=AVERAGE(H4:H{r3-2})").number_format = "0.0"
    ws3.cell(row=r3 - 1, column=12, value=f"=AVERAGE(L4:L{r3-2})").number_format = "0.0"
    ws3.cell(row=r3 - 1, column=8).font = BOLD_FONT
    ws3.cell(row=r3 - 1, column=12).font = BOLD_FONT
    labor_df = pd.read_csv(RESULTS_DIR / "ops_shift_labor_mix.csv")
    r3 = write_df_to_sheet(ws3, labor_df, r3 + 1)
    # Key stat summary rows
    ht = s["ops"]["hypothesis_tests"]
    stat_rows = pd.DataFrame([
        ("Welch t-test (Night vs Day Reject %)", ht["welch_t_reject_pct"]["t_stat"], ht["welch_t_reject_pct"]["p_value"], ht["welch_t_reject_pct"]["significant_0_05"]),
        ("One-Way ANOVA (Breakdown: Shift x Drift)", ht["anova_breakdown_shift_regime"]["f_stat"], ht["anova_breakdown_shift_regime"]["p_value"], ht["anova_breakdown_shift_regime"]["significant_0_05"]),
        ("Chi-Square (Failure Code vs Shift)", ht["chi2_failure_vs_shift"]["chi2_stat"], ht["chi2_failure_vs_shift"]["p_value"], ht["chi2_failure_vs_shift"]["significant_0_05"]),
    ], columns=["Statistical_Test", "Test_Statistic", "p_value", "Reject_H0_at_0.05"])
    write_df_to_sheet(ws3, stat_rows, r3 + 1, fmt_map={"p_value": "0.00E+00"})
    ws3.freeze_panes = "A4"
    autofit_columns(ws3)

    # 4. SC_ABCXYZ_MRP
    ws4 = wb.create_sheet("SC_ABCXYZ_MRP")
    ws4["A1"] = "Supply Chain: ABC-XYZ Segmentation, Safety Stock, Suppliers & 2-Level MRP"
    ws4["A1"].font = TITLE_FONT
    sku_df = pd.read_csv(RESULTS_DIR / "sc_abc_xyz_inventory.csv")
    r4 = write_df_to_sheet(ws4, sku_df, 3)
    mrp_df = pd.read_csv(RESULTS_DIR / "sc_mrp_2level_explosion.csv")
    r4 = write_df_to_sheet(ws4, mrp_df, r4)
    sup_df = pd.read_csv(RESULTS_DIR / "sc_suppliers_kraljic_tlc.csv")
    write_df_to_sheet(ws4, sup_df, r4)
    ws4.freeze_panes = "A4"
    autofit_columns(ws4)

    # 5. Logistics_OTIF_Freight
    ws5 = wb.create_sheet("Logistics_OTIF_Freight")
    ws5["A1"] = "Logistics: Carrier Scorecard, ABC Slotting & Fixed Zone Dispatch Calendar"
    ws5["A1"].font = TITLE_FONT
    car_df = pd.read_csv(RESULTS_DIR / "log_carrier_scorecard.csv")
    r5 = write_df_to_sheet(ws5, car_df, 3)
    slot_df = pd.read_csv(RESULTS_DIR / "log_abc_slotting.csv")
    slot_start = r5
    r5 = write_df_to_sheet(ws5, slot_df, r5)
    ws5.cell(row=r5 - 1, column=2, value="TOTAL TRAVEL m/day (Live)").font = BOLD_FONT
    ws5.cell(row=r5 - 1, column=11, value=f"=SUM(K{slot_start+1}:K{r5-2})").font = BOLD_FONT
    ws5.cell(row=r5 - 1, column=12, value=f"=SUM(L{slot_start+1}:L{r5-2})").font = BOLD_FONT
    ws5.cell(row=r5 - 1, column=13, value=f"=SUM(M{slot_start+1}:M{r5-2})").font = BOLD_FONT
    cal_df = pd.read_csv(RESULTS_DIR / "log_dispatch_calendar.csv")
    write_df_to_sheet(ws5, cal_df, r5 + 1)
    ws5.freeze_panes = "A4"
    autofit_columns(ws5)

    # 6. Project_CPM_PERT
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

    # 7. Project_EVM_Risks (LIVE EVM FORMULAS!)
    ws7 = wb.create_sheet("Project_EVM_Risks")
    ws7["A1"] = "Week-8 Earned Value Management (Live Formulas) & Risk Register"
    ws7["A1"].font = TITLE_FONT
    evm = s["pmo"]["evm"]
    ws7.cell(row=3, column=1, value="EVM Metric").font = HEADER_FONT
    ws7.cell(row=3, column=2, value="Value / Live Formula").font = HEADER_FONT
    ws7.cell(row=3, column=3, value="Formula / Standard").font = HEADER_FONT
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

    # 8. Financial_Capex_Bridge (LIVE NPV & CUMULATIVE FORMULAS!)
    ws8 = wb.create_sheet("Financial_Capex_Bridge")
    ws8["A1"] = "3-Year Strategic Capex Comparison (INR Lakh | WACC = 12% | Live Excel NPV Formulas)"
    ws8["A1"].font = TITLE_FONT
    ws8.cell(row=3, column=1, value="Discount Rate (WACC)").font = BOLD_FONT
    ws8.cell(row=3, column=2, value=0.12).number_format = "0.0%"
    ws8.cell(row=3, column=2).fill = WARN_FILL
    ws8.cell(row=3, column=2).border = THIN_BORDER

    opts = fin["options_3yr_inr_lakh"]
    comp_headers = ["Strategic Option", "Year 0", "Year 1", "Year 2", "Year 3", "3-Yr Net Cash (SUM)", "NPV @ WACC (Live)", "Payback (Yrs)"]
    for j, h in enumerate(comp_headers, start=1):
        ws8.cell(row=5, column=j, value=h)
    style_header_row(ws8, 5, 1, 8)
    opt_list = [
        ("A. Status Quo Overtime & PTL", opts["status_quo_ot"]["cash_flows"], "Never"),
        ("B. INR 80 L Turnaround (Recommended)", opts["turnaround_80l"]["cash_flows"], opts["turnaround_80l"]["payback_yrs"]),
        ("C. INR 4.5 Cr New Winding Line", opts["new_line_450l"]["cash_flows"], opts["new_line_450l"]["payback_yrs"]),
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

    # Cost-to-Serve Waterfall table
    w = fin["cts_waterfall_inr_unit"]
    cts_df = pd.DataFrame([
        ("Baseline Manufacturing COGS", w["baseline_mfg_cogs"]),
        ("Baseline Overtime & Labor Mix", w["baseline_ot_inefficiency"]),
        ("Baseline Scrap & Rework", w["baseline_scrap_rework"]),
        ("Baseline Outbound Freight & Rush", w["baseline_freight_rush"]),
        ("Baseline Claims & Reverse Returns", w["baseline_claims_reverse"]),
        ("Less: OT & Shift-Mix Saving", -w["saving_ot_cut"]),
        ("Less: Quality & Scrap Saving", -w["saving_quality_scrap"]),
        ("Less: FTL Calendar & Milk-Run Saving", -w["saving_ftl_milkrun"]),
        ("Less: Claims & Reverse Saving", -w["saving_claims_reverse"]),
    ], columns=["Cost_to_Serve_Component", "INR_per_Unit"])
    r8 = write_df_to_sheet(ws8, cts_df, 11, fmt_map={"INR_per_Unit": "+#,##0.0;-#,##0.0;0.0"})
    ws8.cell(row=r8 - 1, column=1, value="POST-TURNAROUND TOTAL CTS (Live SUM)").font = BOLD_FONT
    ws8.cell(row=r8 - 1, column=2, value=f"=SUM(B12:B{r8-2})").number_format = "#,##0.0"
    ws8.cell(row=r8 - 1, column=2).font = BOLD_FONT
    ws8.cell(row=r8 - 1, column=1).fill = HIGHLIGHT_FILL
    ws8.cell(row=r8 - 1, column=2).fill = HIGHLIGHT_FILL

    ws8.freeze_panes = "A6"
    autofit_columns(ws8)

    out_xlsx = RESULTS_DIR / "ApexMotion_Master_Scorecard.xlsx"
    wb.save(out_xlsx)
    print(f"[XLS]  Saved 8-tab workbook -> {out_xlsx.name}")
    return out_xlsx


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    s = load_summaries()
    fin = compute_financial_bridge(s)
    (RESULTS_DIR / "summary_finance.json").write_text(json.dumps(fin, indent=2), encoding="utf-8")

    # Consolidated master KPI JSON for README/verification reconciliation
    master = {**s, "finance": fin}
    (RESULTS_DIR / "master_kpis.json").write_text(json.dumps(master, indent=2), encoding="utf-8")

    make_chart(fin)
    build_excel_scorecard(s, fin)

    opts = fin["options_3yr_inr_lakh"]
    print(
        f"[FIN]  CTS INR {fin['cts_waterfall_inr_unit']['baseline_total_cts']:.1f} -> "
        f"{fin['cts_waterfall_inr_unit']['post_total_cts']:.1f}/u | "
        f"INR 80L NPV={opts['turnaround_80l']['npv_lakh']:+.1f} L (PB {opts['turnaround_80l']['payback_yrs']:.2f} yr)"
    )


if __name__ == "__main__":
    main()
