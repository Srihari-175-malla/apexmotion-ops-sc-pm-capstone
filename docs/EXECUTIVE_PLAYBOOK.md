# ApexMotion Appliances — Executive Turnaround Playbook (2-Page Brief)

**Document Owner:** Operations Turnaround & PMO Steering Committee  
**Scope:** Pune (Chakan) Plant · 3 RDCs (Bengaluru, Hyderabad, Ahmedabad) · 60 Distributors  
**Capital Decision:** `INR 80.0 Lakh` (16-Week Turnaround) vs. `INR 4.5 Cr` (`INR 450.0 L`) New Line  
**Data Caveat:** All data is **simulated** (`seed=42`). Night-shift quality/downtime variance and the Day-61 drift were **built into `src/01_generate_data.py`**. All "after" / post-project metrics are **`assumed target`** planning inputs, not observed results.

---

## 1. Situation & Headline Break-Even Findings

ApexMotion targets `30,000 units/month` (`1,200 units/day`, `45.0 sec` Takt) across 15 SKUs. At the simulated **Stator Winding & Varnishing (S2)** bottleneck, good output sits at **`925 units/day`** (`61.7%` OEE), below demand.

Before approving `INR 80.0 L` or `INR 4.5 Cr`, we test **what share of the assumed gains must actually materialize** (keeping the **full `INR 80.0 L` cost fixed** and scaling A, P, Q, OpEx, and WC release consistently):

| Break-Even Check | Minimum Share of Assumed Gains | Winding OEE | Note |
| :--- | :---: | :---: | :--- |
| **Hit `1,200 good units/day`** | **`78.3%`** | **`80.0%`** | `75%` (`1,187.6 u/d`) still falls `12 u/d` short |
| **Positive 3-Yr NPV (incl. 75% WC)** | **`19.2%`** | **`66.0%`** | Pre-tax @12% WACC, full `INR 80.0 L` cost |
| **Positive 3-Yr NPV (OpEx only, ex-WC)** | **`29.9%`** | **`68.4%`** | Zero one-time working-capital credit |

### Sensitivity Table (`INR 80.0 L` Fixed Year-0 Cost, 12% WACC)
| Gain Share | OEE | Good u/day | OpEx L/yr | WC Realized (75%) | NPV incl. WC | Payback | NPV ex-WC | Payback ex-WC |
| :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `0%` | `61.69%` | `925.3` | `0.00` | `0.0` | `-80.00 L` | `> 3 yr` | `-80.00 L` | `> 3 yr` |
| `25%` | `67.26%` | `1,009.0` | `31.05` | `43.3` | `+24.07 L` | `1.63 yr` | `-13.19 L` | `2.86 yr` |
| `50%` | `73.09%` | `1,096.4` | `62.10` | `86.6` | `+128.15 L` | `0.78 yr` | `+53.63 L` | `1.57 yr` |
| `75%` | `79.17%` | `1,187.6` | `93.15` | `129.8` | `+232.22 L` | `0.52 yr` | `+120.44 L` | `1.14 yr` |
| `100%` | `85.52%` | `1,282.8` | `124.20` | `173.1` | `+336.29 L` | `0.39 yr` | `+187.26 L` | `0.89 yr` |

---

## 2. Core Diagnostics & Fair Capex Comparison

1. **Industrial Engineering (Winding Bottleneck):** S2 effective cycle time is **`58.4 s/unit`** (vs. `45.0 s` Takt). Typed **`assumed target`** inputs: SMED `40.0 → 15.0 min`, breakdowns `47.0 → 18.0 min/shift`, minor stops `30.9 → 10.0 min/shift`, speed loss `12% → 4%`, rejects `5% → 1.5%` → projects `85.5%` OEE / `1,283 u/day`. Manual **RPW re-balancing** models **`6 → 5` stations** (`62.4% → 86.8%` efficiency).
2. **Additional Simulated Diagnostics (Secondary):** Ops SPC/ANOVA shows Night rejects `6.09%` vs. Day `4.06%` (`p = 3.08e-11`, **built into generator**). FMEA avg RPN `198.9 → 40.8` *(assumed target)*. SC projects C2C `40 → 18 d` *(assumed target; `INR 230.8 L` WC release at 100%)*. Logistics projects OTIF `79.4% → 95.7%` and cube util `68.7% → 89%` *(assumed targets)*; cube-out at `175` cases, PTL break-even `128` cases.
3. **Fair Test of `INR 4.5 Cr` Line (Option C):** The original 3-yr comparison (`B: +336.3 L` vs. `C: -127.6 L`) excluded WC release from C, gave C zero residual value, and included unbacked `+38/+52 L` add-ons. Under fair tests:
   - **Equal WC & OpEx (3-yr, no add-ons):** `B +336.3 L` vs. `C -101.8 L`.
   - **Equal WC + 70% Y3 Residual (`INR 315 L`, 10-yr life):** `B +336.3 L` vs. **`C +122.4 L`**.
   - **5-yr Equal (no residual / 50% residual):** `B +485.7 L` vs. `C +47.6 L` / **`C +175.3 L`**.
   - **Orig. Upside + Eq. WC + 70% Residual:** `B +336.3 L` vs. **`C +229.6 L`**.
   - Option C needs **`+INR 161.5 L/yr`** extra margin in Y2–Y5 (5-yr equal, no residual) to tie Option B. **Recommendation:** Execute Option B first; gate Option C on real post-turnaround demand exceeding ~`1,283 u/day`.

