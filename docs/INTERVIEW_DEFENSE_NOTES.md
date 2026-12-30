# ApexMotion Appliances — Interview Defense Notes & 2-Minute Pitch

*Every number reconciles to [outputs/results/master_kpis.json](../outputs/results/master_kpis.json). Be explicit that data is **simulated (`seed=42`)**, the **night-shift effect is injected**, and all "after" numbers are **`assumed target`** inputs.*

---

## 2-Minute Executive Pitch Script

> "I built an end-to-end operations turnaround and capex case study for a fictional Indian fan manufacturer, **ApexMotion Appliances** — simulated data calibrated to Pune-Chakan benchmarks (`30,000 units/month`, `1,200/day`, `45.0 s` Takt). The **Stator Winding bottleneck** ran at **`61.7%` OEE (`925 u/day`)**, and management was considering an **`INR 4.5 Cr`** new line.
>
> Instead of treating the `INR 80 L` NPV as a pure winding gain, I explicitly split the **`INR 124.20 L/yr`** savings: **`67.8%` (`INR 84.24 L/yr`)** comes from **freight, milk-run, claims & reverse logistics**, and **`32.2%` (`INR 39.96 L/yr`)** is **winding-only OT, scrap & rework**. The **whole turnaround programme** clears 12% NPV at **`19.2%`** of assumed gains (incl. 75% WC) or **`29.9%`** (OpEx-only), while **winding-only (no logistics, no WC, full `INR 80 L` cost)** only makes **`+INR 5.99 L` 3-year NPV (`2.28 yr` PB)** and needs **`93.0%`** of assumed gains to break even (`59.7%` over 5 years). Operationally, hitting `1,200 u/day` requires **`78.3%`** (`80.0%` OEE).
>
> I also tested the **`INR 4.5 Cr` new line** both **with** the same `INR 84.24 L/yr` logistics/claims savings (`C1–C6`: `+INR 122 L` to `+INR 230 L` once residual life & WC are credited) and **without** them (`C7–C12`: **negative in every single case**, `-INR 23.5 L` to `-INR 380.8 L`). So the honest recommendation is to execute the **whole turnaround programme** first — tracking logistics and winding execution separately — and gate `INR 4.5 Cr` on sustained demand past `1,283 u/day`."

---

## 1. Core Story: Winding Bottleneck & Capex Fairness

- **Takt & Effective CT:** $\text{Takt} = \frac{54{,}000}{1{,}200} = 45.0\text{ s/u}$. Winding baseline effective CT $= \frac{54{,}000}{925} = 58.4\text{ s/u}$.
- **OEE Decomposition:** Baseline `73.8% × 88.0% × 95.0% = 61.7%`. **`Assumed target`** (`15m` CO, `18m` BD, `10m` MS, `4%` speed loss, `1.5%` rejects) projects `90.4% × 96.0% × 98.5% = 85.5%` (`1,283 u/day`).
- **RPW Line Balancing (Helgeson-Birnie):** Computed from modeled precedence elements: `6 → 5` stations, efficiency `62.4% → 86.8%`, Smoothness Index `52.76 → 18.96`.
- **Sensitivity Scaling (`0%, 25%, 50%, 75%, 100%`):** Linearly interpolates A, P, Q, whole-programme OpEx (`INR 124.20 L/yr`), winding-only OpEx (`INR 39.96 L/yr`), and WC release (`INR 230.8 L`, `75%` realized), holding **`INR 80.0 L` fixed**.
  - **Headline Break-Evens:** `78.3%` for `1,200 u/day` (`80.0%` OEE); `19.2%` whole-programme incl. WC; `29.9%` whole-programme OpEx-only; **`93.0%` winding-only 3-yr (no WC)** (`+INR 5.99 L` NPV at 100%, `2.28 yr` PB; `59.7%` over 5 yrs).
- **Option C (`INR 4.5 Cr`) incl. vs. excl. logistics savings:**
  - `C1–C6` **credit Option C with the SAME `INR 84.24 L/yr` logistics/claims savings** (`C1` `-127.6 L`, `C2` `-101.8 L`, `C3` `+122.4 L`, `C4` `+47.6 L`, `C5` `+175.3 L`, `C6` `+229.6 L`).
  - `C7–C12` **exclude logistics/claims** (winding-only OpEx `39.96 L/yr`): **every case is negative** (`C7` `-380.8 L`, `C8` `-300.6 L`, `C9` `-247.7 L`, `C10` `-156.6 L`, `C11` `-23.5 L`, `C12` `-205.0 L`).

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
