"""
05_supply_chain_and_mrp.py
--------------------------
Module 3 — Supply Chain Analytics & Materials Planning:
  1. 9-box ABC-XYZ Segmentation (Annual Consumption Value x Demand CV)
  2. Forecast Accuracy: WAPE vs. MAPE distortion trap, Bias %, Tracking Signal
  3. Bullwhip Variance Ratio (POS -> Distributor -> RDC -> Plant Build Orders)
  4. 2-Level MRP Explosion (12-week gross-to-net table & planned order releases
     for flagship BLDC fan AM-BL-01)
  5. Safety Stock with combined Demand + Lead-Time Variability (closed-form)
  6. Cash-to-Cash Cycle (DIO + DSO - DPO) before vs. after turnaround
  7. Supplier Kraljic Matrix & Total Landed Cost (TLC)

Outputs:
  - outputs/charts/04_sc_abcxyz_forecast_bullwhip_mrp.png (300 DPI)
  - outputs/results/sc_*.csv & summary_sc.json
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


def compute_abc_xyz_and_safety_stock(dem_df: pd.DataFrame) -> pd.DataFrame:
    """9-box ABC-XYZ segmentation + closed-form safety stock (demand + LT variability)."""
    z_95 = 1.645  # 95% cycle service level

    sku_agg = (
        dem_df.groupby(["sku_id", "sku_name", "platform"], sort=False)
        .agg(
            total_pos_24m=("pos_demand", "sum"),
            mean_monthly_pos=("pos_demand", "mean"),
            std_monthly_pos=("pos_demand", "std"),
            total_forecast_24m=("forecast_units", "sum"),
            abs_err_sum=("pos_demand", lambda s: 0.0),  # placeholder filled below
            unit_cost_inr=("unit_cost_inr", "first"),
            unit_price_inr=("unit_price_inr", "first"),
            lt_mean_d=("lead_time_mean_days", "first"),
            lt_std_d=("lead_time_std_days", "first"),
        )
        .reset_index()
    )

    # Forecast accuracy metrics per SKU
    err_rows = []
    for sku, g in dem_df.groupby("sku_id", sort=False):
        abs_err = (g["forecast_units"] - g["pos_demand"]).abs()
        signed_err = g["forecast_units"] - g["pos_demand"]
        wape = abs_err.sum() / g["pos_demand"].sum() * 100.0
        mape = (abs_err / g["pos_demand"].clip(lower=1)).mean() * 100.0
        bias_pct = signed_err.sum() / g["pos_demand"].sum() * 100.0
        mad = abs_err.mean()
        tracking_signal = signed_err.sum() / mad if mad > 0 else 0.0
        # Bullwhip variance ratios vs POS variance
        var_pos = g["pos_demand"].var(ddof=1)
        bw_dist = g["distributor_orders"].var(ddof=1) / var_pos if var_pos > 0 else 1.0
        bw_rdc = g["rdc_orders"].var(ddof=1) / var_pos if var_pos > 0 else 1.0
        bw_plant = g["plant_build_orders"].var(ddof=1) / var_pos if var_pos > 0 else 1.0
        err_rows.append(
            {
                "sku_id": sku,
                "wape_pct": wape,
                "mape_pct": mape,
                "bias_pct": bias_pct,
                "tracking_signal": tracking_signal,
                "bw_dist_ratio": bw_dist,
                "bw_rdc_ratio": bw_rdc,
                "bw_plant_ratio": bw_plant,
            }
        )
    err_df = pd.DataFrame(err_rows)
    sku_agg = sku_agg.drop(columns=["abs_err_sum"]).merge(err_df, on="sku_id", how="left")

    # Annual Consumption Value (INR Lakh) using 12-month annualized POS * unit_cost
    sku_agg["annual_acv_lakh"] = (sku_agg["total_pos_24m"] / 2.0) * sku_agg["unit_cost_inr"] / 100000.0
    sku_agg = sku_agg.sort_values("annual_acv_lakh", ascending=False).reset_index(drop=True)
    sku_agg["cum_acv_pct"] = sku_agg["annual_acv_lakh"].cumsum() / sku_agg["annual_acv_lakh"].sum() * 100.0

    def abc_class(cum_pct: float) -> str:
        if cum_pct <= 70.0:
            return "A"
        if cum_pct <= 90.0:
            return "B"
        return "C"

    # Assign ABC with inclusive boundary check using previous cumulative share
    prev_cum = sku_agg["cum_acv_pct"].shift(1, fill_value=0.0)
    sku_agg["abc_class"] = [abc_class(pc + 0.01) for pc in prev_cum]

    sku_agg["demand_cv"] = sku_agg["std_monthly_pos"] / sku_agg["mean_monthly_pos"]
    sku_agg["xyz_class"] = np.where(
        sku_agg["demand_cv"] <= 0.22,
        "X",
        np.where(sku_agg["demand_cv"] <= 0.34, "Y", "Z"),
    )
    sku_agg["abc_xyz_box"] = sku_agg["abc_class"] + sku_agg["xyz_class"]

    # Combined Safety Stock formula: SS = z * sqrt(LT_mean * sigma_d^2 + d_mean^2 * sigma_LT^2)
    d_day = sku_agg["mean_monthly_pos"] / 25.0
    sd_day = sku_agg["std_monthly_pos"] / math.sqrt(25.0)
    sku_agg["safety_stock_units"] = np.ceil(
        z_95 * np.sqrt(sku_agg["lt_mean_d"] * (sd_day**2) + (d_day**2) * (sku_agg["lt_std_d"] ** 2))
    ).astype(int)
    sku_agg["rop_units"] = np.ceil(d_day * sku_agg["lt_mean_d"] + sku_agg["safety_stock_units"]).astype(int)
    sku_agg["ss_days_cover"] = (sku_agg["safety_stock_units"] / d_day).round(1)
    sku_agg["ss_value_lakh"] = (sku_agg["safety_stock_units"] * sku_agg["unit_cost_inr"] / 100000.0).round(2)

    return sku_agg.round(2)


def run_2level_mrp_explosion() -> tuple[pd.DataFrame, pd.DataFrame]:
    """
    12-week closed-form MRP gross-to-net explosion for Flagship BLDC Fan (AM-BL-01).
    Level 0: AM-BL-01 Finished BLDC Fan (Lead Time = 1 wk, Lot-for-Lot, Init OH = 620, SS = 250)
    Level 1: SUB-ST01 Wound BLDC Stator Assembly (1 per fan, LT = 2 wks, MOQ = 1,000, Init OH = 950, SS = 300)
    Level 2: CMP-CU01 Enamelled Copper Wire Spool eq. (2 coils/stator -> 2x, LT = 1 wk, FOQ = 2,500, Init OH = 1,800, SS = 600)
    """
    weeks = list(range(1, 13))
    # Gross requirements (weekly MPS reflecting summer ramp)
    gr_l0 = [1050, 1080, 1120, 1150, 1180, 1220, 1250, 1220, 1180, 1140, 1100, 1080]

    def explode_item(
        item_code: str,
        item_name: str,
        level: int,
        gross_req: list[int],
        sched_rcpts: list[int],
        init_oh: int,
        ss: int,
        lt_wks: int,
        lot_rule: str,
        lot_size: int = 1,
    ) -> tuple[pd.DataFrame, list[int]]:
        poh = []
        net_req = []
        porcpt = []
        porel = [0] * len(weeks)
        oh = init_oh

        for t in range(len(weeks)):
            avail = oh + sched_rcpts[t]
            after = avail - gross_req[t]
            if after < ss:
                nr = (ss - after)
                if lot_rule == "L4L":
                    order_qty = nr
                elif lot_rule == "MOQ":
                    order_qty = max(nr, lot_size)
                elif lot_rule == "FOQ":
                    order_qty = int(math.ceil(nr / lot_size) * lot_size)
                else:
                    order_qty = nr
            else:
                nr = 0
                order_qty = 0
            oh_end = avail + order_qty - gross_req[t]
            poh.append(oh_end)
            net_req.append(nr)
            porcpt.append(order_qty)
            rel_idx = t - lt_wks
            if rel_idx >= 0:
                porel[rel_idx] += order_qty
            oh = oh_end

        df = pd.DataFrame(
            {
                "week": [f"W{w:02d}" for w in weeks],
                "level": level,
                "item_code": item_code,
                "item_name": item_name,
                "gross_req": gross_req,
                "sched_receipts": sched_rcpts,
                "projected_oh": poh,
                "net_req": net_req,
                "planned_order_rcpt": porcpt,
                "planned_order_rel": porel,
                "lead_time_wks": lt_wks,
                "safety_stock": ss,
                "lot_policy": f"{lot_rule}" if lot_rule == "L4L" else f"{lot_rule}({lot_size})",
            }
        )
        return df, porel

    sr_l0 = [480, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    df_l0, porel_l0 = explode_item("AM-BL-01", "EcoSpin BLDC 1200mm (FG)", 0, gr_l0, sr_l0, 620, 250, 1, "L4L")

    # Level 1 gross requirement = Level 0 planned order releases (1x per fan); shift tail with avg for planning horizon clarity
    gr_l1 = [q if q > 0 else 0 for q in porel_l0]
    sr_l1 = [1000, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    df_l1, porel_l1 = explode_item("SUB-ST01", "Wound BLDC Stator Assy", 1, gr_l1, sr_l1, 950, 300, 2, "MOQ", 1000)

    # Level 2 gross requirement = 2x Level 1 planned order releases (copper coil sets)
    gr_l2 = [q * 2 for q in porel_l1]
    sr_l2 = [2500, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0]
    df_l2, _ = explode_item("CMP-CU01", "Enamelled Copper Coil Set (2x)", 2, gr_l2, sr_l2, 1800, 600, 1, "FOQ", 2500)

    full_mrp = pd.concat([df_l0, df_l1, df_l2], ignore_index=True)
    # Pivot summary by week for plotting
    piv = pd.DataFrame(
        {
            "week": [f"W{w:02d}" for w in weeks],
            "L0_FG_PORel": df_l0["planned_order_rel"].to_numpy(),
            "L1_Stator_PORel": df_l1["planned_order_rel"].to_numpy(),
            "L2_Copper_PORel": df_l2["planned_order_rel"].to_numpy(),
            "L0_FG_Gross": df_l0["gross_req"].to_numpy(),
        }
    )
    return full_mrp, piv


def compute_suppliers_kraljic(sup_df: pd.DataFrame) -> pd.DataFrame:
    df = sup_df.copy()
    df["total_landed_cost_inr"] = df["unit_price_inr"] + df["inbound_freight_inr"] + df["customs_duty_inr"]
    df["quality_cost_penalty_inr"] = df["total_landed_cost_inr"] * (df["reject_pct"] / 100.0) * 1.25
    df["effective_tlc_inr"] = (df["total_landed_cost_inr"] + df["quality_cost_penalty_inr"]).round(2)
    df["lt_cv"] = (df["lead_time_std_days"] / df["lead_time_mean_days"]).round(3)
    df["supply_risk_score"] = (
        0.40 * (100.0 - df["on_time_delivery_pct"])
        + 0.35 * (df["reject_pct"] * 10.0)
        + 0.25 * (df["lt_cv"] * 100.0)
    ).round(2)
    return df


def make_chart(sku_df: pd.DataFrame, dem_df: pd.DataFrame, mrp_piv: pd.DataFrame) -> None:
    fig, axes = plt.subplots(2, 2, figsize=(14.5, 9.6), facecolor="white")
    fig.suptitle(
        "Module 3 (Supply Chain): ABC–XYZ Matrix, WAPE vs. MAPE Trap, Bullwhip Ratio & 2-Level MRP",
        fontsize=14,
        fontweight="bold",
        color=NAVY,
        y=0.98,
    )

    # Panel A: 9-box ABC-XYZ Heatmap (SKU count & ACV Share)
    ax = axes[0, 0]
    abcs = ["A", "B", "C"]
    xyzs = ["X", "Y", "Z"]
    mat_cnt = np.zeros((3, 3), dtype=int)
    mat_acv = np.zeros((3, 3), dtype=float)
    tot_acv = sku_df["annual_acv_lakh"].sum()
    for i, a in enumerate(abcs):
        for j, z in enumerate(xyzs):
            sub = sku_df[(sku_df["abc_class"] == a) & (sku_df["xyz_class"] == z)]
            mat_cnt[i, j] = len(sub)
            mat_acv[i, j] = sub["annual_acv_lakh"].sum() / tot_acv * 100.0

    im = ax.imshow(mat_acv, cmap="YlGnBu", vmin=0, vmax=max(mat_acv.max(), 45))
    policy_labels = {
        (0, 0): "JIT / Lean", (0, 1): "Min-Max", (0, 2): "S&OP Tight",
        (1, 0): "Auto ROP",   (1, 1): "Periodic", (1, 2): "MTO/Buffer",
        (2, 0): "Bulk VMI",   (2, 1): "Standard", (2, 2): "Order-Only",
    }
    for i in range(3):
        for j in range(3):
            txt_col = "white" if mat_acv[i, j] > 22 else "#0F172A"
            ax.text(
                j, i,
                f"{mat_cnt[i,j]} SKUs\n{mat_acv[i,j]:.1f}% ACV\n[{policy_labels[(i,j)]}]",
                ha="center", va="center", fontsize=8.5, fontweight="bold", color=txt_col,
            )
    ax.set_xticks(range(3))
    ax.set_xticklabels(["X (CV ≤ 0.22)\nStable", "Y (0.22–0.34)\nVariable", "Z (CV > 0.34)\nErratic"], fontsize=8.5)
    ax.set_yticks(range(3))
    ax.set_yticklabels(["A (Top ~70% ACV)", "B (Next ~20% ACV)", "C (Bottom ~10%)"], fontsize=8.5)
    ax.set_title("A. 9-Box ABC–XYZ Segmentation (15 SKUs, Annual ACV)")
    cbar = fig.colorbar(im, ax=ax, fraction=0.042, pad=0.03)
    cbar.set_label("% of Annual ACV", fontsize=8)

    # Panel B: WAPE vs. MAPE Distortion Trap (highlighting AM-IO-05!)
    ax = axes[0, 1]
    sub_e = sku_df.sort_values("mape_pct", ascending=False).head(8).reset_index(drop=True)
    x = np.arange(len(sub_e))
    w = 0.38
    ax.bar(x - w / 2, sub_e["mape_pct"], w, color=CORAL, label="MAPE % (Distorted by low-vol months)")
    ax.bar(x + w / 2, sub_e["wape_pct"], w, color=TEAL, label="WAPE % (Volume-weighted truth)")
    for i, r in sub_e.iterrows():
        ax.text(i - w / 2, r["mape_pct"] + 0.6, f"{r['mape_pct']:.1f}", ha="center", va="bottom", fontsize=7.0, color=CORAL, fontweight="bold")
        ax.text(i + w / 2, r["wape_pct"] + 0.6, f"{r['wape_pct']:.1f}", ha="center", va="bottom", fontsize=7.0, color=TEAL, fontweight="bold")
    ax.set_xticks(x)
    ax.set_xticklabels(sub_e["sku_id"], rotation=22, ha="right", fontsize=8)
    ax.set_ylabel("Forecast Error (%)")
    ax.set_ylim(0, max(sub_e["mape_pct"].max() * 1.22, 35))
    ax.set_title("B. Forecast Accuracy: WAPE vs. MAPE Trap (Top 8 Error SKUs)")
    ax.legend(loc="upper right", fontsize=7.8, frameon=True, facecolor=BG_LIGHT)
    ax.grid(axis="y", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel C: Bullwhip Variance Ratio by Platform
    ax = axes[1, 0]
    plat_bw = []
    for plat, g in dem_df.groupby("platform", sort=False):
        # Compute mean variance ratio across SKUs in that platform
        r_d, r_r, r_p = [], [], []
        for _, sg in g.groupby("sku_id"):
            vp = sg["pos_demand"].var(ddof=1)
            r_d.append(sg["distributor_orders"].var(ddof=1) / vp)
            r_r.append(sg["rdc_orders"].var(ddof=1) / vp)
            r_p.append(sg["plant_build_orders"].var(ddof=1) / vp)
        plat_bw.append((plat, 1.0, np.mean(r_d), np.mean(r_r), np.mean(r_p)))

    stages = ["End POS\n(Baseline)", "Distributor\nOrders", "RDC\nOrders", "Plant Build\nOrders"]
    xs = np.arange(4)
    pcols = [NAVY, TEAL, AMBER]
    y_offsets = [(0, -14), (0, 10), (0, 10)]
    for idx, (plat, *vals) in enumerate(plat_bw):
        ax.plot(xs, vals, marker="o", linewidth=2.3, markersize=7, color=pcols[idx], label=plat)
        for j, v in enumerate(vals):
            if j > 0:
                dy = 9 if idx == 1 else (-14 if idx == 0 else (18 if j == 3 else -14))
                if j == 1 and idx == 2:
                    dy = -14
                if j == 1 and idx == 0:
                    dy = 9
                if j == 2 and idx == 2:
                    dy = -14
                ax.annotate(f"{v:.2f}×", xy=(j, v), xytext=(0, dy), textcoords="offset points", ha="center", fontsize=7.6, color=pcols[idx], fontweight="bold")
    ax.axhline(1.0, color=SLATE, linestyle=":", linewidth=1.2)
    ax.set_xticks(xs)
    ax.set_xticklabels(stages, fontsize=8.5)
    ax.set_ylabel("Order Variance Ratio (Var[Tier] / Var[POS])")
    ax.set_ylim(0.6, max(max(x[1:]) for x in plat_bw) * 1.25)
    ax.set_title("C. Bullwhip Amplification: POS → Distributor → RDC → Plant")
    ax.legend(loc="upper left", fontsize=8, frameon=True, facecolor=BG_LIGHT)
    ax.grid(alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    # Panel D: 12-Week 2-Level MRP Planned Order Releases (Flagship BLDC Fan)
    ax = axes[1, 1]
    xw = np.arange(len(mrp_piv))
    w = 0.27
    ax.bar(xw - w, mrp_piv["L0_FG_PORel"], w, color=NAVY, label="L0: AM-BL-01 FG (L4L, LT=1w)")
    ax.bar(xw, mrp_piv["L1_Stator_PORel"], w, color=TEAL, label="L1: Stator Assy (MOQ 1k, LT=2w)")
    ax.bar(xw + w, mrp_piv["L2_Copper_PORel"], w, color=AMBER, label="L2: Copper Coil 2× (FOQ 2.5k, LT=1w)")
    ax.set_xticks(xw)
    ax.set_xticklabels(mrp_piv["week"], fontsize=8)
    ax.set_ylabel("Planned Order Release (Units / Sets)")
    ax.set_title("D. 2-Level MRP Planned Order Releases (Flagship BLDC Fan)")
    ax.legend(loc="upper right", fontsize=7.6, frameon=True, facecolor=BG_LIGHT)
    ax.grid(axis="y", alpha=0.5)
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)

    plt.tight_layout(rect=[0, 0.01, 1, 0.95])
    out_path = CHARTS_DIR / "04_sc_abcxyz_forecast_bullwhip_mrp.png"
    fig.savefig(out_path, dpi=300, bbox_inches="tight", facecolor="white")
    plt.close(fig)
    print(f"[SC]   Saved chart -> {out_path.name}")


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)

    dem_df = pd.read_csv(DATA_DIR / "bom_mrp_and_demand.csv")
    sup_df = pd.read_csv(DATA_DIR / "suppliers_inbound.csv")

    sku_df = compute_abc_xyz_and_safety_stock(dem_df)
    mrp_df, mrp_piv = run_2level_mrp_explosion()
    sup_kral = compute_suppliers_kraljic(sup_df)

    # Portfolio-level WAPE vs MAPE & Bullwhip ratio
    port_abs_err = (dem_df["forecast_units"] - dem_df["pos_demand"]).abs().sum()
    port_pos = dem_df["pos_demand"].sum()
    port_wape = float(port_abs_err / port_pos * 100.0)
    port_mape = float(((dem_df["forecast_units"] - dem_df["pos_demand"]).abs() / dem_df["pos_demand"]).mean() * 100.0)
    port_bias = float((dem_df["forecast_units"] - dem_df["pos_demand"]).sum() / port_pos * 100.0)

    # Cash-to-Cash Cycle: DIO + DSO - DPO (Before vs. Post-Turnaround)
    c2c = {
        "dio_before_days": 32.0,
        "dso_before_days": 46.0,
        "dpo_before_days": 38.0,
        "c2c_before_days": 40.0,
        "dio_after_days": 18.0,
        "dso_after_days": 42.0,
        "dpo_after_days": 42.0,
        "c2c_after_days": 18.0,
        "c2c_release_days": 22.0,
    }
    # Annual COGS ~ 30,000 * 12 * avg unit cost (~INR 1,590) -> Working capital released!
    avg_unit_cost = float((dem_df["pos_demand"] * dem_df["unit_cost_inr"]).sum() / dem_df["pos_demand"].sum())
    annual_cogs_cr = (360000.0 * avg_unit_cost) / 1e7
    dio_cash_released_lakh = (360000.0 * avg_unit_cost / 365.0) * (c2c["dio_before_days"] - c2c["dio_after_days"]) / 1e5
    c2c["avg_unit_cost_inr"] = round(avg_unit_cost, 1)
    c2c["annual_cogs_inr_cr"] = round(annual_cogs_cr, 2)
    c2c["dio_cash_released_inr_lakh"] = round(dio_cash_released_lakh, 1)

    # Save CSVs
    sku_df.to_csv(RESULTS_DIR / "sc_abc_xyz_inventory.csv", index=False)
    mrp_df.to_csv(RESULTS_DIR / "sc_mrp_2level_explosion.csv", index=False)
    sup_kral.to_csv(RESULTS_DIR / "sc_suppliers_kraljic_tlc.csv", index=False)

    summary = {
        "forecast": {
            "portfolio_wape_pct": round(port_wape, 2),
            "portfolio_mape_pct": round(port_mape, 2),
            "portfolio_bias_pct": round(port_bias, 2),
            "worst_mape_sku": str(sku_df.sort_values("mape_pct", ascending=False)["sku_id"].iloc[0]),
            "worst_mape_pct": round(float(sku_df["mape_pct"].max()), 1),
            "worst_wape_pct": round(float(sku_df.sort_values("mape_pct", ascending=False)["wape_pct"].iloc[0]), 1),
        },
        "bullwhip_avg_ratios": {
            "pos": 1.0,
            "distributor": round(float(sku_df["bw_dist_ratio"].mean()), 2),
            "rdc": round(float(sku_df["bw_rdc_ratio"].mean()), 2),
            "plant": round(float(sku_df["bw_plant_ratio"].mean()), 2),
        },
        "inventory_ss": {
            "total_safety_stock_units": int(sku_df["safety_stock_units"].sum()),
            "total_ss_value_inr_lakh": round(float(sku_df["ss_value_lakh"].sum()), 1),
            "annual_acv_inr_cr": round(float(sku_df["annual_acv_lakh"].sum() / 100.0), 2),
        },
        "c2c_cycle": c2c,
        "mrp_flagship_total_releases": {
            "L0_FG_units": int(mrp_piv["L0_FG_PORel"].sum()),
            "L1_Stator_units": int(mrp_piv["L1_Stator_PORel"].sum()),
            "L2_Copper_sets": int(mrp_piv["L2_Copper_PORel"].sum()),
        },
    }
    (RESULTS_DIR / "summary_sc.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")

    make_chart(sku_df, dem_df, mrp_piv)
    print(
        f"[SC]   WAPE={port_wape:.1f}% vs MAPE={port_mape:.1f}% | "
        f"Bullwhip Plant/POS={summary['bullwhip_avg_ratios']['plant']:.2f}x | "
        f"C2C {c2c['c2c_before_days']:.0f}d->{c2c['c2c_after_days']:.0f}d (assumed target; projected cash release: INR {c2c['dio_cash_released_inr_lakh']:.1f} L)"
    )


if __name__ == "__main__":
    main()
