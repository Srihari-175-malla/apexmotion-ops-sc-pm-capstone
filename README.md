# ApexMotion Appliances — Winding Bottleneck Turnaround & Capex Decision

*Independent Portfolio Case Study | Simulated Data (`seed=42`) Calibrated to Indian Light-Engineering Benchmarks*

> **Data Transparency Note:** **ApexMotion Appliances**, its suppliers, carriers, SKUs, and financials are entirely **fictional and synthetically simulated** (`seed=42`) in [src/01_generate_data.py](src/01_generate_data.py). In particular, the **night-shift quality/downtime penalty and the Day-61 drift signal were deliberately built into the data generator** so SPC and ANOVA demonstrations detect known signals rather than discovering empirical real-world facts. All "after" / post-turnaround numbers entered in code are explicitly labeled **`assumed target`** — they are planning targets, not measured outcomes.

---

## The One Story: Fix the Winding Bottleneck Before Spending `INR 4.5 Cr`

At ApexMotion's Pune (Chakan) plant (`30,000 units/month` = `1,200 units/day`, 2 shifts × 7.5 net hr/shift, **Takt Time = `45.0 sec/unit`**), the **Stator Winding & Varnishing (S2)** station stalls good output at **`925 units/day`** (`61.7%` OEE: `73.8%` Availability × `88.0%` Performance × `95.0%` Quality; effective cycle time **`58.4 s/unit`** vs. `45.0 s` Takt).

Management's proposed reflex is an **`INR 4.5 Cr` (`INR 450.0 L`)** new Winding & Assembly line. This study evaluates executing a **16-week, `INR 80.0 L` whole turnaround programme** first (combining shopfloor SMED/TPM/Poka-Yoke/RPW re-balancing **plus** ABC racking, daily Pune milk-run, fixed FTL dispatch calendars, and claims reduction) — and separately isolates the **winding-only case** (overtime, scrap & rework savings only, no logistics/claims, no working-capital release, full `INR 80.0 L` cost).

> **Important Scope Split:** Of the whole turnaround programme's **`INR 124.20 L/yr`** recurring OpEx savings *(100% assumed target)*, **`67.8%` (`INR 84.24 L/yr`)** comes from **freight, milk-run, claims & reverse logistics**, and only **`32.2%` (`INR 39.96 L/yr`)** comes from **winding-only OT (`INR 8.28 L/yr`) and scrap/rework (`INR 31.68 L/yr`)**. Working-capital release (`INR 230.8 L`, 75% realized in Y1/Y2) is also programme-level, not winding-only.

### Headline Break-Even Findings (Full `INR 80.0 L` Cost Held Fixed)

| Decision Question | Minimum Share of Assumed Gains Required | Corresponding Winding OEE | Good Output / Note |
| :--- | :---: | :---: | :--- |
| **Hit `1,200 good units/day` demand** | **`78.3%`** | **`80.0%`** | `75%` realization (`1,187.6 u/d`) falls **12 u/day short** |
| **Whole turnaround programme 3-Yr NPV > 0 (incl. 75% WC)** | **`19.2%`** | **`66.0%`** | Includes freight, milk-run, claims & WC release (@12% WACC) |
| **Whole turnaround programme 3-Yr NPV > 0 (OpEx only, ex-WC)** | **`29.9%`** | **`68.4%`** | Includes freight, milk-run & claims; zero WC credit |
| **Winding-only 3-Yr NPV > 0 (no logistics, no WC)** | **`93.0%`** | **`83.8%`** | `1,257 u/d`; 100% NPV is only **`+INR 5.99 L`** (`2.28 yr` PB) |
| **Winding-only 5-Yr NPV > 0 (no logistics, no WC)** | **`59.7%`** | **`75.4%`** | `1,131 u/d`; 100% 5-Yr NPV is `+INR 54.06 L` |

