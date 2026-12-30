# ApexMotion Appliances — Interview Defense Notes & 2-Minute Pitch

*Every number reconciles to [outputs/results/master_kpis.json](../outputs/results/master_kpis.json). Be explicit that data is **simulated (`seed=42`)**, the **night-shift effect is injected**, and all "after" numbers are **`assumed target`** inputs.*

---

## 2-Minute Executive Pitch Script

> "I built an end-to-end operations turnaround and capex case study for a fictional Indian fan manufacturer, **ApexMotion Appliances** — simulated data calibrated to Pune-Chakan benchmarks (`30,000 units/month`, `1,200/day`, `45.0 s` Takt). The **Stator Winding bottleneck** ran at **`61.7%` OEE (`925 u/day`)**, and management was considering an **`INR 4.5 Cr`** new line.
>
> Instead of assuming the turnaround hits 100% of its targets, I ran **sensitivity and break-even analysis** holding the full **`INR 80 L`** cost fixed: you need **`78.3%` of the assumed OEE gains (`80.0%` OEE)** to reach `1,200 u/day` — at `75%` you're still 12 units/day short — whereas positive 3-year NPV at 12% WACC requires only **`19.2%`** including working-capital release, or **`29.9%`** from recurring OpEx alone.
>
> I also audited the **`INR 4.5 Cr` new line** for fairness: the naive 3-year comparison gave it zero working-capital credit and zero residual value despite a 10-year life. Once tested fairly across 6 cases, the new line actually turns NPV-positive (`+INR 122 L` to `+INR 230 L`), though the `INR 80 L` turnaround still projects a higher NPV in every case — meaning you sequence `INR 80 L` first and gate the new line on demand growing past `1,283 u/day`."

---

## 1. Core Story: Winding Bottleneck & Capex Fairness

- **Takt & Effective CT:** $\text{Takt} = \frac{54{,}000}{1{,}200} = 45.0\text{ s/u}$. Winding baseline effective CT $= \frac{54{,}000}{925} = 58.4\text{ s/u}$.
- **OEE Decomposition:** Baseline `73.8% × 88.0% × 95.0% = 61.7%`. **`Assumed target`** (`15m` CO, `18m` BD, `10m` MS, `4%` speed loss, `1.5%` rejects) projects `90.4% × 96.0% × 98.5% = 85.5%` (`1,283 u/day`).
- **RPW Line Balancing (Helgeson-Birnie):** Computed from modeled precedence elements: `6 → 5` stations, efficiency `62.4% → 86.8%`, Smoothness Index `52.76 → 18.96`.
- **Sensitivity Scaling (`0%, 25%, 50%, 75%, 100%`):** Linearly interpolates A, P, Q, recurring OpEx (`INR 124.2 L/yr` at 100%), and WC release (`INR 230.8 L` at 100%, `75%` realized Y1/Y2), holding **`INR 80.0 L` fixed**.
  - **Headline Break-Evens:** `78.3%` for `1,200 u/day` (`80.0%` OEE); `19.2%` for `NPV > 0` (incl. 75% WC); `29.9%` for `NPV > 0` (OpEx-only, ex-WC).
- **Why test Option C fairly?** Because charging 100% of `INR 450 L` over 3 years with `0` residual and `0` WC credit artificially hurts capital-intensive assets. Fair tests:
  - C1 Original asymmetric: `B +336.3 L` vs. `C -127.6 L`
  - C2 Equal WC/OpEx (3-yr, no `+38/+52 L` add-ons): `B +336.3 L` vs. `C -101.8 L`
  - C3 +70% Y3 residual (`INR 315 L`): `B +336.3 L` vs. `C +122.4 L`
  - C4 5-yr equal (no residual): `B +485.7 L` vs. `C +47.6 L` (needs `+INR 161.5 L/yr` extra Y2–Y5 margin for C to tie B)
  - C5 5-yr + 50% residual (`INR 225 L`): `B +485.7 L` vs. `C +175.3 L`
  - C6 Original upside + eq. WC + 70% residual: `B +336.3 L` vs. `C +229.6 L`

---

## 2. Additional Analyses (Say Upfront: Simulated Data & Assumed Targets)

- **Ops Analysis (`04_ops_analysis_and_manager.py`):**
  - *Honest caveat:* Night-shift penalty and Day-61 drift are **built into `01_generate_data.py`** to demonstrate SPC/ANOVA detection.
  - SPC $\bar{X}-R$ (`20` Rule-1 OOC), $C_{pk} = 1.14$ (Day `1.43`, Night `0.67`). Welch t-test (`p = 3.08e-11`), ANOVA (`p = 3.66e-18`), Chi-Square (`p = 0.230` — same failure codes, higher frequency).
  - FMEA avg RPN `198.9 → 40.8` *(assumed target)*. Kingman wait @90% `4.39 → 0.98 min` *(assumed target `ca/cs`)*. MTBF `151 → 285 min` / MTTR `21.3 → 16 min` *(assumed target)*.
- **Supply Chain (`05_supply_chain_and_mrp.py`):**
  - 9-box ABC-XYZ; WAPE `12.63%` vs. MAPE `22.42%` (`AM-IO-05` `78.9%` MAPE trap); Bullwhip `2.78×`; 2-level MRP (`AM-BL-01`, 12 wks); Safety Stock (`9,463 u`, `INR 175.8 L`); C2C `40 d → 18 d` *(assumed target; projects `INR 230.8 L` WC release)*.
- **Logistics (`06_logistics_and_warehouse.py`):**
  - OTIF `79.4% → 95.7%` *(assumed target recovery shares)*; cube-out at `175` cases (weigh-out `418`); PTL break-even `128` cases (`INR 34,428`); ABC slotting `25.6 → 14.9 km/day` *(assumed target)*; Pune milk-run projects `INR 28.86 L/yr` savings *(assumed loop cost)*.
- **Project PMO (`07_project_planning_pmo.py`):**
  - 18-task DAG CPM (`16.0 wk`), PERT `16.55 wk` (`σ = 0.576`, `P(≤16w) = 17.0%`), greedy crashing (`16 → 14 wk`, `+INR 2.6 L`), float-based leveling (`11 → 9` tech), Week-8 EVM (`BAC 80.0 L`, `PV 61.55 L`, `EV 54.91 L`, `AC 57.85 L`, `SPI 0.892`, `CPI 0.949`, `EAC 84.28 L`, `VAC -4.28 L`, `TCPI 1.133`).
