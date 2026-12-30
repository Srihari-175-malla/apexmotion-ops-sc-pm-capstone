# ApexMotion Appliances — Winding Bottleneck Turnaround & Capex Decision

*Independent Portfolio Case Study | Simulated Data (`seed=42`) Calibrated to Indian Light-Engineering Benchmarks*

> **Data Transparency Note:** **ApexMotion Appliances**, its suppliers, carriers, SKUs, and financials are entirely **fictional and synthetically simulated** (`seed=42`) in [src/01_generate_data.py](src/01_generate_data.py). In particular, the **night-shift quality/downtime penalty and the Day-61 drift signal were deliberately built into the data generator** so SPC and ANOVA demonstrations detect known signals rather than discovering empirical real-world facts. All "after" / post-turnaround numbers entered in code are explicitly labeled **`assumed target`** — they are planning targets, not measured outcomes.

---

## The One Story: Fix the Winding Bottleneck Before Spending `INR 4.5 Cr`

At ApexMotion's Pune (Chakan) plant (`30,000 units/month` = `1,200 units/day`, 2 shifts × 7.5 net hr/shift, **Takt Time = `45.0 sec/unit`**), the **Stator Winding & Varnishing (S2)** station stalls good output at **`925 units/day`** (`61.7%` OEE: `73.8%` Availability × `88.0%` Performance × `95.0%` Quality; effective cycle time **`58.4 s/unit`** vs. `45.0 s` Takt).

Management's proposed reflex is an **`INR 4.5 Cr` (`INR 450.0 L`)** new Winding & Assembly line. This study evaluates executing a **16-week, `INR 80.0 L` turnaround** first (SMED tooling, TPM, Poka-Yoke, and RPW line re-balancing) and tests **how much of the assumed gains must actually materialize** before committing capital.

### Headline Break-Even Findings (Full `INR 80.0 L` Cost Held Fixed)

| Decision Question | Minimum Share of Assumed Gains Required | Corresponding Winding OEE | Good Output / Note |
| :--- | :---: | :---: | :--- |
| **Hit `1,200 good units/day` demand** | **`78.3%`** | **`80.0%`** | `75%` realization (`1,187.6 u/d`) falls **12 u/day short** |
| **Achieve positive 3-Yr NPV (incl. 75% WC release)** | **`19.2%`** | **`66.0%`** | `989 u/day`, @12% WACC, full `INR 80.0 L` cost |
| **Achieve positive 3-Yr NPV (OpEx savings only, ex-WC)** | **`29.9%`** | **`68.4%`** | `1,026 u/day`, zero working-capital credit |

*Takeaway:* Financially, the `INR 80.0 L` turnaround clears its 12% hurdle even if less than **one-third** of the assumed gains materialize (`29.9%` OpEx-only; `19.2%` including proportional working-capital release). Operationally, however, **deferring capacity expansion requires hitting at least `78.3%` of the assumed OEE gains** (`80.0%` OEE) — making execution discipline on SMED, TPM, and quality the deciding risk.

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

All related benefits — Availability, Performance, Quality, recurring OpEx savings (`INR 124.2 L/yr` at 100% assumed target), and working-capital release (`INR 230.8 L` at 100% assumed target; **75% realized** as `50%` in Year 1 + `25%` in Year 2) — are scaled linearly together from `0%` to `100%`. Year-0 cost stays fixed at the **full `INR 80.0 L`**. Source: [outputs/results/fin_sensitivity_table.csv](outputs/results/fin_sensitivity_table.csv) and Excel tab `Sensitivity_Capex_Tests`.

| Gain Share | Winding OEE | Good Units / Day | OpEx Saving (`INR L/yr`) | WC Realized 75% (`INR L`) | 3-Yr NPV incl. WC (`INR L`) | Payback (incl. WC) | 3-Yr NPV OpEx-Only (`INR L`) | Payback (ex-WC) |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **`0%`** | `61.69%` | `925.3` | `0.00` | `0.0` | `-80.00` | `> 3 yr` | `-80.00` | `> 3 yr` |
| **`25%`** | `67.26%` | `1,009.0` | `31.05` | `43.3` | `+24.07` | `1.63 yr` | `-13.19` | `2.86 yr` |
| **`50%`** | `73.09%` | `1,096.4` | `62.10` | `86.6` | `+128.15` | `0.78 yr` | `+53.63` | `1.57 yr` |
| **`75%`** | `79.17%` | `1,187.6` | `93.15` | `129.8` | `+232.22` | `0.52 yr` | `+120.44` | `1.14 yr` |
| **`100%`** | `85.52%` | `1,282.8` | `124.20` | `173.1` | `+336.29` | `0.39 yr` | `+187.26` | `0.89 yr` |