*Takeaway:* The **whole turnaround programme** clears its 12% hurdle easily (`19.2%` incl. WC; `29.9%` OpEx-only) because bundled freight/milk-run/claims savings and working-capital release carry most of the financial return. **On winding scrap, rework, and overtime alone over 3 years, the `INR 80.0 L` spend barely breaks even (`+INR 5.99 L` NPV at 100%, `93.0%` break-even share)** — and deferring capacity expansion still requires at least **`78.3%`** of assumed OEE gains (`80.0%` OEE).

---

## Core Winding Bottleneck Diagnostics (IE)

*(Every "after" value below is an **`assumed target`** typed into [src/03_ie_shopfloor_diagnostics.py](src/03_ie_shopfloor_diagnostics.py) or [data/smed_and_fmea.csv](data/smed_and_fmea.csv), except the RPW station assignment which is computed from the modeled precedence elements.)*

| Metric | Baseline (Simulated) | Assumed Target / Modeled | Basis |
| :--- | :---: | :---: | :--- |
| **Winding Availability** | `73.8%` (`40.1m` CO, `47.0m` BD, `30.9m` MS) | `90.4%` (`15m` CO, `18m` BD, `10m` MS) **`(assumed target)`** | SMED + TPM |
| **Winding Performance** | `88.0%` (`12.0%` speed loss) | `96.0%` (`4.0%` speed loss) **`(assumed target)`** | Reduced minor stops |
| **Winding Quality** | `95.0%` (`5.0%` Hi-Pot/rework) | `98.5%` (`1.5%` rejects) **`(assumed target)`** | Poka-Yoke & degassing |
| **Winding OEE (A × P × Q)** | **`61.7%`** | **`85.5%`** **`(assumed target)`** | Computed from A×P×Q |
| **Good Output (S2)** | **`925 units/day`** (`58.4 s` eff. CT) | **`1,283 units/day`** (`42.1 s` eff. CT) **`(assumed target)`** | `1,500 max u/d × OEE` |
| **SMED Internal Changeover** | `40.0 min` | `15.0 min` **`(assumed target)`** | 4 elements externalized |
| **RPW Line Balance Efficiency** | `62.4%` (`6` stations, SI `52.76`) | `86.8%` (`5` stations, SI `18.96`) *(modeled)* | Manual Helgeson-Birnie RPW |
| **VSM End-to-End Lead Time** | `32.0 days` (PCE `0.0123%`) | `14.0 days` (PCE `0.0261%`) **`(assumed target)`** | Typed queue-day targets |

![IE Winding Bottleneck Diagnostics](outputs/charts/01_ie_takt_oee_smed_vsm.png)

---

## Gain-Share Sensitivity Analysis (Full `INR 80.0 L` Cost)

All related benefits — Availability, Performance, Quality, **whole turnaround programme** recurring OpEx (`INR 124.20 L/yr`: `INR 39.96 L/yr` winding-only + `INR 84.24 L/yr` logistics/claims), and working-capital release (`INR 230.8 L` at 100% assumed target; **75% realized** as `50%` in Year 1 + `25%` in Year 2) — are scaled linearly together from `0%` to `100%`. Year-0 cost stays fixed at the **full `INR 80.0 L`**. Source: [outputs/results/fin_sensitivity_table.csv](outputs/results/fin_sensitivity_table.csv) and Excel tab `Sensitivity_Capex_Tests`.

| Gain Share | OEE | Good u/day | Whole OpEx (`L/yr`) | Whole 3Y NPV incl. WC | Whole 3Y NPV ex-WC | Winding-Only OpEx (`L/yr`) | Winding-Only 3Y NPV (no WC) | Winding-Only 3Y PB |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`0%`** | `61.69%` | `925.3` | `0.00` | `-80.00` | `-80.00` | `0.00` | `-80.00` | `> 3 yr` |
| **`25%`** | `67.26%` | `1,009.0` | `31.05` | `+24.07` (`1.63 yr`) | `-13.19` (`2.86 yr`) | `9.99` | `-58.50` | `> 3 yr` |
| **`50%`** | `73.09%` | `1,096.4` | `62.10` | `+128.15` (`0.78 yr`) | `+53.63` (`1.57 yr`) | `19.98` | `-37.01` | `> 3 yr` |
| **`75%`** | `79.17%` | `1,187.6` | `93.15` | `+232.22` (`0.52 yr`) | `+120.44` (`1.14 yr`) | `29.97` | `-15.51` | `2.95 yr` |
| **`100%`** | `85.52%` | `1,282.8` | `124.20` | `+336.29` (`0.39 yr`) | `+187.26` (`0.89 yr`) | `39.96` | **`+5.99`** | **`2.28 yr`** |

