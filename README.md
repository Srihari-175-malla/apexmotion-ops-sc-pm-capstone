# ApexMotion Appliances — Integrated Industrial Engineering, Operations, Supply Chain, Logistics & Project Turnaround

*Independent Capstone Case Study | Strict Zero-OR | Simulated Data Calibrated to Indian Light-Engineering Benchmarks*

---

## Executive Overview

**ApexMotion Appliances** manufactures **15 SKUs** across 3 motor platforms (Standard AC, BLDC Eco, Smart IoT BLDC) at its **Pune (Chakan)** plant (`30,000 units/month` = `1,200 units/day` over 25 operating days, 2 shifts × 7.5 net hr/shift, **Takt Time = `45.0 sec/unit`**), distributing via **3 Regional Distribution Centers** (Bengaluru, Hyderabad, Ahmedabad) to **60 distributors** plus warranty reverse returns.

**The Strategic Dilemma:** Management proposed an immediate **INR 4.5 Cr (`INR 450.0 L`)** spend on a new Winding & Assembly line because good output stalled at **`925 units/day`** (~23% short of demand), **Winding OEE** sat at **`61.7%`**, **OTIF** slumped to **`79.4%`**, finished-goods DOI bloated to **`32 days`**, and outbound cube utilization lagged at **`68.7%`**.

**The Recommendation:** **Execute the 16-week, `INR 80.0 L` Turnaround & ABC Warehouse Racking Project FIRST** (SMED, TPM, Poka-Yoke, RPW line balancing, ABC golden-zone racking, daily Pune milk-run, and fixed FTL dispatch calendars) before considering major Capex. This unlocks **`1,283 good units/day`** (exceeding the `1,200 u/day` requirement), **`INR 124.2 L/yr`** in recurring OpEx savings, **`INR 230.8 L`** in working capital release (14 days DIO cut), and delivers **`INR +336.3 L` 3-year NPV** (`0.39 yr` payback) vs. **`INR -127.6 L` NPV** for the premature `INR 4.5 Cr` line.

> **Strict Zero-OR Rule:** Zero linear/integer/routing solvers or metaheuristics are used anywhere in this repository. An automated AST check in [src/run_all.py](src/run_all.py) enforces zero imports of `pulp`, `pyomo`, `ortools`, `gurobi`, `cvxpy`, or `scipy.optimize`. Every result relies on closed-form engineering/SC/PM formulas, `scipy.stats`, manual heuristics (Helgeson-Birnie RPW, greedy analytical CPM crashing, float-based resource leveling), SQLite CTE/window functions, and live-formula Excel reporting.

---

## Executive KPI Master Table

*(Every figure below reconciles directly to [outputs/results/master_kpis.json](outputs/results/master_kpis.json) and [outputs/results/ApexMotion_Master_Scorecard.xlsx](outputs/results/ApexMotion_Master_Scorecard.xlsx).)*