*Note:* All cash flows are **pre-tax, unlevered** at **12% WACC**. Year-1 OpEx realization is ramped at **`72%`**, Years 2–3 at **`100%`**.

---

## Is the `INR 4.5 Cr` Line Compared Fairly? (Assumptions Audit & 6 Stress Tests)

### Assumptions Previously Baked into Option C (`INR 450.0 L` New Line)
Auditing [src/08_financial_bridge_and_excel.py](src/08_financial_bridge_and_excel.py) showed that the original 3-year baseline comparison was **asymmetric against Option C**:
1. **Working-capital omission:** Credited `75%` of the `INR 230.8 L` WC release (`INR 173.1 L`) to Option B (`INR 80 L`), while giving **`INR 0`** to Option C.
2. **Zero residual value:** Charged `100%` of `INR 450 L` upfront in Year 0 with **`INR 0` salvage/residual value** after only 3 years of a typical ~10-year equipment life.
3. **Unbacked typed-in upside:** Added `1.18×` OpEx + `INR 38.0 L` (Year 2) and `1.25×` OpEx + `INR 52.0 L` (Year 3) with **no underlying demand-growth model**.
4. **Build-time lag:** Year 1 credited `25%` of OpEx savings to Option C (12-month build) vs. `72%` to Option B (16-week turnaround).
5. **Pre-tax unlevered basis:** Depreciation tax shields and extra ongoing maintenance on the new line are excluded consistently across Options A, B, and C.

### 6-Case Fair Comparison (Pre-Tax, 12% WACC, `INR Lakh`)
Source: [outputs/results/fin_capex_fairness_tests.csv](outputs/results/fin_capex_fairness_tests.csv).

| Case | Horizon | Option B (`INR 80 L`) NPV | Option C (`INR 4.5 Cr`) NPV | Spread (`B − C`) | What Changed |
| :--- | :---: | :---: | :---: | :---: | :--- |
| **C1. Original 3-yr** *(asymmetric)* | `3 yr` | `+336.3` | `-127.6` | `+463.9` | Original coded case (no WC/residual on C; includes `+38/+52 L` add-ons) |
| **C2. Equal WC & OpEx** | `3 yr` | `+336.3` | `-101.8` | `+438.1` | Removes arbitrary add-ons; gives C same 75% WC (delayed 1 yr for build) |
| **C3. +70% Y3 Residual on C** | `3 yr` | `+336.3` | **`+122.4`** | `+213.9` | Straight-line residual on C (`7/10 × 450 = INR 315 L`); B kept at `INR 0` |
| **C4. 5-yr Horizon (no resid.)** | `5 yr` | `+485.7` | `+47.6` | `+438.1` | Equal recurring OpEx & 75% WC over 5 years; no residual credit |
| **C5. 5-yr + 50% Residual on C** | `5 yr` | `+485.7` | **`+175.3`** | `+310.4` | 5-yr horizon + straight-line residual on C (`5/10 × 450 = INR 225 L`) |
| **C6. Orig. Upside + Eq. WC + 70% Res.** | `3 yr` | `+336.3` | **`+229.6`** | `+106.7` | Most favorable case for C (keeps `+38/+52 L` & `1.18×/1.25×` + WC + residual) |

**What the fair tests show:**
- Once WC release and residual life are treated fairly, **the `INR 4.5 Cr` line is *not* NPV-negative** (`+122.4 L` to `+229.6 L` in C3/C5/C6). Earlier negative NPV (`-127.6 L`) was largely an artifact of the 3-year cutoff.
- However, **Option B (`INR 80 L`) still projects a higher NPV in all 6 cases** (`+106.7 L` to `+463.9 L` spread). For Option C to tie Option B purely on cash flow, extra capacity would need to generate **`+INR 161.5 L/yr`** of incremental contribution margin in Years 2–5 (5-yr equal, no residual) or **`+INR 290.3 L/yr`** in Years 2–3 (3-yr equal WC). *Bottom line:* Sequence Option B first; trigger Option C if sustained demand grows past the ~`1,283 u/day` ceiling.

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