*Note:* All cash flows are **pre-tax, unlevered** at **12% WACC**. Year-1 OpEx realization is ramped at **`72%`**, Years 2–3 at **`100%`**. *(5-year winding-only NPV without WC is `+INR 54.06 L` at 100%, `-INR 12.97 L` at 50%, `+INR 20.54 L` at 75%.)*

---

## Is the `INR 4.5 Cr` Line Compared Fairly? (Incl. vs. Excl. Logistics Savings)

### Assumptions Audited in Option C (`INR 450.0 L` New Line)
1. **Shared logistics savings:** In **Cases C1–C6**, Option C is **credited with the exact same `INR 84.24 L/yr` freight, milk-run, claims & reverse-logistics savings** as the whole turnaround programme. **Cases C7–C12** strip out those logistics/claims savings to judge both options on **winding-only OpEx (`INR 39.96 L/yr`)**.
2. **Working-capital omission in C1:** Original C1 credited `75%` of the `INR 230.8 L` WC release (`INR 173.1 L`) to Option B while giving **`INR 0`** to Option C.
3. **Zero residual value in C1/C2:** Charged `100%` of `INR 450 L` upfront with **`INR 0` residual value** after only 3 years of a typical ~10-year equipment life.
4. **Unbacked typed-in upside in C1/C6/C8:** Added `1.18×` OpEx + `INR 38.0 L` (Y2) and `1.25×` OpEx + `INR 52.0 L` (Y3) with **no underlying demand-growth model**.
5. **Build-time lag & pre-tax basis:** Year 1 credits `25%` of OpEx savings to Option C (12-mo build) vs. `72%` to Option B (16-wk turnaround). Pre-tax, unlevered @12% WACC.

### 12-Case Capex Stress Test (`INR Lakh`, 12% WACC)
Source: [outputs/results/fin_capex_fairness_tests.csv](outputs/results/fin_capex_fairness_tests.csv).

**Part A — Crediting Option C with the SAME `INR 84.24 L/yr` Logistics/Claims Savings (`C1–C6`):**

| Case | Horizon | Opt B Whole Prog. (`INR 80 L`) NPV | Opt C (`INR 4.5 Cr`) NPV | Spread (`B − C`) | What Changed |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **C1. Original 3-yr** *(asymmetric)* | `3 yr` | `+336.3` | `-127.6` | `+463.9` | Original coded case (no WC/residual on C; `+38/+52 L` add-ons) |
| **C2. Equal WC & OpEx** | `3 yr` | `+336.3` | `-101.8` | `+438.1` | Removes add-ons; gives C same 75% WC (delayed 1 yr for build) |
| **C3. +70% Y3 Residual on C** | `3 yr` | `+336.3` | **`+122.4`** | `+213.9` | Straight-line Y3 residual on C (`INR 315 L`); B residual = `0` |
| **C4. 5-yr Horizon (no resid.)** | `5 yr` | `+485.7` | `+47.6` | `+438.1` | Equal whole-programme OpEx & 75% WC over 5 yrs; no residual |
| **C5. 5-yr + 50% Residual on C** | `5 yr` | `+485.7` | **`+175.3`** | `+310.4` | 5-yr horizon + straight-line Y5 residual on C (`INR 225 L`) |
| **C6. Orig. Upside + Eq. WC + 70% Res.** | `3 yr` | `+336.3` | **`+229.6`** | `+106.7` | Most favorable C w/ logistics (`1.18×/+38`, `1.25×/+52` + WC + res.) |

