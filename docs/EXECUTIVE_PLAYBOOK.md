# ApexMotion Appliances — Executive Turnaround Playbook (2-Page Brief)

**Document Owner:** Operations Turnaround & PMO Steering Committee  
**Scope:** Pune (Chakan) Plant · 3 RDCs (Bengaluru, Hyderabad, Ahmedabad) · 60 Distributors  
**Capital Request:** `INR 80.0 Lakh` (16-Week Turnaround & ABC Racking) vs. Defer `INR 4.5 Cr` New Line  

---

## 1. Situation & Burning Platform

ApexMotion operates at `30,000 units/month` (`1,200 units/day`, `45.0 sec` Takt) across 15 SKUs in 3 motor platforms. Operational instability at the **Stator Winding & Varnishing (S2)** bottleneck suppresses good output to **`925 units/day`**, driving chronic overtime (`514 hr/month`), rush PTL freight (`42.1%` of shipments), bloated FG inventory (`32 days` DOI), and **`79.4%` OTIF** — risking key distributor accounts ahead of peak summer demand.

| Baseline Crisis Indicator | Current Value | Target | Financial / Customer Exposure |
| :--- | :---: | :---: | :--- |
| Winding OEE (A × P × Q) | `61.7%` | `85.5%` | `-275 units/day` capacity deficit |
| Dynamic Balance `Cpk` (Overall / Night) | `1.14` / `0.67` | `≥ 1.33` | `1.56%` OOS; `6.09%` Night reject rate |
| Network OTIF | `79.4%` | `95.7%` | `12.8%` late, `4.9%` short-ship, `2.8%` damage |
| Outbound Cube Utilization | `68.7%` (Cube-Out) | `89.0%` | `INR 9.6 L/yr` rush surcharge; high PTL rate |
| Cash-to-Cash Cycle | `40 days` | `18 days` | `INR 230.8 L` cash trapped in excess FG DOI |

---

## 2. Multi-Function Root-Cause Diagnostics

1. **Industrial Engineering:** S2 effective cycle time is **`58.4 sec/unit`** (vs. `45.0 sec` Takt), driven by `40.1 min` internal changeovers, `47.0 min/shift` breakdowns, `30.9 min/shift` minor stops, `12.0%` speed loss, and `5.0%` rejects. Functional line layout produces **`62.4%`** balance efficiency across 6 stations; manual **RPW re-balancing** lifts efficiency to **`86.8%`** in **5 stations**.
2. **Operations Analysis:** **Welch t-test** proves Night-shift rejects (`6.09%`) exceed Day (`4.06%`) significantly (`p = 3.08e-11`). **One-way ANOVA** confirms breakdown escalation in the Night-shift drift regime (`62.9 min/shift` in Days 61–90 vs. `38.7 min` Day baseline, `p = 3.66e-18`). Xbar control charting catches **`20` Rule-1 OOC signals**. FMEA identifies `FM-01` (wire break, RPN `336`), `FM-03` (unbalance, RPN `288`), and `FM-02` (Hi-Pot void, RPN `270`).
3. **Supply Chain:** Portfolio **WAPE is `12.63%`** (vs. distorted **MAPE `22.42%`** skewed by `AM-IO-05` at `78.9%` MAPE). **Bullwhip variance ratio** escalates `1.00× (POS) → 1.07× (Dist) → 2.21× (RDC) → 2.78× (Plant)`. Safety stock across 15 SKUs totals `9,463 units` (`INR 175.8 L`).
4. **Logistics & Warehouse:** Random slotting forces **`25.6 km/day`** pick travel and **`4.07 hr`** dock-to-stock. Light/bulky appliances **cube out at `175 cases`** (weigh-out is `418 cases`). **PTL vs. FTL break-even is `128 cases` (`INR 34,428`)**. Consolidating 5 Pune vendors into 1 daily milk-run loop saves **`INR 28.86 L/yr` (`-69.4%`)**.

---

## 3. Recommended Action Plan: `INR 80.0 L` 16-Week Turnaround

**Why NOT spend `INR 4.5 Cr` now?** The 3-year NPV (@12% WACC) of the new line is **`INR -127.6 L`**, whereas the `INR 80.0 L` turnaround yields **`INR +336.3 L` NPV**, **`0.39 yr` payback**, **`INR 124.2 L/yr` recurring OpEx savings** (`INR 34.5/unit` CTS reduction), and **`INR 230.8 L`** working capital release.