| Function | KPI / Metric | Baseline | Post-Turnaround / Target | Impact / Method |
| :--- | :--- | :---: | :---: | :--- |
| **IE** | Winding OEE (A × P × Q) | `61.7%` (`73.8% × 88.0% × 95.0%`) | `85.5%` (`90.4% × 96.0% × 98.5%`) | +23.8 pts (SMED + TPM + Poka-Yoke) |
| **IE** | Good Output (Winding Bottleneck) | `925 units/day` (`58.4 s` eff. CT) | `1,283 units/day` (`42.1 s` eff. CT) | Beats `1,200 u/day` & `45.0 s` Takt |
| **IE** | SMED Changeover (Internal) | `40.0 min` | `15.0 min` | `-62.5%` (4 elements externalized) |
| **IE** | Manual RPW Line Balance Efficiency | `62.4%` (`6` stations) | `86.8%` (`5` stations) | `-1` station/shift; SI `52.76 → 18.96` |
| **IE** | VSM End-to-End Lead Time (PCE) | `32.0 days` (`0.0123%`) | `14.0 days` (`0.0261%`) | `-56.2%` queue wait |
| **Ops** | Dynamic Balance Capability (`Cpk`) | `1.14` (Day `1.43`, Night `0.67`) | `≥ 1.33` | `20` Xbar OOC flags; `1.56%` OOS |
| **Ops** | Night vs. Day Reject Rate (Welch t) | Day `4.06%` vs. Night `6.09%` | Closed gap | `t = 7.156`, `p = 3.08e-11` |
| **Ops** | Breakdown ANOVA (Shift × Drift) | Day `38.7–39.7m`, Night `51.0–62.9m` | Stabilized | `F = 35.925`, `p = 3.66e-18` |
| **Ops** | FMEA Avg RPN (12 Failure Modes) | `198.9` (Max `336`) | `40.8` (Max `72`) | `-79.5%` risk reduction |
| **Ops** | Kingman Queue Wait @90% Util | `4.39 min/unit` | `0.98 min/unit` | `-77.7%`; WIP `29,612 → 16,800 u` |
| **Ops** | Winding Reliability (MTBF / MTTR) | `151.0 min` / `21.3 min` | `285.0 min` / `16.0 min` | TPM autonomous maintenance |
| **SC** | Forecast Accuracy (WAPE vs. MAPE) | MAPE `22.42%` | WAPE `12.63%` (Bias `+2.21%`) | Exposes `AM-IO-05` trap (`78.9%` vs `49.2%`) |
| **SC** | Bullwhip Variance Ratio (Plant/POS) | `2.78×` (RDC `2.21×`, Dist `1.07×`) | Target `~1.25×` | Shared POS & fixed order cadence |
| **SC** | Cash-to-Cash Cycle (`DIO+DSO-DPO`) | `40 days` (`32+46-38`) | `18 days` (`18+42-42`) | Unlocks `INR 230.8 L` cash (DIO cut) |
| **Log** | Network OTIF (OT × IF × DF) | `79.4%` (`87.2% × 95.1% × 97.2%`) | `95.7%` | Fixed FTL + OEE + pack check-weigher |
| **Log** | Outbound Truck Cube Utilization | `68.7%` (Wt `43.6%`, Cube-Out) | `89.0%` | PTL break-even: `128 cases` (`INR 34.4k`) |
| **Log** | ABC Warehouse Pick Travel | `25.6 km/day` (DTS `4.07 hr`) | `14.9 km/day` (DTS `2.32 hr`) | `-41.8%` travel; `-42.9%` DTS |
| **Log** | Pune Inbound Milk-Run Loop | `INR 41.58 L/yr` (Direct) | `INR 12.72 L/yr` (1 loop/d) | Saves `INR 28.86 L/yr` (`-69.4%`) |
| **PMO** | CPM / PERT Duration | `16.0 wk` deterministic | PERT `16.55 wk` (`σ = 0.576 wk`) | `P(≤16 wk) = 17.0%`; `P(≤17 wk) = 78.3%` |
| **PMO** | Greedy Time-Cost Crashing | `16.0 wk` (`INR 80.0 L`) | `14.0 wk` (`INR 82.6 L`) | `+INR 2.6 L` to recover 2 wks |
| **PMO** | Float-Based Resource Leveling | Peak `11 tech` (Var `9.21`) | Peak `9 tech` (Var `4.03`) | `-18.2%` peak, zero schedule slip |
| **PMO** | Week-8 EVM (`BAC = INR 80.0 L`) | `PV 61.55 L`, `EV 54.91 L`, `AC 57.85 L` | `EAC INR 84.28 L` (`VAC -4.28 L`) | `SPI 0.892`, `CPI 0.949`, `TCPI 1.133` |
| **Fin** | Cost-to-Serve (INR/unit) | `INR 1,792.6/unit` | `INR 1,758.1/unit` | Saves `INR 34.5/unit` (`INR 124.2 L/yr`) |
| **Fin** | 3-Year NPV (@12% WACC) | Status Quo: `INR -85.7 L` | **80L Turnaround: `INR +336.3 L`** | `4.5 Cr` Line: `INR -127.6 L` (PB > 3 yr) |