**Part B — WITHOUT Logistics/Claims Savings (Winding-Only OpEx = `INR 39.96 L/yr`, `C7–C12`):**

| Case | Horizon | Opt B Winding-Only (`INR 80 L`) NPV | Opt C ex-Logistics (`INR 4.5 Cr`) NPV | Spread (`B − C`) | What Changed |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **C7. No Log., No WC, No Resid.** | `3 yr` | `+6.0` | **`-380.8`** | `+386.8` | Pure winding-only OpEx (`OT + scrap/rework`), no WC/residual |
| **C8. No Log., Orig Add-Ons** | `3 yr` | `+6.0` | **`-300.6`** | `+306.6` | Winding-only OpEx; C keeps `1.18×/+38`, `1.25×/+52` add-ons |
| **C9. No Log., +75% WC on C** | `3 yr` | `+6.0` | **`-247.7`** | `+253.7` | Winding-only OpEx; C credited 75% WC (B: no WC) |
| **C10. No Log., +70% Y3 Resid. on C** | `3 yr` | `+6.0` | **`-156.6`** | `+162.6` | Winding-only OpEx, no WC; C gets `INR 315 L` residual |
| **C11. No Log., +75% WC + 70% Resid.** | `3 yr` | `+6.0` | **`-23.5`** | `+29.5` | Even w/ WC + residual, C stays negative without logistics savings |
| **C12. No Log., 5-yr + 50% Resid.** | `5 yr` | `+54.1` | **`-205.0`** | `+259.1` | 5-yr winding-only OpEx, no WC; C gets `INR 225 L` residual |

**Bottom line:**
- **Without logistics/claims savings, Option C is NPV-negative in ALL 6 cases (`-INR 23.5 L` to `-INR 380.8 L`)**, and Option B winding-only is barely positive over 3 years (`+INR 5.99 L`, `93.0%` break-even share).
- **With logistics/claims savings credited equally (`C1–C6`)**, Option C turns positive once residual value or a 5-year window is included (`+47.6 L` to `+229.6 L`), while the `INR 80 L` **whole turnaround programme** still projects a higher NPV in every case (needing **`+INR 161.5 L/yr`** extra Y2–Y5 margin for C to tie B over 5 years with no residual, or **`+INR 290.3 L/yr`** over Y2–Y3 on 3-yr equal WC). Sequence the **whole turnaround programme** first; gate Option C on sustained demand exceeding ~`1,283 u/day`.

![Capex Decision, Sensitivity & Fair Option C Tests](outputs/charts/07_cost_to_serve_and_capex_bridge.png)

---

## Quick Start

```bash
pip install -r requirements.txt
python src/run_all.py
```

`src/run_all.py` verifies no forbidden OR solver imports exist across `src/*.py`, regenerates all 9 simulated CSVs (`seed=42`), builds [apexmotion.db](outputs/results/apexmotion.db), outputs all 7 PNG charts and the **9-tab live-formula Excel scorecard** [ApexMotion_Master_Scorecard.xlsx](outputs/results/ApexMotion_Master_Scorecard.xlsx) (including `Sensitivity_Capex_Tests`), and prints the summary table.

---

## Additional Analyses

*(Supporting modules retained intact in the repository — separate from the core bottleneck & capex decision story above. Remember: **all "after" values below are `assumed target` planning inputs**, and the night-shift / Day-61 effects are **injected by the simulator**.)*

