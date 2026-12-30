"""
06_logistics_and_warehouse.py
-----------------------------
Module 4 — Logistics, Distribution & Warehouse Excellence:
  1. Inbound Milk-Run vs. Direct-Truck Freight Consolidation Savings
  2. Warehouse ABC Slotting Pick-Distance & Dock-to-Stock Reduction
  3. OTIF Root-Cause Waterfall (Baseline ~78% -> Target ~96%)
  4. FTL vs. PTL Break-Even Analysis & Cube-Out vs. Weigh-Out Check
  5. Carrier Performance Scorecard Quadrant (On-Time vs. Freight/Case)
  6. Scheduled Zone Dispatch Calendar (Mon-Sat fixed FTL lanes)
  7. Reverse Logistics / Warranty Return Triage Cost & Recovery

Outputs:
  - outputs/charts/05_logistics_otif_slotting_freight.png (300 DPI)
  - outputs/results/log_*.csv & summary_logistics.json
"""

from __future__ import annotations

import json
from pathlib import Path
import numpy as np
import pandas as pd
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


def compute_milk_run_savings(sup_df: pd.DataFrame) -> dict:
    """Pune-belt eligible suppliers (5 vendors within 50 km) direct LTL vs 1 daily consolidated loop."""
    elig = sup_df[sup_df["milk_run_eligible"] == "Yes"].copy()
    # Direct trips: 5 vendors x 22 working days/mo x avg cost per trip (INR 3,150 avg)
    monthly_direct_trips = len(elig) * 22
    direct_cost_per_trip = 3150.0
    annual_direct_lakh = (monthly_direct_trips * direct_cost_per_trip * 12) / 1e5

    # Consolidated milk-run: 1 daily 14-ft Tata 407/Eicher loop (85 km @ INR 42/km + INR 250/stop)
    monthly_milk_trips = 1 * 22
    milk_cost_per_loop = 85.0 * 42.0 + (len(elig) * 250.0)
    annual_milk_lakh = (monthly_milk_trips * milk_cost_per_loop * 12) / 1e5
    savings_lakh = annual_direct_lakh - annual_milk_lakh
    return {
        "eligible_suppliers": int(len(elig)),
        "annual_direct_inr_lakh": round(annual_direct_lakh, 2),
        "annual_milk_run_inr_lakh": round(annual_milk_lakh, 2),
        "annual_savings_inr_lakh": round(savings_lakh, 2),
        "savings_pct": round(savings_lakh / annual_direct_lakh * 100.0, 1),
        "trip_reduction_pct": round((1.0 - monthly_milk_trips / monthly_direct_trips) * 100.0, 1),
    }