---

## Role-by-Role Navigation Index

| Target Role | Primary Code Modules & Outputs | Key Interview Talking Points |
| :--- | :--- | :--- |
| **Industrial Engineer** | [src/03_ie_shopfloor_diagnostics.py](src/03_ie_shopfloor_diagnostics.py), Chart 01, Excel `IE_OEE_SMED_VSM` | Standard time w/ PFD, Takt vs. Effective CT, manual RPW (`6→5` stns), SMED (`40→15 min`), Spaghetti (`-53.2%`), VSM PCE |
| **Operations Manager / Analyst** | [src/04_ops_analysis_and_manager.py](src/04_ops_analysis_and_manager.py), [sql/01_ops_sc_logistics_kpis.sql](sql/01_ops_sc_logistics_kpis.sql), Charts 02–03, Excel `Ops_SPC_Stats` | Xbar-R & p-charts, `Cpk` (`1.43` Day vs. `0.67` Night), Welch t-test, ANOVA, Chi-Square, FMEA, Kingman's curve, MTBF/MTTR |
| **Supply Chain Manager / Analyst** | [src/05_supply_chain_and_mrp.py](src/05_supply_chain_and_mrp.py), Chart 04, Excel `SC_ABCXYZ_MRP` | 9-box ABC-XYZ, WAPE vs. MAPE trap, Bullwhip (`2.78×`), 2-level MRP explosion (`AM-BL-01`), Safety Stock, C2C (`40→18 d`), Kraljic TLC |
| **Logistics & Warehouse Manager** | [src/06_logistics_and_warehouse.py](src/06_logistics_and_warehouse.py), Chart 05, Excel `Logistics_OTIF_Freight` | Milk-Run (`INR 28.86 L/yr`), ABC slotting (`-41.8%` travel), OTIF waterfall (`79.4%→95.7%`), FTL/PTL break-even (`128` cases), Cube-Out |
| **Project Planning Manager (PMO)** | [src/07_project_planning_pmo.py](src/07_project_planning_pmo.py), Chart 06, Excel `Project_CPM_PERT` & `Project_EVM_Risks` | Pure-Python DAG CPM, PERT `norm.cdf`, greedy crashing (`16→14w`), float-based leveling (`11→9` tech), Week-8 EVM S-curve, Risk Register |

---

## Visual Diagnostics Gallery (300 DPI)

### 1. Industrial Engineering: Takt, OEE Waterfall, SMED & VSM
![IE Diagnostics](outputs/charts/01_ie_takt_oee_smed_vsm.png)

### 2. Operations Analysis: SPC, Capability (`Cpk`) & ANOVA
![Ops SPC and Capability](outputs/charts/02_ops_spc_capability_anova.png)

### 3. Operations Management: FMEA RPN, Kingman's Curve & Reliability Pareto
![Ops FMEA and Kingman](outputs/charts/03_ops_fmea_kingman_reliability.png)

### 4. Supply Chain: ABC–XYZ, WAPE vs. MAPE Trap, Bullwhip & 2-Level MRP
![Supply Chain Diagnostics](outputs/charts/04_sc_abcxyz_forecast_bullwhip_mrp.png)

### 5. Logistics & Warehouse: OTIF Waterfall, ABC Slotting, FTL/PTL & Carrier Scorecard
![Logistics Diagnostics](outputs/charts/05_logistics_otif_slotting_freight.png)

### 6. Project Planning & PMO: CPM Gantt, Resource Leveling, PERT/Crashing & Week-8 EVM
![Project PMO Dashboard](outputs/charts/06_project_gantt_pert_crashing_evm.png)

### 7. Financial Bridge: Cost-to-Serve Waterfall & 3-Year Capex Comparison
![Financial Decision Bridge](outputs/charts/07_cost_to_serve_and_capex_bridge.png)

