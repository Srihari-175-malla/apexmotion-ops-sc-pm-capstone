# ApexMotion Appliances — Interview Defense Notes & 2-Minute Pitch

*Structured by target role. Every formula, trade-off, and exact metric reconciles to [outputs/results/master_kpis.json](../outputs/results/master_kpis.json).*

---

## 2-Minute Executive Pitch Script (Start Every Interview Here)

> "I built an end-to-end, strictly **Zero-OR** operational turnaround capstone for a fictional Indian light-engineering firm, **ApexMotion Appliances** — Pune Chakan plant, 15 SKUs, 30,000 units/month, 3 RDCs, 60 distributors. Management was ready to spend **INR 4.5 Crore** on a new winding line because Winding OEE was stuck at **61.7%**, outputting **925 units/day** against **1,200 units/day** demand, with **79.4% OTIF** and **32 days** of FG inventory.
>
> Instead of jumping to solvers or Capex, I diagnosed the full value chain using **SQL, Python statistics, closed-form engineering/SC/PM formulas, and live-formula Excel**. I found: **40-minute internal changeovers**, a statistically proven **Night-shift quality gap** (`6.09%` vs. `4.06%`, `p = 3.08e-11`, Night `Cpk = 0.67`), **2.78× Bullwhip amplification**, and **42.1% PTL rush freight** on cube-out trucks (`68.7%` cube util).
>
> Then I structured a **16-week, INR 80 Lakh Turnaround & ABC Racking Project** governed by **CPM/PERT, greedy crashing, float-based resource leveling, and Week-8 EVM**. Post-turnaround OEE lifts to **85.5%** (**1,283 units/day**), OTIF hits **95.7%**, C2C drops **40 → 18 days** (unlocking **INR 230.8 Lakh** in working capital), and recurring OpEx drops **INR 124.2 Lakh/year**. On a 3-year NPV at 12% WACC, the **INR 80 L project returns +INR 336.3 L (0.39 yr payback)** versus **-INR 127.6 L** for the premature INR 4.5 Cr line."

---

## 1. Industrial Engineer (IE) Defense

- **Takt Time:** $\text{Takt} = \frac{\text{Net Available Time}}{\text{Demand}} = \frac{2 \times 450 \times 60}{1{,}200} = 45.0\text{ sec/unit}$.
  - *Trade-off question:* "Why is S2 Winding's *effective* cycle time `58.4 s` even though its observed stopwatch time is ~30 s?" → Because `Standard Time` (~36 s ideal) gets diluted by OEE losses: $\text{Effective CT} = \frac{54{,}000}{925} = 58.4\text{ s/unit}$. You always compare **Effective CT**, not bare stopwatch time, against Takt.
- **Standard Time Formula:** $\text{ST} = \text{Observed} \times \text{Rating Factor} \times (1 + \text{PFD}\%)$. Sample adequacy checked at 95% confidence / ±5% precision: $n = \left(\frac{1.96 \cdot s}{0.05 \cdot \bar{x}}\right)^2$.
- **OEE & Six Big Losses:** $\text{OEE} = A \times P \times Q = 73.8\% \times 88.0\% \times 95.0\% = 61.7\%$. Post-project (`SMED 40→15m`, `TPM -62% bd`, `Poka-Yoke 5→1.5%`): $90.4\% \times 96.0\% \times 98.5\% = 85.5\%$.
- **Manual RPW Line Balancing (Helgeson-Birnie):** Rank every work element by $RPW_i = t_i + \sum_{j \in \text{descendants}(i)} t_j$, assign greedily respecting precedence and `Takt = 45.0 s`. Result: **`6 → 5` stations**, efficiency **`62.4% → 86.8%`**, Smoothness Index **`52.76 → 18.96`**.
  - *Why not MILP?* Because real shopfloors balance precedence with ergonomics, fixture access, and cross-training in Excel/manual boards in 20 minutes — RPW captures ~95% of the gain transparently.
- **SMED:** Internal-to-External conversion cut Winding changeover from **`40.0 min → 15.0 min` (`-62.5%`)** by externalizing 4 elements (kitting cart, recipe barcode pre-load, preset stops, 5S cleanup).
- **VSM & PCE:** $\text{PCE} = \frac{\text{VA Time}}{\text{Total Lead Time}}$. End-to-end NVA queue drops **`32.0 → 14.0 days` (`-56.2%`)**; PCE doubles (`0.0123% → 0.0261%`).