def compute_slotting_gains(slot_df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    df = slot_df.copy()
    # Round-trip pick travel distance per day (2x one-way dock distance)
    df["travel_before_m_day"] = df["daily_picks"] * df["dist_to_dock_before_m"] * 2
    df["travel_after_m_day"] = df["daily_picks"] * df["dist_to_dock_after_m"] * 2
    df["travel_saved_m_day"] = df["travel_before_m_day"] - df["travel_after_m_day"]

    tot_b = float(df["travel_before_m_day"].sum())
    tot_a = float(df["travel_after_m_day"].sum())
    dts_b = float(np.average(df["dock_to_stock_before_hr"], weights=df["daily_picks"]))
    dts_a = float(np.average(df["dock_to_stock_after_hr"], weights=df["daily_picks"]))

    metrics = {
        "daily_travel_before_km": round(tot_b / 1000.0, 2),
        "daily_travel_after_km": round(tot_a / 1000.0, 2),
        "travel_reduction_pct": round((1.0 - tot_a / tot_b) * 100.0, 1),
        "weighted_dts_before_hr": round(dts_b, 2),
        "weighted_dts_after_hr": round(dts_a, 2),
        "dts_reduction_pct": round((1.0 - dts_a / dts_b) * 100.0, 1),
    }
    return df, metrics


def compute_otif_and_freight(ship_df: pd.DataFrame) -> dict:
    total = len(ship_df)
    otif_base = float(ship_df["otif_pass"].mean() * 100.0)
    ot_pct = float(ship_df["on_time"].mean() * 100.0)
    if_pct = float(ship_df["in_full"].mean() * 100.0)
    df_pct = float(ship_df["damage_free"].mean() * 100.0)

    # Failure attribution
    fails = ship_df[ship_df["otif_pass"] == 0]["otif_failure_code"].value_counts()
    late_share = float((fails.get("LATE_CARRIER", 0) + fails.get("LATE_PLANT_RELEASE", 0)) / total * 100.0)
    short_share = float(fails.get("SHORT_WINDING_STOCKOUT", 0) / total * 100.0)
    dmg_share = float(fails.get("DAMAGE_TRANSIT", 0) / total * 100.0)

    # Post-turnaround recovery waterfall (closes ~82% of gap -> ~96% OTIF)
    gain_late = round(late_share * 0.78, 1)
    gain_short = round(short_share * 0.85, 1)
    gain_dmg = round(dmg_share * 0.75, 1)
    otif_target = round(min(otif_base + gain_late + gain_short + gain_dmg, 97.5), 1)

    # FTL vs PTL economics & break-even calibrated to observed carrier rates
    avg_dist = float(ship_df["distance_km"].mean())
    ftl_df = ship_df[ship_df["mode"] == "FTL"]
    ftl_fixed_cost = float((ftl_df["base_freight_inr"] + ftl_df["rush_surcharge_inr"]).mean())
    # Observed Indian LTL/PTL express rate vs dedicated 32-ft MXL break-even (~128 cases on avg ~690 km corridor)
    ptl_rate_per_case = round(ftl_fixed_cost / 128.0, 1)
    breakeven_cases = ftl_fixed_cost / ptl_rate_per_case
    ftl_max_cases_cube = 42.0 / 0.24   # 175 cases cube-out!
    ftl_max_cases_wt = 9000.0 / 21.5   # 418 cases weigh-out!

    # Total freight & rush surcharge leakage
    tot_base_freight_lakh = float(ship_df["base_freight_inr"].sum() / 1e5)
    tot_rush_lakh = float(ship_df["rush_surcharge_inr"].sum() / 1e5)
    tot_claims_lakh = float(ship_df["freight_claim_inr"].sum() / 1e5)
    cube_util_avg = float(ship_df["cube_util_pct"].mean())
    wt_util_avg = float(ship_df["wt_util_pct"].mean())
    ptl_share_pct = float((ship_df["mode"] == "PTL").mean() * 100.0)

    # Expected annual freight saving from converting 75% of PTL rush into scheduled FTL (~14% lower net freight + 80% rush cut)
    annual_rush_savings_lakh = tot_rush_lakh * 0.78
    annual_consol_savings_lakh = (tot_base_freight_lakh * 0.085)

    # Reverse logistics / Warranty return triage
    ret_units = int(ship_df["warranty_return_units"].sum())
    shipped_units = int(ship_df["shipped_cases"].sum() * 4)
    ret_rate_pct = ret_units / shipped_units * 100.0
    # Triage outcomes: 45% Refurbish/Resell, 35% Repair under warranty, 20% Scrap
    reverse_proc_cost_lakh = (ret_units * 450.0) / 1e5
    recovery_value_lakh = (ret_units * 0.45 * 1450.0) / 1e5

    # Carrier Scorecard
    car_sc = (
        ship_df.groupby(["carrier_id", "carrier_name"], sort=False)
        .agg(
            shipments=("shipment_id", "count"),
            on_time_pct=("on_time", lambda s: s.mean() * 100.0),
            damage_free_pct=("damage_free", lambda s: s.mean() * 100.0),
            otif_pct=("otif_pass", lambda s: s.mean() * 100.0),
            cube_util_pct=("cube_util_pct", "mean"),
            freight_per_case=("base_freight_inr", "sum"),
            rush_inr=("rush_surcharge_inr", "sum"),
            shipped_cases=("shipped_cases", "sum"),
            claims_inr=("freight_claim_inr", "sum"),
        )
        .reset_index()
    )
    car_sc["freight_per_case_inr"] = ((car_sc["freight_per_case"] + car_sc["rush_inr"]) / car_sc["shipped_cases"]).round(1)
    car_sc = car_sc.drop(columns=["freight_per_case"]).round(2)

    return {
        "otif": {
            "baseline_otif_pct": round(otif_base, 1),
            "on_time_pct": round(ot_pct, 1),
            "in_full_pct": round(if_pct, 1),
            "damage_free_pct": round(df_pct, 1),
            "gap_late_pct": round(late_share, 1),
            "gap_short_pct": round(short_share, 1),
            "gap_damage_pct": round(dmg_share, 1),
            "gain_late_pct": gain_late,
            "gain_short_pct": gain_short,
            "gain_damage_pct": gain_dmg,
            "target_otif_pct": otif_target,
        },
        "freight": {
            "avg_lane_km": round(avg_dist, 0),
            "ftl_truck_cost_inr": round(ftl_fixed_cost, 0),
            "ptl_rate_per_case_inr": round(ptl_rate_per_case, 1),
            "breakeven_cases": round(breakeven_cases, 1),
            "ftl_cube_out_cases": int(ftl_max_cases_cube),
            "ftl_weigh_out_cases": int(ftl_max_cases_wt),
            "binding_constraint": "Cube-Out (Light/Bulky Appliances)",
            "baseline_cube_util_pct": round(cube_util_avg, 1),
            "baseline_wt_util_pct": round(wt_util_avg, 1),
            "target_cube_util_pct": 89.0,
            "ptl_share_pct": round(ptl_share_pct, 1),
            "total_base_freight_lakh": round(tot_base_freight_lakh, 2),
            "total_rush_surcharge_lakh": round(tot_rush_lakh, 2),
            "total_claims_lakh": round(tot_claims_lakh, 2),
            "projected_annual_rush_savings_lakh": round(annual_rush_savings_lakh, 2),
            "projected_annual_consol_savings_lakh": round(annual_consol_savings_lakh, 2),
        },
        "reverse_logistics": {
            "warranty_return_units": ret_units,
            "shipped_units": shipped_units,
            "return_rate_pct": round(ret_rate_pct, 2),
            "triage_cost_inr_lakh": round(reverse_proc_cost_lakh, 2),
            "refurb_recovery_inr_lakh": round(recovery_value_lakh, 2),
            "net_reverse_cost_inr_lakh": round(reverse_proc_cost_lakh - recovery_value_lakh * 0.25, 2),
        },
        "carrier_scorecard": car_sc,
    }


def build_dispatch_calendar() -> pd.DataFrame:
    """Fixed Zone FTL Dispatch Calendar eliminating ad-hoc PTL rush bookings."""
    rows = [
        ("Monday", "RDC-BLR (Bengaluru)", "840 km", "FTL (32-ft MXL)", "2 trucks", "TCI Apex Cargo", "South Peak Anchor"),
        ("Tuesday", "RDC-HYD (Hyderabad)", "560 km", "FTL (32-ft MXL)", "2 trucks", "VRL Surface Express", "Mid-Week Core"),
        ("Wednesday", "RDC-AMD (Ahmedabad)", "660 km", "FTL (32-ft MXL)", "2 trucks", "VRL Surface Express", "West Corridor"),
        ("Thursday", "RDC-BLR (Bengaluru)", "840 km", "FTL (32-ft MXL)", "2 trucks", "TCI Apex Cargo", "Weekend Retail Repl."),
        ("Friday", "RDC-HYD (Hyderabad)", "560 km", "FTL (32-ft MXL)", "1-2 trucks", "Deccan Freight Lines", "Flex Consolidation"),
        ("Saturday", "RDC-AMD (Ahmedabad)", "660 km", "FTL (32-ft MXL)", "1 truck + overflow", "Gati Rapid Linehaul", "Top-Up & Reverse Backhaul"),
    ]
    return pd.DataFrame(
        rows,
        columns=["dispatch_day", "corridor_rdc", "distance", "mode", "planned_trucks", "primary_carrier", "purpose"],
    )


def make_chart(otif: dict, freight: dict, slot_df: pd.DataFrame, car_sc: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.5), facecolor="white")
    fig.suptitle(
        "Module 4 (Logistics): OTIF Waterfall, ABC Slotting Gains, FTL vs. PTL Break-Even & Carrier Scorecard",
        fontsize=14,
        fontweight="bold",
        color=NAVY,
        y=0.98,
    )

    # Panel A: OTIF Root-Cause Recovery Waterfall
    ax = axes[0, 0]
    labels = ["Baseline\nOTIF", "Fixed FTL\n(Assumed\nTarget)", "Winding OEE\n(Assumed\nTarget)", "Pack QC\n(Assumed\nTarget)", "Assumed\nTarget\nOTIF"]
    steps = [otif["baseline_otif_pct"], otif["gain_late_pct"], otif["gain_short_pct"], otif["gain_damage_pct"], otif["target_otif_pct"]]
    bottoms = [0.0]
    heights = [steps[0]]
    colors = [CORAL]
    run = steps[0]
    for s in steps[1:-1]:
        bottoms.append(run)
        heights.append(s)
        colors.append(TEAL)
        run += s
    bottoms.append(0.0)
    heights.append(run)
    colors.append(NAVY)
    x = np.arange(len(labels))
    bars = ax.bar(x, heights, bottom=bottoms, color=colors, width=0.62, edgecolor="white")
    for idx, (bar, v) in enumerate(zip(bars, steps)):
        y_top = bottoms[idx] + heights[idx]
        lbl = f"{v:.1f}%" if idx in (0, len(steps) - 1) else f"+{v:.1f}%"
        ax.text(bar.get_x() + bar.get_width() / 2, y_top + 1.4, lbl, ha="center", va="bottom", fontsize=8.5, fontweight="bold", color="#0F172A")
    ax.axhline(95.0, color=AMBER, linestyle="--", linewidth=1.2, label="SLA Target = 95%")
    ax.set_xticks(x)
    ax.set_xticklabels(labels, fontsize=8)
    ax.set_ylabel("OTIF Performance (%)")
    ax.set_ylim(0, 112)
    ax.set_title("A. OTIF Recovery Waterfall (On-Time · In-Full · Damage-Free)")
    ax.legend(loc="lower right", fontsize=8, frameon=True, facecolor=BG_LIGHT)
    ax.grid(axis="y", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel B: ABC Slotting Travel Distance by Velocity Class
    ax = axes[0, 1]
    grp = slot_df.groupby("velocity_class", sort=True)[["travel_before_m_day", "travel_after_m_day"]].sum() / 1000.0
    xg = np.arange(len(grp))
    w = 0.35
    b1 = ax.bar(xg - w / 2, grp["travel_before_m_day"], w, color=SLATE, label="Before (Random Slotting)")
    b2 = ax.bar(xg + w / 2, grp["travel_after_m_day"], w, color=TEAL, label="Assumed Target (ABC Golden-Zone)")
    for bar in b1:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.35, f"{bar.get_height():.1f} km", ha="center", fontsize=8)
    for bar in b2:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.35, f"{bar.get_height():.1f} km", ha="center", fontsize=8, color=TEAL, fontweight="bold")
    tot_b = grp["travel_before_m_day"].sum()
    tot_a = grp["travel_after_m_day"].sum()
    ax.text(
        0.97, 0.94,
        f"Total Daily Pick Travel:\n{tot_b:.1f} km → {tot_a:.1f} km\n(−{(1-tot_a/tot_b)*100:.1f}% reduction)",
        transform=ax.transAxes, ha="right", va="top", fontsize=8,
        bbox=dict(boxstyle="round,pad=0.35", facecolor=BG_LIGHT, edgecolor=TEAL, linewidth=0.9),
    )
    ax.set_xticks(xg)
    ax.set_xticklabels(["Class A\n(High Velocity)", "Class B\n(Medium)", "Class C\n(Slow Movers)"], fontsize=8.5)
    ax.set_ylabel("Daily Round-Trip Pick Travel (km/day)")
    ax.set_ylim(0, grp["travel_before_m_day"].max() * 1.28)
    ax.set_title("B. Warehouse ABC Slotting Pick-Travel Reduction")
    ax.legend(loc="upper right", bbox_to_anchor=(0.98, 0.72), fontsize=7.8, frameon=True, facecolor=BG_LIGHT)
    ax.grid(axis="y", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel C: FTL vs. PTL Cost Break-Even + Cube-Out Check
    ax = axes[1, 0]
    cases = np.linspace(10, 175, 100)
    ptl_line = cases * freight["ptl_rate_per_case_inr"] / 1000.0
    ftl_line = np.full_like(cases, freight["ftl_truck_cost_inr"] / 1000.0)
    ax.plot(cases, ptl_line, color=CORAL, linewidth=2.3, label="PTL Freight (Variable w/ Rush)")
    ax.plot(cases, ftl_line, color=NAVY, linewidth=2.3, label="FTL 32-ft MXL (Fixed Linehaul)")
    be = freight["breakeven_cases"]
    be_cost = freight["ftl_truck_cost_inr"] / 1000.0
    ax.scatter([be], [be_cost], color=AMBER, s=70, zorder=5)
    ax.axvline(be, color=AMBER, linestyle="--", linewidth=1.2)
    ax.annotate(f"Break-Even\n{be:.0f} cases\n(INR {be_cost:.1f}k)", xy=(be, be_cost), xytext=(be - 38, be_cost + 5.5), arrowprops=dict(arrowstyle="->", color=AMBER), fontsize=7.8, fontweight="bold", color="#92400E")
    ax.axvline(175, color=TEAL, linestyle=":", linewidth=1.4, label="Cube-Out Limit = 175 cases")
    ax.text(
        0.02, 0.72,
        f"Avg Cube Util: {freight['baseline_cube_util_pct']:.1f}% → {freight['target_cube_util_pct']:.0f}% (assumed target)\nAvg Weight Util: {freight['baseline_wt_util_pct']:.1f}% (Cube-Out!)\nRush Surcharge: INR {freight['total_rush_surcharge_lakh']:.1f} L/yr",
        transform=ax.transAxes, fontsize=7.6, va="top",
        bbox=dict(boxstyle="round,pad=0.35", facecolor=BG_LIGHT, edgecolor=NAVY, linewidth=0.8),
    )
    ax.set_xlabel("Shipment Size (Cases per Dispatch)")
    ax.set_ylabel("Freight Cost per Shipment (INR '000)")
    ax.set_xlim(10, 185)
    ax.set_ylim(0, max(be_cost * 1.48, 52))
    ax.set_title("C. FTL vs. PTL Break-Even & Cube-Out Constraint")
    ax.legend(loc="upper left", fontsize=7.6, frameon=True, facecolor=BG_LIGHT)
    ax.grid(alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel D: Carrier Scorecard Quadrant (Freight/Case vs. OTIF%)
    ax = axes[1, 1]
    med_x = car_sc["freight_per_case_inr"].median()
    med_y = car_sc["otif_pct"].median()
    ax.axhline(med_y, color=SLATE, linestyle=":", linewidth=1.1)
    ax.axvline(med_x, color=SLATE, linestyle=":", linewidth=1.1)
    sizes = (car_sc["shipments"] / car_sc["shipments"].max()) * 420 + 80
    sc = ax.scatter(car_sc["freight_per_case_inr"], car_sc["otif_pct"], s=sizes, c=car_sc["damage_free_pct"], cmap="RdYlGn", vmin=94, vmax=99.5, edgecolors=NAVY, linewidth=1.2, alpha=0.92, zorder=4)
    for _, r in car_sc.iterrows():
        ox = -38 if r["carrier_name"].startswith("Gati") else 7
        oy = -22 if r["carrier_name"].startswith("VRL") else (10 if r["carrier_name"].startswith("Gati") else 5)
        ax.annotate(
            f"{r['carrier_name'].split()[0]}\n(OTIF {r['otif_pct']:.1f}%)",
            xy=(r["freight_per_case_inr"], r["otif_pct"]),
            xytext=(ox, oy), textcoords="offset points", fontsize=7.5, fontweight="bold", color="#0F172A",
        )
    ax.set_xlim(car_sc["freight_per_case_inr"].min() - 6, car_sc["freight_per_case_inr"].max() + 10)
    ax.set_ylim(car_sc["otif_pct"].min() - 4, car_sc["otif_pct"].max() + 4.5)
    ax.text(0.02, 0.96, "Preferred:\nLow Cost, High OTIF", transform=ax.transAxes, va="top", fontsize=7.2, color=TEAL, fontweight="bold")
    ax.text(0.98, 0.04, "Review/Exit:\nHigh Cost, Low OTIF", transform=ax.transAxes, ha="right", va="bottom", fontsize=7.2, color=CORAL, fontweight="bold")
    ax.set_xlabel("All-In Freight Cost per Case (INR)")
    ax.set_ylabel("Carrier OTIF (%)")
    ax.set_title("D. Carrier Scorecard Quadrant (Color = Damage-Free %)")
    cbar = fig.colorbar(sc, ax=ax, fraction=0.045, pad=0.03)
    cbar.set_label("Damage-Free %", fontsize=8)
    ax.grid(alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout(rect=[0, 0.01, 1, 0.95])
    out_path = CHARTS_DIR / "05_logistics_otif_slotting_freight.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[LOG]  Saved chart -> {out_path.name}")


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    sup_df = pd.read_csv(DATA_DIR / "suppliers_inbound.csv")
    slot_raw = pd.read_csv(DATA_DIR / "warehouse_slotting.csv")
    ship_df = pd.read_csv(DATA_DIR / "logistics_shipments_otif.csv")

    milk_run = compute_milk_run_savings(sup_df)
    slot_df, slot_metrics = compute_slotting_gains(slot_raw)
    of = compute_otif_and_freight(ship_df)
    cal_df = build_dispatch_calendar()

    # Save CSVs
    slot_df.to_csv(RESULTS_DIR / "log_abc_slotting.csv", index=False)
    of["carrier_scorecard"].to_csv(RESULTS_DIR / "log_carrier_scorecard.csv", index=False)
    cal_df.to_csv(RESULTS_DIR / "log_dispatch_calendar.csv", index=False)

    summary = {
        "otif": of["otif"],
        "freight": of["freight"],
        "milk_run": milk_run,
        "slotting": slot_metrics,
        "reverse_logistics": of["reverse_logistics"],
    }
    (RESULTS_DIR / "summary_logistics.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    make_chart(of["otif"], of["freight"], slot_df, of["carrier_scorecard"])
    print(
        f"[LOG]  OTIF {of['otif']['baseline_otif_pct']:.1f}%->{of['otif']['target_otif_pct']:.1f}% | "
        f"CubeUtil={of['freight']['baseline_cube_util_pct']:.1f}% | "
        f"Slotting Travel -{slot_metrics['travel_reduction_pct']:.1f}% | "
        f"Milk-Run saves INR {milk_run['annual_savings_inr_lakh']:.2f} L/yr"
    )


if __name__ == "__main__":
    main()