---

## SQL & Excel Reporting Highlights

- **SQLite Analytical Layer** ([sql/01_ops_sc_logistics_kpis.sql](sql/01_ops_sc_logistics_kpis.sql) → [outputs/results/apexmotion.db](outputs/results/apexmotion.db)): 7 production-style CTE & window-function queries exporting monthly rolling OTIF, shift OEE, cumulative downtime Pareto, top Cost-to-Serve SKUs, supplier lead-time CV/risk rank, carrier composite scorecard, and PTL rush freight leakage.
- **8-Tab Master Excel Scorecard** ([outputs/results/ApexMotion_Master_Scorecard.xlsx](outputs/results/ApexMotion_Master_Scorecard.xlsx)): `Executive_Summary`, `IE_OEE_SMED_VSM`, `Ops_SPC_Stats`, `SC_ABCXYZ_MRP`, `Logistics_OTIF_Freight`, `Project_CPM_PERT`, `Project_EVM_Risks`, and `Financial_Capex_Bridge` — styled with navy headers, INR formats, autofit columns, freeze panes, and **live Excel formulas** (`SUM`, `AVERAGE`, delta ratios, `SV/CV/SPI/CPI/EAC/ETC/VAC/TCPI`, and `NPV`).

---

## Repository Structure

```text
apexmotion-ops-sc-pm-capstone/
├── data/                                # 9 deterministically generated CSVs (seed=42)
├── sql/01_ops_sc_logistics_kpis.sql     # SQLite CTE & window-function KPI suite
├── src/
│   ├── 01_generate_data.py              # Seeded generator calibrated to Indian benchmarks
│   ├── 02_sql_kpi_layer.py              # SQLite loader + query executor
│   ├── 03_ie_shopfloor_diagnostics.py   # Module 1: IE (Time Study, RPW, OEE, SMED, VSM)
│   ├── 04_ops_analysis_and_manager.py   # Module 2: Ops (SPC, Cpk, ANOVA, FMEA, Kingman)
│   ├── 05_supply_chain_and_mrp.py       # Module 3: SC (ABC-XYZ, WAPE/MAPE, Bullwhip, MRP)
│   ├── 06_logistics_and_warehouse.py    # Module 4: Logistics (Milk-Run, Slotting, OTIF, FTL)
│   ├── 07_project_planning_pmo.py       # Module 5: PMO (CPM, PERT, Crashing, Leveling, EVM)
│   ├── 08_financial_bridge_and_excel.py # CTS waterfall, 3-yr NPV, 8-tab Excel workbook
│   └── run_all.py                       # Zero-OR AST audit + sequential pipeline runner
├── outputs/
│   ├── charts/                          # 7 high-res 300 DPI PNG dashboards
│   └── results/                         # apexmotion.db, Excel workbook, CSVs, master_kpis.json
├── docs/
│   ├── EXECUTIVE_PLAYBOOK.md            # 2-page Exec Brief, SQDCM, RACI & 30-60-90 rollout
│   └── INTERVIEW_DEFENSE_NOTES.md       # Role-by-role formula defense + 2-min pitch script
├── requirements.txt
└── .gitignore
```

---

## Quick Start

```bash
pip install -r requirements.txt
python src/run_all.py
```

Running `src/run_all.py` audits zero forbidden OR imports across `src/*.py`, regenerates all 9 CSVs (`seed=42`), builds `apexmotion.db`, exports all 7 PNG charts and `ApexMotion_Master_Scorecard.xlsx`, and prints the reconciled Executive Master KPI Summary Table.

---

## Disclaimer

*This is an independent portfolio capstone case study. **ApexMotion Appliances**, its suppliers, carriers, SKUs, and financial figures are entirely **fictional and synthetically simulated** (`seed=42`), calibrated to realistic Indian light-engineering and fan/motor manufacturing benchmarks (INR values, Pune–Chakan industrial corridor).*