---

## 2. Operations Manager / Operations Analyst Defense

- **SPC Control Charts ($\bar{X}-R$ & $p$-chart):** Phase-I limits calibrated on Days 1–60 (pre-drift) with $n=5$ constants ($A_2=0.577, D_3=0, D_4=2.114, d_2=2.326$). Caught **`20` Rule-1 OOC points** on dynamic balance and **`28` p-chart spikes**.
  - *Key distinction:* Control limits (`UCL/LCL`, voice of the **process**) ≠ Spec limits (`LSL=3.0 / USL=10.0`, voice of the **customer**).
- **Process Capability ($C_p/C_{pk}$ vs. $P_p/P_{pk}$):** Within-subgroup $\hat{\sigma} = \bar{R}/d_2$ gives **`Cp = 1.23, Cpk = 1.14`**. Splitting shifts exposes the real culprit: **Day `Cpk = 1.43` (capable)** vs. **Night `Cpk = 0.67` (incapable)**!
- **Hypothesis Tests (`scipy.stats`):**
  - *Welch's t-test (unequal variance):* Night rejects `6.09%` vs. Day `4.06%`, `t = 7.156, p = 3.08e-11`.
  - *One-way ANOVA (4 Shift×Regime groups):* Breakdown minutes jumped to `62.9 min/shift` in Night drift vs. `38.7 min` Day baseline (`F = 35.925, p = 3.66e-18`).
  - *Chi-Square independence:* Failure-code mix vs. shift returned `χ² = 6.879, p = 0.230` — proving **Night shift fails for the *same* root-cause failure modes**, just more frequently (skill/supervision/PM gap, not a different machine defect!).
- **Kingman's Queueing Curve & Little's Law:** $W_q \approx \left(\frac{\rho}{1-\rho}\right)\left(\frac{c_a^2+c_s^2}{2}\right)t_s$. Cutting variability ($c_a: 0.85 \to 0.45$, $c_s: 0.95 \to 0.40$) slashes wait time at 90% utilization from **`4.39 → 0.98 min/unit` (`-77.7%`)** *without adding machines*. Little's Law ($\text{WIP} = \text{TH} \times \text{LT}$) drops WIP from **`29,612 → 16,800 units`**.
- **FMEA & Reliability:** Avg RPN across 12 modes drops **`198.9 → 40.8` (`-79.5%`)**. MTBF rises **`151 → 285 min`**, MTTR drops **`21.3 → 16 min`**.

---

## 3. Supply Chain Manager / Analyst Defense

- **9-Box ABC–XYZ Matrix:** Combines annual ACV (`A ≤ 70%`, `B 70–90%`, `C > 90%`) × demand CV (`X ≤ 0.22`, `Y 0.22–0.34`, `Z > 0.34`). Assigns policy per cell (e.g., `AX` = JIT/Kanban, `CZ` = Make-to-Order).
- **WAPE vs. MAPE Trap:** Portfolio **MAPE = `22.42%`** vs. **WAPE = `12.63%`**. Why? Low-volume SKU `AM-IO-05` had two dip months (POS=65 vs. FC=290), exploding its SKU MAPE to **`78.9%`** while its volume-weighted WAPE was **`49.2%`**. Always report **WAPE + Bias (`+2.21%`)** in S&OP!
- **Bullwhip Variance Ratio:** $\text{Var}(\text{Tier}) / \text{Var}(\text{POS})$ = **`1.00× → 1.07× (Dist) → 2.21× (RDC) → 2.78× (Plant)`**. Fix: share POS sell-through, replace quarterly batch promos with stable replenishment cadences, and shorten lead times.
- **2-Level MRP Explosion (`AM-BL-01`):** Closed-form gross-to-net offsetting over 12 weeks: Level 0 (`L4L, LT=1w`), Level 1 Stator (`MOQ 1,000, LT=2w`), Level 2 Copper Coil 2× (`FOQ 2,500, LT=1w`). Total releases: `12,720` FG, `10,070` stators, `17,500` coil sets.
- **Safety Stock (Demand + LT Variability):** $SS = z_{0.95}\sqrt{\overline{LT}\sigma_d^2 + \bar{d}^2\sigma_{LT}^2}$ across 15 SKUs totals `9,463 units` (`INR 175.8 L`).
- **Cash-to-Cash Cycle:** $C2C = DIO + DSO - DPO$. Drops **`40 d (32+46-38) → 18 d (18+42-42)`**; 14-day DIO cut alone unlocks **`INR 230.8 L`** in cash!