| Domain | Module & Outputs | Headline Simulated / Assumed-Target Figures |
| :--- | :--- | :--- |
| **Ops Quality & Queueing** | [src/04_ops_analysis_and_manager.py](src/04_ops_analysis_and_manager.py), Excel `Ops_SPC_Stats` | Balance `Cpk = 1.14` (Day `1.43`, Night `0.67` — **injected**); Welch `p = 3.08e-11`, ANOVA `p = 3.66e-18` (**injected**); `20` Xbar OOC; FMEA avg RPN `198.9 → 40.8` *(assumed target)*; Kingman wait @90% `4.39 → 0.98 min` *(assumed target `ca/cs`)*; MTBF `151 → 285 min` / MTTR `21.3 → 16 min` *(assumed target)* |
| **Supply Chain & MRP** | [src/05_supply_chain_and_mrp.py](src/05_supply_chain_and_mrp.py), Excel `SC_ABCXYZ_MRP` | 9-box ABC-XYZ (15 SKUs); WAPE `12.63%` vs. MAPE `22.42%` (Bias `+2.21%`, `AM-IO-05` `78.9%` MAPE trap); Bullwhip `2.78×` (Plant/POS); 2-level MRP (`AM-BL-01`, 12 wks); C2C `40 d → 18 d` *(assumed target; projects `INR 230.8 L` WC release)* |
| **Logistics & Warehouse** | [src/06_logistics_and_warehouse.py](src/06_logistics_and_warehouse.py), Excel `Logistics_OTIF_Freight` | OTIF `79.4% → 95.7%` *(assumed target recovery shares)*; Outbound cube util `68.7% → 89%` *(assumed target; cube-out @ `175` cases, PTL break-even `128` cases)*; ABC pick travel `25.6 → 14.9 km/day` *(assumed target)*; Pune milk-run projects `INR 28.86 L/yr` savings *(assumed loop cost)* |
| **Project PMO (16-Wk Plan)** | [src/07_project_planning_pmo.py](src/07_project_planning_pmo.py), Excel `Project_CPM_PERT` & `Project_EVM_Risks` | 18-task DAG CPM `16.0 wk`; PERT `16.55 wk` (`σ = 0.576`, `P(≤16w) = 17.0%`); greedy crashing `16 → 14 wk` (`+INR 2.6 L`); float-based leveling peak `11 → 9` tech; Wk-8 EVM (`BAC 80.0 L`): `SPI 0.892`, `CPI 0.949`, `EAC INR 84.28 L`, `TCPI 1.133` |
| **SQL KPI Layer** | [sql/01_ops_sc_logistics_kpis.sql](sql/01_ops_sc_logistics_kpis.sql), [src/02_sql_kpi_layer.py](src/02_sql_kpi_layer.py) | 7 SQLite CTE/window-function queries → `outputs/results/sql_*.csv` |
| **Governance & Prep Docs** | [docs/EXECUTIVE_PLAYBOOK.md](docs/EXECUTIVE_PLAYBOOK.md), [docs/INTERVIEW_DEFENSE_NOTES.md](docs/INTERVIEW_DEFENSE_NOTES.md) | 2-page exec brief, SQDCM board, RACI, 30-60-90 rollout & role-by-role formula notes |

### Additional Charts (300 DPI)

![Ops SPC and Capability](outputs/charts/02_ops_spc_capability_anova.png)
![Ops FMEA and Kingman](outputs/charts/03_ops_fmea_kingman_reliability.png)
![Supply Chain Diagnostics](outputs/charts/04_sc_abcxyz_forecast_bullwhip_mrp.png)
![Logistics Diagnostics](outputs/charts/05_logistics_otif_slotting_freight.png)
![Project PMO Dashboard](outputs/charts/06_project_gantt_pert_crashing_evm.png)

---

## Repository Structure

```text
apexmotion-ops-sc-pm-capstone/
├── data/                                # 9 simulated CSVs (seed=42)
├── sql/01_ops_sc_logistics_kpis.sql     # SQLite CTE & window-function KPI queries
├── src/                                 # Scripts 01–08 + run_all.py (solver-free AST audit)
├── outputs/
│   ├── charts/                          # 7 PNG dashboards (300 DPI)
│   └── results/                         # apexmotion.db, 9-tab Excel, CSVs, master_kpis.json
├── docs/                                # Executive Playbook & Interview Defense Notes
├── requirements.txt
└── .gitignore
```

*No external optimization solvers (`pulp`, `pyomo`, `ortools`, `gurobi`, `cvxpy`, `scipy.optimize`) are used anywhere; [src/run_all.py](src/run_all.py) checks this automatically via AST.*