---

## 3. 16-Week Execution & Week-8 EVM Snapshot

- **Critical Path (`16.0 wk` deterministic, 9 tasks):** `T01 → T02 → T04 → T05 → T06 → T07 → T15 → T16 → T18`.
- **PERT Risk Posture:** `t_e = 16.55 wk` (`σ = 0.576 wk`), `P(≤16 wk) = 17.0%`, `P(≤17 wk) = 78.3%`. Crashing `T15` + `T16` (`+INR 2.6 L`) compresses deterministic schedule to **`14.0 wk`**.
- **Resource Leveling:** Float-based heuristic lowers peak load **`11 → 9` technicians** (zero slip).
- **Week-8 EVM (`BAC = INR 80.0 L`):** `PV 61.55 L`, `EV 54.91 L`, `AC 57.85 L`, **`SPI 0.892`**, **`CPI 0.949`**, **`EAC INR 84.28 L`**, **`VAC -4.28 L`**, **`TCPI 1.133`**. Hold `5%` (`INR 4.0 L`) contingency outside baseline and crash `T15` if critical path slips >2 days.

---

## 4. SQDCM Tier-1 / Tier-2 Board & RACI

| Pillar | Daily Shopfloor / Network KPI | Tier-1 (Shift, 15 min) | Tier-2 (Daily 9 AM) | Escalation Trigger |
| :--- | :--- | :--- | :--- | :--- |
| **S — Safety** | Near-miss / LOTO compliance | Operator check | Maint Lead + EHS | Any incident / panel trip >85% amps |
| **Q — Quality** | Hi-Pot reject %, Balance `X̄` | First-piece + barcode scan | Quality Lead | Reject > `3.0%` or any Xbar OOC point |
| **D — Delivery** | Hourly output vs. `80 u/hr`, OTIF | Hour-by-hour board | Ops Mgr + Logistics Mgr | Output < `72 u/hr` or missed FTL cutoff |
| **C — Cost** | Changeover min, OT hr, PTL rush | Changeover timer log | Finance + SC Mgr | Changeover > `18 min` or rush PTL |
| **M — Morale** | Cross-skill matrix, Night Gemba | Shift huddle voice | Plant Head | Unresolved blocker > `48 hr` |

| Workstream / Deliverable | IE | Ops | SC | Logistics | PMO | Finance |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| SMED Tooling & RPW Line Re-Balancing (`T02, T04–T06, T15`) | **R** | **A** | I | I | C | C |
| TPM, Night-Shift SPC & Poka-Yoke (`T07–T10`) | C | **A/R** | I | I | C | I |
| Vendor Dual-Sourcing & MRP Reset (`T03, T12`) | I | C | **A/R** | C | C | C |
| ABC Racking, Milk-Run & FTL Calendar (`T11, T13, T14, T17`) | C | I | C | **A/R** | C | I |
| CPM/PERT, EVM & Change Control (`T01, T18`) | C | C | C | C | **A/R** | C |
| Capex Stage-Gate, `INR 80 L` Budget & WC Tracking | I | I | C | I | C | **A/R** |

---

## 5. Change Control & 30-60-90 Day Gate Plan

- **Change Control:** Changes `> INR 1.5 L` or `> 2 days` on CP require a formal CR, Finance NPV/sensitivity check, and Steering Committee sign-off within 48 hr.
- **Days 1–30:** Launch SQDCM huddles, coach Night-shift crew, lock backup racking vendor (`RSK-01`), complete `T01–T04` design & barcode prep.
- **Days 31–60:** Weekend SMED install (`T06`), degassing retrofit (`T09`), Zone-A racking (`T13`), daily Pune milk-run, track actual vs. **`78.3%` OEE gain gate**.
- **Days 61–90:** 5-station RPW trial (`T15`), `1,200 u/day` stress test (`T16`), fixed Mon–Sat FTL calendar (`T17`), and 90-day post-implementation audit against *actual* (not assumed) OEE, OpEx, and DIO before revisiting Option C (`INR 4.5 Cr`).