---

## 4. Logistics & Warehouse Manager Defense

- **OTIF Waterfall:** Strict multiplicative definition (`On-Time AND In-Full AND Damage-Free`). Baseline **`79.4%`** (`OT 87.2%`, `IF 95.1%`, `DF 97.2%`) → **`95.7%`** via Fixed FTL (`+10.0 pts`), Winding OEE (`+4.2 pts`), and Packaging Poka-Yoke (`+2.1 pts`).
- **Cube-Out vs. Weigh-Out:** A 32-ft MXL holds **`175 cases` by cube** (`42 cbm / 0.24 cbm`) vs. **`418 cases` by weight** (`9,000 kg / 21.5 kg`). Appliances are **cube-bound**, which is why avg weight util is `43.6%` even when trucks are full!
- **FTL vs. PTL Break-Even:** $\text{BE} = \frac{\text{FTL Fixed Cost}}{\text{PTL Rate/Case}} = \frac{34{,}428}{269.0} = \mathbf{128\text{ cases}}$ (~73% of truck cube). Below 128 cases, consolidate onto the Mon–Sat **fixed FTL calendar** instead of booking rush PTL.
- **Inbound Milk-Run:** 5 Pune-belt suppliers (12–48 km) consolidated into 1 daily 85 km loop cuts trips by **`80%`** and annual inbound freight from **`INR 41.58 L → INR 12.72 L` (`INR 28.86 L/yr` saved, `-69.4%`)**.
- **ABC Warehouse Slotting:** Moving Class-A SKUs to Golden-Zone bays cuts daily round-trip travel **`25.6 → 14.9 km/day` (`-41.8%`)** and weighted dock-to-stock **`4.07 → 2.32 hr` (`-42.9%`)**.

---

## 5. Project Planning Manager (PMO) Defense

- **Pure-Python DAG CPM:** Kahn's topological sort + Forward Pass (`ES, EF`) + Backward Pass (`LS, LF`) + Float (`TF = LS - ES`, `FF = min(ES_succ) - EF`). Deterministic CP = **`16.0 weeks`** across 9 critical tasks (`T01→T02→T04→T05→T06→T07→T15→T16→T18`).
- **PERT Probability:** $t_e = (a + 4m + b)/6$, $\sigma^2 = ((b - a)/6)^2$. CP sums to **`16.55 weeks`**, `σ = 0.576 wk`. Via `scipy.stats.norm.cdf`: **`P(≤16 wk) = 17.0%`** vs. **`P(≤17 wk) = 78.3%`** — explaining *quantitatively* why a 16-week promise without crashing or contingency is risky!
- **Greedy Analytical Crashing:** Recompute CPM every step, crash the cheapest critical task (`T15` @ `INR 1.2 L/wk`, `T16` @ `INR 1.4 L/wk`). Compresses **`16.0 → 14.0 weeks`** for **`+INR 2.6 L`** total.
- **Float-Based Resource Leveling:** Keeps all `TF=0` tasks locked, slides non-critical tasks inside `[ES, LS]` to flatten peaks. Peak crew drops **`11 → 9` technicians (`-18.2%`)** and variance drops **`9.21 → 4.03`** with **zero schedule slip**.
- **Week-8 EVM Reconciliation:**
  - `BAC = INR 80.00 L`, `PV = INR 61.55 L`, `EV = INR 54.91 L`, `AC = INR 57.85 L`
  - `SV = EV - PV = -6.64 L`, `CV = EV - AC = -2.94 L`
  - `SPI = EV / PV = 0.8921`, `CPI = EV / AC = 0.9492`
  - `EAC = BAC / CPI = INR 84.28 L`, `ETC = EAC - AC = INR 26.43 L`, `VAC = BAC - EAC = -4.28 L`
  - `TCPI = (BAC - EV) / (BAC - AC) = 1.1327` (meaning the team must perform at `113.3%` cost efficiency on remaining work to finish at original `80.0 L` — realistically signaling management should approve tapping contingency while eliminating non-critical scope creep).