- **Critical Path (9 tasks, `16.0 wk` deterministic):** `T01 → T02 → T04 → T05 → T06 → T07 → T15 → T16 → T18`.
- **PERT Risk Posture:** `t_e = 16.55 wk` (`σ = 0.576 wk`), so unbuffered `P(finish ≤ 16 wk)` is only **`17.0%`** (`78.3%` by Week 17). Triggering greedy crashing (`T15` + `T16`, **`+INR 2.6 L`**) compresses baseline duration to **`14.0 wk`** to protect summer peak.
- **Resource Leveling:** Float-based heuristic shifts non-critical tasks within Total Float (zero slip), cutting peak crew load from **`11` → `9` technicians** (variance `9.21 → 4.03`).
- **Week-8 EVM Recovery Plan:** Current snapshot shows **`SPI = 0.892`**, **`CPI = 0.949`**, **`EAC = INR 84.28 L`**, **`VAC = INR -4.28 L`**, **`TCPI = 1.133`**. **Corrective action:** Crash `T15` (`INR 1.2 L`) using weekend window, dual-source racking steel (`RSK-01`), and enforce zero-cost local sensor substitutes (`RSK-07`) to pull EAC back inside contingency (`INR 84.0 L` cap).

---

## 4. SQDCM Tier-1 / Tier-2 Daily Management Board

| Pillar | Daily Shopfloor / Network KPI | Tier-1 (Shift, 15 min) | Tier-2 (Plant, Daily 9:00 AM) | Escalation Trigger |
| :--- | :--- | :--- | :--- | :--- |
| **S — Safety** | Near-miss / Lock-out Tag-out compliance | Operator check | Maint Lead + EHS | Any incident / panel trip >85% amps |
| **Q — Quality** | Hi-Pot / Winding reject %, Balance `X̄` | First-piece + barcode scan | Quality Lead | Reject > `3.0%` or any Xbar OOC point |
| **D — Delivery** | Hourly output vs. `80 u/hr`, Dispatch OTIF | Hour-by-hour board | Ops Mgr + Logistics Mgr | Output < `72 u/hr` or missed FTL cutoff |
| **C — Cost** | Changeover min, Overtime hr, PTL rush trips | Changeover timer log | Finance + SC Mgr | Changeover > `18 min` or any rush PTL |
| **M — Morale** | Cross-skill matrix, Night-shift Gemba actions | Shift huddle voice | Plant Head | Unresolved operator blocker > `48 hr` |

---

## 5. RACI Matrix

*(R = Responsible, A = Accountable, C = Consulted, I = Informed)*

| Workstream / Deliverable | IE | Ops | SC | Logistics | PMO | Finance |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| SMED Tooling & RPW Line Re-Balancing (`T02, T04–T06, T15`) | **R** | **A** | I | I | C | C |
| TPM, Night-Shift SPC & Poka-Yoke Sustainment (`T07–T10`) | C | **A/R** | I | I | C | I |
| Vendor Dual-Sourcing, MRP & Safety Stock Reset (`T03, T12`) | I | C | **A/R** | C | C | C |
| ABC Racking, Milk-Run & Fixed FTL Calendar (`T11, T13, T14, T17`) | C | I | C | **A/R** | C | I |
| CPM/PERT Tracking, EVM Governance & Change Control (`T01, T18`) | C | C | C | C | **A/R** | C |
| Capex Stage-Gate, `INR 80 L` Budget & WC Tracking | I | I | C | I | C | **A/R** |

---

## 6. Change Control & 30-60-90 Day Rollout

- **Change Control Protocol:** Any scope/cost change `> INR 1.5 L` or critical-path impact `> 2 days` requires a formal CR logged by PMO, NPV/schedule impact check by Finance, and Steering Committee sign-off within 48 hours. Reserve **`5%` (`INR 4.0 L`)** management contingency outside the `INR 80.0 L` baseline (covering Week-8 EAC projection of `INR 84.28 L`).
- **Days 1–30 (Stabilize & Baseline):** Launch Tier-1/2 SQDCM huddles, deploy Night-shift supervisor coaching + visual SOPs, lock `RSK-01` backup racking vendor, complete `T01–T04` design & barcode interlock prep, freeze ad-hoc PTL dispatch approvals (Ops + Logistics Director sign-off required).
- **Days 31–60 (Execute & Retrofit):** Weekend SMED mandrel/clamp installation (`T06`), vacuum varnish degassing retrofit (`T09`), Zone-A ABC racking relocation with 3-day floor safety buffer (`T13`), go live on daily Pune milk-run loop (5 suppliers), and trigger Wk-8 EVM corrective recovery.
- **Days 61–90 (Sustain & Scale):** Run manual RPW 5-station balance trial (`T15`), execute `1,200 u/day` full-rate stress test (`T16`), activate fixed Mon–Sat FTL dispatch calendar (`T17`), lock WAPE-based S&OP cadence using POS sell-through, and conduct 90-day post-implementation ROI gate review before evaluating future growth Capex.
