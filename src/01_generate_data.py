"""
01_generate_data.py
-------------------
Deterministic seeded data generator (seed=42) for ApexMotion Appliances.
All figures are simulated and calibrated to Indian light-engineering benchmarks
(Pune Chakan plant, 3 RDCs: Bengaluru, Hyderabad, Ahmedabad, 60 distributors).

Strict Zero-OR: uses only numpy, pandas, and Python stdlib.
"""

from __future__ import annotations

import math
from pathlib import Path
from datetime import date, timedelta
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SEED = 42


def generate_time_study_and_layout(rng: np.random.Generator) -> pd.DataFrame:
    """12 stopwatch cycles x 6 stations + rating factor, PFD, and From-To flow metadata."""
    stations = [
        # (id, name, base_obs_sec, rating_factor, pfd_pct, ideal_ct_sec,
        #  to_station, trips_per_day, dist_before_m, dist_after_m)
        ("S1", "Stamping & Core", 25.0, 1.05, 15.0, 30.0, "S2", 24, 18.0, 10.0),
        ("S2", "Stator Winding & Varnishing", 30.0, 1.05, 14.3, 36.0, "S3", 24, 28.0, 12.0),
        ("S3", "Rotor & Shaft Assembly", 28.5, 1.02, 15.0, 33.4, "S4", 24, 22.0, 11.0),
        ("S4", "Final Motor Assembly", 31.8, 1.04, 15.0, 38.0, "S5", 24, 20.0, 10.0),
        ("S5", "Balance & Hi-Pot Test", 26.2, 1.02, 15.0, 30.7, "S6", 24, 26.0, 12.0),
        ("S6", "Packaging & Palletizing", 22.0, 1.03, 15.0, 26.1, "FG_Dock", 20, 34.0, 14.0),
    ]
    rows = []
    for s_id, s_name, base_obs, rf, pfd, ideal_ct, to_st, trips, d_bef, d_aft in stations:
        # Calibrate observed times so mean * rf * (1 + pfd/100) lands cleanly on realistic ST
        cycles = rng.normal(loc=base_obs, scale=base_obs * 0.045, size=12)
        cycles = np.round(np.clip(cycles, base_obs * 0.88, base_obs * 1.14), 2)
        for c_idx, obs_sec in enumerate(cycles, start=1):
            # Vary rating factor slightly per cycle for realism
            cyc_rf = round(float(np.clip(rf + rng.normal(0, 0.015), 0.95, 1.12)), 2)
            rows.append(
                {
                    "station_id": s_id,
                    "station_name": s_name,
                    "cycle_no": c_idx,
                    "observed_time_sec": float(obs_sec),
                    "rating_factor": cyc_rf,
                    "pfd_allowance_pct": pfd,
                    "design_ideal_ct_sec": ideal_ct,
                    "from_station": s_id,
                    "to_station": to_st,
                    "trips_per_day": trips,
                    "distance_before_m": d_bef,
                    "distance_after_m": d_aft,
                }
            )
    return pd.DataFrame(rows)


def generate_production_logs_90d(rng: np.random.Generator) -> pd.DataFrame:
    """
    90 operating days x 2 shifts = 180 shift records at the bottleneck (S2 Winding).
    Calibrated to Crisis Baseline:
      - Net shift time = 450 min (7.5 hr); Ideal cycle time = 36.0 sec/unit (750 units/shift theoretical)
      - Changeovers ~40 min each (~1.8/shift -> ~72 min/shift total)
      - Breakdowns ~10% of shift time (~45 min/shift)
      - Minor stops ~32 min/shift
      - Operating time ~301..333 min -> Availability ~74.0%
      - Performance ~88.0% (12% speed loss)
      - Quality ~95.0% (5% Hi-Pot / winding rejects)
      - OEE ~61.9%, Good output ~464 units/shift (~928 units/day)
    Injects:
      - Realistic Night-shift variance (higher downtime, higher rework/rejects, wider torque/balance spread)
      - Subtle drift starting Day 61 in Night-shift dynamic balance & coil tension (SPC OOC signal)
    """
    start_date = date(2026, 9, 1)
    failure_codes = [
        "COIL_BREAK",
        "VARNISH_DRIP",
        "TENSIONER_JAM",
        "BEARING_MISALIGN",
        "SENSOR_FAULT",
        "NOZZLE_CLOG",
    ]
    day_fail_probs = [0.28, 0.16, 0.22, 0.12, 0.12, 0.10]
    night_fail_probs = [0.34, 0.14, 0.25, 0.10, 0.11, 0.06]

    rows = []
    available_min = 450.0
    ideal_ct_sec = 36.0  # 1.6667 units/min = 750 units/shift max

    for d_idx in range(90):
        # Skip Sundays roughly (just sequential operating dates)
        log_date = start_date + timedelta(days=d_idx + (d_idx // 6))
        is_drift = d_idx >= 60  # subtle drift in last 30 days

        for shift in ("Day", "Night"):
            is_night = shift == "Night"
            # Changeover count and minutes (~40 min/shift avg -> 1 changeover most shifts, matching baseline)
            co_count = 1
            co_per_unit = rng.normal(41.5 if is_night else 38.5, 4.5 if is_night else 3.0)
            changeover_min = float(np.clip(co_count * co_per_unit, 28.0, 56.0))

            # Breakdown minutes (~10% of 450 = 45 min avg; higher spread at night)
            bd_mean = 49.0 if is_night else 39.5
            bd_std = 14.0 if is_night else 8.0
            if is_drift and is_night:
                bd_mean += 7.0
            breakdown_min = float(np.clip(rng.normal(bd_mean, bd_std), 15.0, 95.0))

            # Minor stops / idling (~31 min avg so total downtime ~117 min -> Avail ~74.0%)
            ms_mean = 32.5 if is_night else 29.0
            minor_stop_min = float(np.clip(rng.normal(ms_mean, 5.0 if is_night else 3.5), 14.0, 50.0))

            # Inject a few clear assignable-cause spikes for SPC/outlier detection
            assignable_spike = 0
            if (d_idx, shift) in [(22, "Night"), (47, "Night"), (73, "Night"), (81, "Day"), (84, "Night")]:
                breakdown_min = min(breakdown_min + 34.0, 132.0)
                assignable_spike = 1

            total_downtime = changeover_min + breakdown_min + minor_stop_min
            # Cap downtime to avoid non-positive run time; keep ~74% avg availability
            # Adjust slightly via scaling to stay realistic
            operating_min = max(available_min - total_downtime, 180.0)
            if operating_min < 240:
                operating_min = 240.0
                total_downtime = available_min - operating_min

            # Speed loss (~12% avg -> Performance ~88%)
            perf_mean = 0.870 if is_night else 0.892
            if is_drift and is_night:
                perf_mean -= 0.015
            perf = float(np.clip(rng.normal(perf_mean, 0.028 if is_night else 0.018), 0.74, 0.96))

            # Output calculations
            theoretical_max_run = operating_min * (60.0 / ideal_ct_sec)
            total_produced = int(round(theoretical_max_run * perf))

            # Defect / Hi-Pot reject rate (~5.0% overall: ~4.0% Day, ~6.0% Night + drift)
            rej_mean = 0.056 if is_night else 0.041
            if is_drift and is_night:
                rej_mean += 0.016
            if assignable_spike:
                rej_mean += 0.028
            rej_rate = float(np.clip(rng.normal(rej_mean, 0.013 if is_night else 0.008), 0.015, 0.14))

            rework_units = int(rng.binomial(n=total_produced, p=rej_rate))
            good_units = total_produced - rework_units

            # Scrap subset (~20% of rejects are non-recoverable scrap)
            scrap_units = int(round(rework_units * float(np.clip(rng.normal(0.22, 0.06), 0.05, 0.45))))

            # Quality measurement: 5-sample subgroup for Dynamic Balance Residual (mg-mm, USL=12.0, LSL=2.0, target=6.5)
            bal_mean = 6.9 if is_night else 6.3
            bal_sd = 1.15 if is_night else 0.78
            if is_drift and is_night:
                bal_mean += 0.055 * (d_idx - 59)  # upward drift in last 30 days
            if assignable_spike:
                bal_mean += 1.9
            bal_samples = np.round(rng.normal(bal_mean, bal_sd, size=5), 2)
            bal_samples = np.clip(bal_samples, 1.0, 14.8)

            # Motor Torque (N-cm, spec 18.0 +/- 2.0)
            tq_mean = 17.85 if is_night else 18.02
            tq_sd = 0.68 if is_night else 0.46
            if is_drift and is_night:
                tq_mean -= 0.022 * (d_idx - 59)
            torque_reading = round(float(np.clip(rng.normal(tq_mean, tq_sd), 15.1, 20.9)), 2)

            # Primary failure code
            probs = night_fail_probs if is_night else day_fail_probs
            fail_code = str(rng.choice(failure_codes, p=probs))

            # Shift crew composition (perm, flex, overtime hrs)
            perm_ops = 14 if not is_night else 12
            flex_ops = 2 if not is_night else 4
            ot_hours = round(float(np.clip(rng.normal(14.0 if is_night else 6.5, 4.5), 0.0, 36.0)), 1)

            rows.append(
                {
                    "day_num": d_idx + 1,
                    "log_date": log_date.isoformat(),
                    "shift": shift,
                    "available_min": available_min,
                    "changeover_count": co_count,
                    "changeover_min": round(changeover_min, 1),
                    "breakdown_min": round(breakdown_min, 1),
                    "minor_stop_min": round(minor_stop_min, 1),
                    "operating_min": round(operating_min, 1),
                    "ideal_ct_sec": ideal_ct_sec,
                    "total_produced": total_produced,
                    "good_units": good_units,
                    "rework_units": rework_units,
                    "scrap_units": scrap_units,
                    "primary_failure_code": fail_code,
                    "assignable_event_flag": assignable_spike,
                    "bal_s1_mgmm": float(bal_samples[0]),
                    "bal_s2_mgmm": float(bal_samples[1]),
                    "bal_s3_mgmm": float(bal_samples[2]),
                    "bal_s4_mgmm": float(bal_samples[3]),
                    "bal_s5_mgmm": float(bal_samples[4]),
                    "torque_ncm": torque_reading,
                    "perm_operators": perm_ops,
                    "flex_operators": flex_ops,
                    "overtime_hours": ot_hours,
                }
            )
    return pd.DataFrame(rows)


def generate_smed_and_fmea() -> pd.DataFrame:
    """Element-level SMED Winding changeover audit + 12 FMEA failure modes (before/after)."""
    smed_rows = [
        ("SMED", "SMED-01", "Retrieve next stator core die & copper spool", "Internal", "External", 6.5, 0.5, "Stage kitted cart beside press before stop", 0, 0, 0, 0, 0, 0),
        ("SMED", "SMED-02", "Verify winding program recipe & tension sheet", "Internal", "External", 4.0, 0.0, "Pre-load recipe via barcode terminal", 0, 0, 0, 0, 0, 0),
        ("SMED", "SMED-03", "Unclamp & remove old winding mandrel", "Internal", "Internal", 5.5, 1.5, "Quick-release quarter-turn hydraulic clamp", 0, 0, 0, 0, 0, 0),
        ("SMED", "SMED-04", "Mount & align new stator mandrel", "Internal", "Internal", 6.0, 2.0, "Precision dowel pins eliminate shimming", 0, 0, 0, 0, 0, 0),
        ("SMED", "SMED-05", "Thread magnet wire through nozzle guides", "Internal", "Internal", 4.5, 3.0, "Color-coded snap-in guide cassettes", 0, 0, 0, 0, 0, 0),
        ("SMED", "SMED-06", "Calibrate wire tensioner & spring gauge", "Internal", "Internal", 4.0, 1.5, "Pre-set digital tension cassette (one-touch)", 0, 0, 0, 0, 0, 0),
        ("SMED", "SMED-07", "Adjust varnish dip timer & fixture height", "Internal", "External", 3.5, 0.5, "Preset mechanical stop pins off-line", 0, 0, 0, 0, 0, 0),
        ("SMED", "SMED-08", "First-piece trial run & Hi-Pot check", "Internal", "Internal", 3.0, 3.0, "Standardized 1-piece Golden Sample check", 0, 0, 0, 0, 0, 0),
        ("SMED", "SMED-09", "Clear scrap wire, return old tools & log sheet", "Internal", "External", 3.0, 0.0, "Post-stop 5S shadow-board cleanup", 0, 0, 0, 0, 0, 0),
        ("SMED", "SMED-10", "Pre-heat varnish tank & verify viscosity", "External", "External", 0.0, 0.0, "Already externalized via timer loop", 0, 0, 0, 0, 0, 0),
    ]
    # Total SMED Internal Before = 40.0 min; After = 12.0 min (plus 3.0 min buffer/walk = 15.0 min target)
    # Wait: let's add 3.0 min on SMED-05/08 so Internal After = 15.0 min exactly (62.5% reduction)
    smed_rows[4] = ("SMED", "SMED-05", "Thread magnet wire through nozzle guides", "Internal", "Internal", 4.5, 3.5, "Color-coded snap-in guide cassettes", 0, 0, 0, 0, 0, 0)
    smed_rows[2] = ("SMED", "SMED-03", "Unclamp & remove old winding mandrel", "Internal", "Internal", 5.5, 2.5, "Quick-release quarter-turn hydraulic clamp", 0, 0, 0, 0, 0, 0)
    smed_rows[3] = ("SMED", "SMED-04", "Mount & align new stator mandrel", "Internal", "Internal", 6.0, 3.0, "Precision dowel pins eliminate shimming", 0, 0, 0, 0, 0, 0)
    smed_rows[5] = ("SMED", "SMED-06", "Calibrate wire tensioner & spring gauge", "Internal", "Internal", 4.0, 2.0, "Pre-set digital tension cassette (one-touch)", 0, 0, 0, 0, 0, 0)
    smed_rows[7] = ("SMED", "SMED-08", "First-piece trial run & Hi-Pot check", "Internal", "Internal", 3.0, 3.0, "Standardized 1-piece Golden Sample check", 0, 0, 0, 0, 0, 0)
    # Check sum before: 6.5+4+5.5+6+4.5+4+3.5+3+3 = 40.0 min
    # Check sum after (internal remaining): 2.5+3.0+3.5+2.0+3.0 + (0.5+0.5 moved to parallel) = 15.0 min

    fmea_rows = [
        ("FMEA", "FM-01", "Magnet wire break mid-winding (coil scrap)", "S2 Winding", "Excessive tension spike", 8, 7, 6, 8, 3, 3, "Closed-loop digital tensioner + auto-stop sensor"),
        ("FMEA", "FM-02", "Hi-Pot insulation breakdown failure", "S5 Test", "Varnish void / pin-hole", 9, 6, 5, 9, 2, 3, "Vacuum varnish degassing + inline capacitance check"),
        ("FMEA", "FM-03", "Dynamic rotor unbalance > 12 mg-mm", "S5 Test", "Shaft press runout drift", 8, 6, 6, 8, 3, 3, "Poka-Yoke press stop + SPC subgroup chart"),
        ("FMEA", "FM-04", "Bearing press misalignment", "S3 Rotor", "Worn locating sleeve", 7, 5, 6, 7, 2, 3, "Hardened guide pin + load-cell force curve"),
        ("FMEA", "FM-05", "Wrong stator SKU loaded at changeover", "S2 Winding", "Manual look-up error", 8, 5, 5, 8, 1, 2, "Barcode scan interlock before spindle start"),
        ("FMEA", "FM-06", "Varnish drip fouling core OD", "S2 Winding", "Nozzle clog / excess temp", 6, 6, 5, 6, 3, 3, "Weekly nozzle PM + viscosity auto-alarm"),
        ("FMEA", "FM-07", "Low motor torque output (<16 N-cm)", "S4 Assembly", "Air-gap eccentricity", 8, 4, 5, 8, 2, 3, "Go/No-Go feeler fixture + torque encoder"),
        ("FMEA", "FM-08", "Wrong IoT PCB flashed on Smart BLDC", "S4 Assembly", "Unlabeled batch trays", 7, 5, 5, 7, 1, 2, "Color-coded bins + EOL firmware checksum"),
        ("FMEA", "FM-09", "Lead wire solder cold joint", "S4 Assembly", "Iron tip oxidation", 7, 4, 6, 7, 2, 3, "Temp-controlled station + auto tip timer"),
        ("FMEA", "FM-10", "Stamping core burr causing lamination short", "S1 Stamping", "Die wear past 80k hits", 6, 5, 5, 6, 2, 3, "Shot-counter PM schedule + optical edge check"),
        ("FMEA", "FM-11", "Packaging foam omission -> transit damage", "S6 Packaging", "Manual visual check", 5, 6, 5, 5, 2, 2, "Check-weigher scale interlock before taping"),
        ("FMEA", "FM-12", "Barcode carton label mismatch", "S6 Packaging", "Dual-SKU staging mixup", 5, 5, 4, 5, 2, 2, "Single-piece flow scan-to-print labeler"),
    ]

    records = []
    for r in smed_rows:
        records.append(
            {
                "record_type": r[0],
                "item_id": r[1],
                "description": r[2],
                "station_or_class_before": r[3],
                "class_after": r[4],
                "time_before_min": r[5],
                "time_after_min": r[6],
                "action_or_control": r[7],
                "severity_before": None,
                "occurrence_before": None,
                "detection_before": None,
                "rpn_before": None,
                "severity_after": None,
                "occurrence_after": None,
                "detection_after": None,
                "rpn_after": None,
            }
        )
    for r in fmea_rows:
        rpn_b = r[5] * r[6] * r[7]
        rpn_a = r[8] * r[9] * r[10]
        records.append(
            {
                "record_type": r[0],
                "item_id": r[1],
                "description": r[2],
                "station_or_class_before": r[3],
                "class_after": r[4],
                "time_before_min": None,
                "time_after_min": None,
                "action_or_control": r[11],
                "severity_before": r[5],
                "occurrence_before": r[6],
                "detection_before": r[7],
                "rpn_before": rpn_b,
                "severity_after": r[8],
                "occurrence_after": r[9],
                "detection_after": r[10],
                "rpn_after": rpn_a,
            }
        )
    return pd.DataFrame(records)


def generate_bom_mrp_and_demand(rng: np.random.Generator) -> pd.DataFrame:
    """
    24 months x 15 SKUs = 360 rows of POS, RDC orders, Distributor orders (bullwhip!),
    plus unit cost, price, lead-time mean/std, and 2-level BOM metadata for flagship BLDC fan.
    """
    skus = [
        # (sku, name, platform, avg_monthly_pos, seasonality_amp, cv_pos, unit_cost_inr, unit_price_inr, lt_mean_d, lt_std_d)
        ("AM-AC-01", "AeroCore Standard 1200mm Ceiling Fan", "Standard AC", 5200, 0.24, 0.08, 1080, 1650, 10.0, 1.4),
        ("AM-AC-02", "AeroCore Heavy-Duty 1400mm Fan", "Standard AC", 3600, 0.22, 0.10, 1290, 1980, 11.0, 1.8),
        ("AM-AC-03", "AeroCore Wall Mount 400mm", "Standard AC", 2400, 0.28, 0.14, 1140, 1790, 12.0, 2.0),
        ("AM-AC-04", "AeroCore Pedestal 450mm", "Standard AC", 1900, 0.30, 0.16, 1520, 2320, 12.5, 2.2),
        ("AM-AC-05", "AeroCore Exhaust 250mm Industrial", "Standard AC", 1100, 0.10, 0.19, 1380, 2150, 14.0, 2.6),
        ("AM-BL-01", "EcoSpin BLDC 1200mm Flagship", "BLDC Eco", 4400, 0.20, 0.09, 1680, 2750, 12.0, 1.8),
        ("AM-BL-02", "EcoSpin BLDC 1200mm Silent Pro", "BLDC Eco", 2800, 0.18, 0.11, 1890, 3090, 13.0, 2.1),
        ("AM-BL-03", "EcoSpin BLDC 900mm Compact", "BLDC Eco", 1600, 0.15, 0.17, 1590, 2590, 14.0, 2.4),
        ("AM-BL-04", "EcoSpin BLDC Table Fan 300mm", "BLDC Eco", 1300, 0.25, 0.22, 1740, 2850, 15.0, 2.8),
        ("AM-BL-05", "EcoSpin BLDC 1400mm High-Air", "BLDC Eco", 950, 0.16, 0.26, 2060, 3390, 16.0, 3.1),
        ("AM-IO-01", "SmartPulse IoT BLDC WiFi 1200mm", "Smart IoT BLDC", 1800, 0.14, 0.16, 2450, 4190, 18.0, 3.2),
        ("AM-IO-02", "SmartPulse IoT BLDC Voice Pro", "Smart IoT BLDC", 1250, 0.16, 0.21, 2680, 4590, 19.0, 3.6),
        ("AM-IO-03", "SmartPulse IoT Underlight Fan", "Smart IoT BLDC", 800, 0.12, 0.34, 3050, 5290, 21.0, 4.4),
        ("AM-IO-04", "SmartPulse IoT Tower Cooler", "Smart IoT BLDC", 520, 0.32, 0.42, 3420, 5950, 22.0, 4.8),
        ("AM-IO-05", "SmartPulse IoT BLDC Heritage Ed.", "Smart IoT BLDC", 380, 0.08, 0.48, 3690, 6490, 24.0, 5.5),
    ]
    # Note sum of avg_monthly_pos = 30,000 units/month exact!

    # Seasonality (Indian fan demand peaks Mar-Jun, dips Nov-Jan)
    season_idx = [0.80, 0.92, 1.18, 1.28, 1.24, 1.12, 0.96, 0.92, 0.95, 0.98, 0.85, 0.80]
    rows = []

    # Create a 2-level BOM JSON/pipe string only on flagship row reference,
    # and we'll also append explicit BOM lines? Keep table clean: 360 demand rows + bom_level_note
    for m_idx in range(24):
        yr = 2025 + (m_idx // 12)
        mo = (m_idx % 12) + 1
        ym = f"{yr}-{mo:02d}"
        s_factor = season_idx[mo - 1]

        for sku, name, plat, avg_pos, s_amp, cv_pos, u_cost, u_price, lt_m, lt_s in skus:
            eff_season = 1.0 + (s_factor - 1.0) * (s_amp / 0.22)
            pos_mu = avg_pos * eff_season
            pos_demand = max(20, int(round(rng.normal(pos_mu, pos_mu * cv_pos))))

            # Forecast (lagged/smoothed + slight positive bias + error higher on C/Z SKUs)
            fc_bias = 1.035 if plat == "Smart IoT BLDC" else 1.018
            forecast = max(20, int(round(pos_mu * fc_bias * (1.0 + rng.normal(0.0, cv_pos * 0.45)))))

            # Bullwhip effect:
            # Tier 1: Distributor orders amplify variance (~1.45x - 1.85x) due to batching & promo fear
            dist_shock = rng.normal(0.0, cv_pos * 0.92)
            # Periodic lumpy order batching
            batch_bump = 0.14 if (m_idx % 3 == 0) else -0.06
            dist_orders = max(15, int(round(pos_mu * (1.0 + dist_shock + batch_bump))))

            # Tier 2: RDC replenishment orders amplify further (~2.0x - 2.9x variance vs POS)
            rdc_shock = rng.normal(0.0, cv_pos * 1.48)
            rdc_bump = 0.22 if (m_idx % 3 == 1) else -0.09
            rdc_orders = max(15, int(round(pos_mu * (1.0 + rdc_shock + rdc_bump))))

            # Tier 3: Plant build orders (chase + safety buffer distortion)
            plant_shock = rng.normal(0.0, cv_pos * 1.92)
            plant_bump = 0.25 if (m_idx % 3 == 1) else -0.11
            plant_orders = max(15, int(round(pos_mu * (1.0 + plant_shock + plant_bump))))

            # Occasional ultra-low POS month on AM-IO-05 to demonstrate MAPE trap clearly
            if sku == "AM-IO-05" and m_idx in (10, 22):
                pos_demand = 65
                forecast = 290

            bom_tag = "FLAGSHIP_2LVL_BOM" if sku == "AM-BL-01" else ""
            rows.append(
                {
                    "month": ym,
                    "month_idx": m_idx + 1,
                    "sku_id": sku,
                    "sku_name": name,
                    "platform": plat,
                    "pos_demand": pos_demand,
                    "forecast_units": forecast,
                    "distributor_orders": dist_orders,
                    "rdc_orders": rdc_orders,
                    "plant_build_orders": plant_orders,
                    "unit_cost_inr": u_cost,
                    "unit_price_inr": u_price,
                    "lead_time_mean_days": lt_m,
                    "lead_time_std_days": lt_s,
                    "bom_flag": bom_tag,
                }
            )
    return pd.DataFrame(rows)


def generate_suppliers_inbound() -> pd.DataFrame:
    """8 Indian component suppliers with TLC elements, reliability, spend, and milk-run zone eligibility."""
    suppliers = [
        ("SUP-01", "Bharat Copper Wire Pvt Ltd", "Enamelled Copper Wire", "Pune-Bhosari", 420.0, 14.5, 0.0, 0.8, 96.5, 6.0, 1.1, 1450.0, "Yes", 28, "Strategic"),
        ("SUP-02", "Kalyani Stampings & Cores", "CRGO Silicon Laminations", "Pune-Chakan", 185.0, 5.2, 0.0, 1.4, 93.0, 5.0, 0.9, 1180.0, "Yes", 12, "Strategic"),
        ("SUP-03", "Deccan Precision Shafts", "CNC Rotor Shafts", "Pune-Pimpri", 92.0, 3.8, 0.0, 1.1, 94.5, 7.0, 1.3, 620.0, "Yes", 34, "Leverage"),
        ("SUP-04", "Sahyadri DieCast Works", "Aluminum Motor Housings", "Pune-Ranjangaon", 240.0, 8.6, 0.0, 2.1, 88.5, 9.0, 2.4, 890.0, "Yes", 48, "Bottleneck"),
        ("SUP-05", "Shenzhen/Mumbai MicroTech", "IoT BLDC Controller PCBs", "Imported (Nhava Sheva)", 510.0, 28.0, 46.0, 2.8, 82.0, 26.0, 6.5, 1120.0, "No", 165, "Strategic"),
        ("SUP-06", "Narmada Bearings Ltd", "Double-Shielded Ball Bearings", "Nashik", 58.0, 3.1, 0.0, 0.6, 97.2, 8.0, 1.4, 410.0, "No", 210, "Leverage"),
        ("SUP-07", "Vardhman Insulate Chem", "H-Class Varnish & Sleeves", "Aurangabad", 135.0, 6.4, 0.0, 1.5, 91.0, 10.0, 2.2, 265.0, "No", 235, "Bottleneck"),
        ("SUP-08", "EcoPack Corrugators", "5-Ply Cartons & Molded Foam", "Pune-Talegaon", 48.0, 4.2, 0.0, 0.9, 95.8, 4.0, 0.8, 340.0, "Yes", 22, "Non-Critical"),
    ]
    cols = [
        "supplier_id",
        "supplier_name",
        "component",
        "cluster_city",
        "unit_price_inr",
        "inbound_freight_inr",
        "customs_duty_inr",
        "reject_pct",
        "on_time_delivery_pct",
        "lead_time_mean_days",
        "lead_time_std_days",
        "annual_spend_inr_lakh",
        "milk_run_eligible",
        "distance_km",
        "kraljic_hint",
    ]
    return pd.DataFrame(suppliers, columns=cols)


def generate_logistics_shipments_otif(rng: np.random.Generator) -> pd.DataFrame:
    """
    12 months of Plant -> RDC -> Distributor dispatches (~1,440 shipments, 120/month).
    Calibrated to Crisis Baseline:
      - OTIF ~78.0%
      - Outbound truck cube utilization ~68% (due to rush PTL)
      - PTL share ~44% of shipments (rush freight surcharge heavy)
      - Warranty reverse returns embedded (~1.8% of cases)
    """
    rdcs = [
        ("RDC-BLR", "Bengaluru", 840, 0.36),
        ("RDC-HYD", "Hyderabad", 560, 0.34),
        ("RDC-AMD", "Ahmedabad", 660, 0.30),
    ]
    carriers = [
        ("CAR-01", "VRL Surface Express", 0.30, 0.84, 0.015, 1.00),
        ("CAR-02", "Deccan Freight Lines", 0.25, 0.77, 0.032, 0.94),
        ("CAR-03", "TCI Apex Cargo", 0.20, 0.88, 0.010, 1.09),
        ("CAR-04", "Western Haul PTL", 0.15, 0.69, 0.048, 1.04),
        ("CAR-05", "Gati Rapid Linehaul", 0.10, 0.81, 0.024, 1.15),
    ]
    skus = [
        "AM-AC-01", "AM-AC-02", "AM-AC-03", "AM-AC-04", "AM-AC-05",
        "AM-BL-01", "AM-BL-02", "AM-BL-03", "AM-BL-04", "AM-BL-05",
        "AM-IO-01", "AM-IO-02", "AM-IO-03", "AM-IO-04", "AM-IO-05",
    ]
    sku_probs = np.array([
        0.173, 0.120, 0.080, 0.063, 0.037,
        0.147, 0.093, 0.053, 0.043, 0.032,
        0.060, 0.042, 0.027, 0.017, 0.013,
    ])
    sku_probs = sku_probs / sku_probs.sum()

    base_date = date(2026, 1, 1)
    rows = []
    ship_id = 1

    # Truck capacity (32-ft MXL / 20-ft container equivalent: 15,000 kg, 48 cbm)
    ftl_max_wt_kg = 9000.0
    ftl_max_cube_cbm = 42.0

    for m_idx in range(12):
        for _ in range(120):
            day_offset = m_idx * 30 + int(rng.integers(0, 28))
            dispatch_dt = base_date + timedelta(days=min(day_offset, 360))
            rdc_idx = int(rng.choice(3, p=[r[3] for r in rdcs]))
            rdc_code, rdc_city, dist_km, _ = rdcs[rdc_idx]

            dist_id = f"DIST-{rdc_code[-3:]}-{int(rng.integers(1, 21)):02d}"
            sku_id = str(rng.choice(skus, p=sku_probs))
            car_idx = int(rng.choice(5, p=[c[2] for c in carriers]))
            car_id, car_name, _, car_ot_base, car_dmg_prob, car_rate_mult = carriers[car_idx]

            # Mode: ~44% PTL (often rush), ~56% FTL
            is_ptl = bool(rng.random() < 0.44)
            mode = "PTL" if is_ptl else "FTL"

            if is_ptl:
                ordered_cases = int(rng.integers(18, 95))
                # Low cube utilization (~54% avg on PTL)
                cube_cbm = round(ordered_cases * 0.24, 2)
                weight_kg = round(ordered_cases * 21.5, 1)
                cube_util_pct = round(float(np.clip(rng.normal(54.0, 9.5), 28.0, 79.0)), 1)
                wt_util_pct = round(float(np.clip(cube_util_pct * rng.uniform(0.55, 0.78), 18.0, 62.0)), 1)
            else:
                ordered_cases = int(rng.integers(110, 180))
                cube_cbm = round(ordered_cases * 0.24, 2)
                weight_kg = round(ordered_cases * 21.5, 1)
                # FTL cube utilization (~79% avg -> blended overall ~68%)
                cube_util_pct = round(float(np.clip(rng.normal(79.0, 7.5), 58.0, 96.0)), 1)
                wt_util_pct = round(float(np.clip(cube_util_pct * rng.uniform(0.52, 0.72), 34.0, 76.0)), 1)

            transit_promised = 3 if rdc_code == "RDC-HYD" else (4 if rdc_code == "RDC-AMD" else 5)
            promised_dt = dispatch_dt + timedelta(days=transit_promised)

            # OTIF outcomes calibrated so blended OTIF lands near ~78.0%
            # Failure breakdown: Late ~12%, Short-Ship ~6%, Damaged ~4%
            roll = rng.random()
            late_prob = (1.0 - car_ot_base) * (0.64 if not is_ptl else 0.78)
            short_prob = 0.056 if is_ptl else 0.044
            dmg_prob = car_dmg_prob * (1.28 if is_ptl else 0.80)

            if roll < late_prob:
                delay_days = int(rng.choice([1, 2, 3, 4], p=[0.42, 0.30, 0.18, 0.10]))
                actual_dt = promised_dt + timedelta(days=delay_days)
                shipped_cases = ordered_cases
                damaged_cases = 0
                otif_code = "LATE_CARRIER" if delay_days >= 2 else "LATE_PLANT_RELEASE"
            elif roll < late_prob + short_prob:
                actual_dt = promised_dt
                short_qty = max(1, int(round(ordered_cases * rng.uniform(0.06, 0.20))))
                shipped_cases = ordered_cases - short_qty
                damaged_cases = 0
                otif_code = "SHORT_WINDING_STOCKOUT"
            elif roll < late_prob + short_prob + dmg_prob:
                actual_dt = promised_dt
                shipped_cases = ordered_cases
                damaged_cases = max(1, int(rng.integers(1, 5)))
                otif_code = "DAMAGE_TRANSIT"
            else:
                actual_dt = promised_dt - timedelta(days=int(rng.choice([0, 0, 1])))
                shipped_cases = ordered_cases
                damaged_cases = 0
                otif_code = "OTIF_PASS"

            on_time = int(actual_dt <= promised_dt)
            in_full = int(shipped_cases >= ordered_cases)
            damage_free = int(damaged_cases == 0)
            otif_pass = int(on_time and in_full and damage_free)

            # Freight cost INR (calibrated to Indian road freight: ~INR 38-46/km FTL, higher INR/case on PTL)
            if is_ptl:
                base_freight = ordered_cases * (dist_km * 0.145) * car_rate_mult
                is_rush = int(rng.random() < 0.52)
                rush_surcharge = round(base_freight * 0.28, 0) if is_rush else 0.0
            else:
                base_freight = (dist_km * 41.0 + 4800.0) * car_rate_mult
                is_rush = int(rng.random() < 0.10)
                rush_surcharge = round(base_freight * 0.18, 0) if is_rush else 0.0

            freight_inr = round(base_freight + rng.normal(0, 350.0), 0)
            freight_inr = max(freight_inr, 2400.0)
            claim_inr = round(damaged_cases * 2850.0, 0) if damaged_cases > 0 else 0.0

            # Reverse logistics: warranty return units (~1.8% of shipped units; 4 units/case)
            shipped_units = shipped_cases * 4
            ret_rate = 0.024 if sku_id.startswith("AM-IO") else (0.017 if sku_id.startswith("AM-BL") else 0.014)
            warranty_return_units = int(rng.binomial(n=shipped_units, p=ret_rate))

            rows.append(
                {
                    "shipment_id": f"SHP-{ship_id:04d}",
                    "dispatch_date": dispatch_dt.isoformat(),
                    "month": dispatch_dt.strftime("%Y-%m"),
                    "rdc_id": rdc_code,
                    "rdc_city": rdc_city,
                    "distance_km": dist_km,
                    "distributor_id": dist_id,
                    "sku_id": sku_id,
                    "carrier_id": car_id,
                    "carrier_name": car_name,
                    "mode": mode,
                    "is_rush": is_rush,
                    "ordered_cases": ordered_cases,
                    "shipped_cases": shipped_cases,
                    "damaged_cases": damaged_cases,
                    "promised_date": promised_dt.isoformat(),
                    "actual_date": actual_dt.isoformat(),
                    "on_time": on_time,
                    "in_full": in_full,
                    "damage_free": damage_free,
                    "otif_pass": otif_pass,
                    "otif_failure_code": otif_code,
                    "weight_kg": weight_kg,
                    "cube_cbm": cube_cbm,
                    "ftl_max_wt_kg": ftl_max_wt_kg,
                    "ftl_max_cube_cbm": ftl_max_cube_cbm,
                    "cube_util_pct": cube_util_pct,
                    "wt_util_pct": wt_util_pct,
                    "base_freight_inr": freight_inr,
                    "rush_surcharge_inr": rush_surcharge,
                    "freight_claim_inr": claim_inr,
                    "warranty_return_units": warranty_return_units,
                }
            )
            ship_id += 1
    return pd.DataFrame(rows)


def generate_warehouse_slotting() -> pd.DataFrame:
    """15 SKUs: daily picks, pallet cube, current random vs. ABC-slotted dock distance & dock-to-stock."""
    data = [
        ("AM-AC-01", "A", 42, 1.45, "Zone-C (Random)", "Zone-A (Golden)", 68, 16, 4.2, 1.8),
        ("AM-BL-01", "A", 38, 1.50, "Zone-B (Random)", "Zone-A (Golden)", 54, 18, 4.0, 1.9),
        ("AM-AC-02", "A", 29, 1.62, "Zone-C (Random)", "Zone-A (Golden)", 72, 20, 4.5, 2.0),
        ("AM-BL-02", "A", 24, 1.48, "Zone-B (Random)", "Zone-A (Golden)", 49, 22, 3.8, 2.0),
        ("AM-IO-01", "B", 18, 1.55, "Zone-C (Random)", "Zone-B (Mid)", 66, 36, 4.6, 2.6),
        ("AM-AC-03", "B", 16, 1.38, "Zone-A (Random)", "Zone-B (Mid)", 24, 38, 3.4, 2.5),
        ("AM-AC-04", "B", 14, 1.75, "Zone-C (Random)", "Zone-B (Mid)", 75, 42, 4.8, 2.8),
        ("AM-BL-03", "B", 12, 1.32, "Zone-B (Random)", "Zone-B (Mid)", 45, 40, 3.9, 2.7),
        ("AM-IO-02", "B", 11, 1.58, "Zone-A (Random)", "Zone-B (Mid)", 28, 44, 3.6, 2.7),
        ("AM-BL-04", "C", 8, 1.40, "Zone-A (Random)", "Zone-C (Rear)", 22, 66, 3.3, 3.2),
        ("AM-AC-05", "C", 7, 1.35, "Zone-B (Random)", "Zone-C (Rear)", 46, 68, 3.9, 3.3),
        ("AM-BL-05", "C", 6, 1.65, "Zone-A (Random)", "Zone-C (Rear)", 26, 70, 3.5, 3.3),
        ("AM-IO-03", "C", 5, 1.60, "Zone-B (Random)", "Zone-C (Rear)", 52, 74, 4.1, 3.5),
        ("AM-IO-04", "C", 3, 1.92, "Zone-A (Random)", "Zone-C (Rear)", 30, 76, 3.6, 3.6),
        ("AM-IO-05", "C", 2, 1.78, "Zone-C (Random)", "Zone-C (Rear)", 78, 78, 4.9, 3.7),
    ]
    cols = [
        "sku_id",
        "velocity_class",
        "daily_picks",
        "pallet_cube_cbm",
        "zone_before",
        "zone_after",
        "dist_to_dock_before_m",
        "dist_to_dock_after_m",
        "dock_to_stock_before_hr",
        "dock_to_stock_after_hr",
    ]
    return pd.DataFrame(data, columns=cols)


def generate_project_wbs_pert_evm() -> pd.DataFrame:
    """
    18 tasks for the 16-week INR 80.0 Lakh Turnaround & Warehouse Racking Project.
    Check Critical Path:
      T01 (1w) -> T02 (1w) -> T04 (2w) -> T05 (3w) -> T06 (2w) -> T07 (2w) -> T15 (2w) -> T16 (2w) -> T18 (1w)
      Sum = 1+1+2+3+2+2+2+2+1 = 16.0 weeks!
    Check Normal Cost sum (BAC) = EXACTLY 80.00 Lakh INR (8,000,000 INR).
    Week-8 EVM snapshot calibrated for realistic mid-project status (SPI ~0.93, CPI ~0.95).
    """
    tasks = [
        # (id, wbs, name, workstream, owner, preds, a, m, b, normal_cost_l, crash_max_wk, crash_cost_per_wk_l, crew_per_wk, wk8_pct_complete, wk8_ac_l)
        ("T01", "1.1", "Project Charter, Baseline Audit & Gemba", "Governance", "PMO Lead", "", 0.8, 1.0, 1.4, 2.0, 0, 0.0, 2, 100.0, 2.05),
        ("T02", "1.2", "Winding Time Study & SMED Video Mapping", "IE/Shopfloor", "IE Manager", "T01", 0.8, 1.0, 1.5, 2.2, 0, 0.0, 2, 100.0, 2.30),
        ("T03", "1.3", "Supplier Quote Lock & PO Release (Racking/Tooling)", "Procurement", "SC Manager", "T01", 1.5, 2.0, 2.8, 1.8, 0, 0.0, 1, 100.0, 1.90),
        ("T04", "2.1", "Quick-Change Hydraulic Clamp & Mandrel Design", "Winding SMED", "IE Manager", "T02", 1.6, 2.0, 2.8, 5.5, 1, 1.4, 3, 100.0, 5.85),
        ("T05", "2.2", "Fabricate & Machine Tooling + Tension Cassettes", "Winding SMED", "Maint Lead", "T04", 2.4, 3.0, 4.4, 12.0, 1, 1.8, 4, 100.0, 12.90),
        ("T06", "2.3", "Install SMED Tooling & Parallel Kitting Carts", "Winding SMED", "Maint Lead", "T05", 1.6, 2.0, 2.8, 6.5, 1, 1.6, 4, 45.0, 3.30),
        ("T07", "2.4", "TPM Autonomous Maint & Nozzle Overhaul", "Winding TPM", "Ops Manager", "T06", 1.6, 2.0, 2.7, 5.8, 1, 1.5, 3, 0.0, 0.00),
        ("T08", "3.1", "Poka-Yoke Press Stops & Barcode Interlocks", "Quality/SPC", "Quality Lead", "T02", 1.5, 2.0, 2.9, 6.2, 1, 1.3, 3, 100.0, 6.45),
        ("T09", "3.2", "Vacuum Varnish Degassing Retrofit", "Quality/SPC", "Maint Lead", "T03", 2.2, 3.0, 4.1, 7.8, 1, 1.7, 3, 85.0, 6.95),
        ("T10", "3.3", "Digital SPC Dashboard & Night-Shift Andon", "Quality/SPC", "Ops Analyst", "T08", 1.5, 2.0, 2.6, 3.4, 0, 0.0, 2, 70.0, 2.45),
        ("T11", "4.1", "Warehouse Layout Engineering & Floor Marking", "Warehouse", "Logistics Mgr", "T01", 1.0, 1.5, 2.0, 2.1, 0, 0.0, 2, 100.0, 2.05),
        ("T12", "4.2", "Procure & Deliver Selective ABC Pallet Racking", "Warehouse", "SC Manager", "T03,T11", 2.5, 3.0, 4.2, 10.5, 1, 2.2, 2, 95.0, 10.35),
        ("T13", "4.3", "Erect ABC Racking & Relocate Golden-Zone SKUs", "Warehouse", "Logistics Mgr", "T12", 1.5, 2.0, 2.9, 4.8, 1, 1.5, 4, 25.0, 1.30),
        ("T14", "4.4", "Barcode WMS Scan-to-Print & Dock-to-Stock SOP", "Warehouse", "Ops Analyst", "T13", 1.2, 1.5, 2.2, 2.4, 0, 0.0, 2, 0.0, 0.00),
        ("T15", "5.1", "Line Re-Balancing (RPW) & Cross-Shift Trial Run", "Commissioning", "IE Manager", "T07,T09,T10", 1.6, 2.0, 2.8, 2.8, 1, 1.2, 4, 0.0, 0.00),
        ("T16", "5.2", "Full-Rate 1,200 u/day Stress Test & OEE Audit", "Commissioning", "Ops Manager", "T15", 1.6, 2.0, 2.7, 2.2, 1, 1.4, 3, 0.0, 0.00),
        ("T17", "5.3", "FTL Fixed Dispatch Calendar & Milk-Run Launch", "Logistics", "Logistics Mgr", "T14", 1.4, 2.0, 2.6, 1.1, 0, 0.0, 2, 0.0, 0.00),
        ("T18", "5.4", "SQDCM Handover, SOP Sign-Off & Hypercare", "Governance", "PMO Lead", "T16,T17", 0.8, 1.0, 1.4, 0.9, 0, 0.0, 2, 0.0, 0.00),
    ]
    # Sum check for normal_cost_l:
    # 2.0+2.2+1.8+5.5+12.0+6.5+5.8+6.2+7.8+3.4+2.1+10.5+4.8+2.4+2.8+2.2+1.1+0.9 = 80.00 exact!
    total_cost = round(sum(t[9] for t in tasks), 2)
    assert math.isclose(total_cost, 80.0, abs_tol=1e-6), f"BAC must equal 80.0 L, got {total_cost}"

    cols = [
        "task_id",
        "wbs_code",
        "task_name",
        "workstream",
        "owner_role",
        "predecessors",
        "opt_a_wk",
        "ml_m_wk",
        "pess_b_wk",
        "normal_cost_inr_lakh",
        "crash_limit_wk",
        "crash_cost_per_wk_lakh",
        "technicians_per_wk",
        "wk8_pct_complete",
        "wk8_actual_cost_inr_lakh",
    ]
    return pd.DataFrame(tasks, columns=cols)


def generate_project_risk_register() -> pd.DataFrame:
    """10 turnaround project risks with P (1-5), I (1-5), score, trigger, mitigation, owner."""
    risks = [
        ("RSK-01", "Racking steel lead-time slip from vendor", "Supply/Vendor", 4, 4, "PO dispatch delayed > 5 days past Wk 3", "Lock secondary Pune fabricator; expedite partial Zone-A bays first", "SC Manager", "Active"),
        ("RSK-02", "Production downtime overrun during SMED retrofit", "Operations", 4, 5, "Weekend install exceeds 16 hr window", "Dry-run clamp swaps on idle shift; keep old mandrel hot-swappable", "Maint Lead", "Active"),
        ("RSK-03", "Night-shift operator resistance to SPC/barcode SOP", "Change Mgmt", 3, 4, "Scan compliance < 85% in Wk 9", "Supervisor Gemba coaching, visual Tamil/Marathi/Hindi SOPs, recognition", "Ops Manager", "Open"),
        ("RSK-04", "Copper wire tension cassette machining tolerance miss", "Technical", 3, 4, "Trial run wire breaks > 2 per 100 coils", "CMM inspection before install; +0.02mm spare bushing set", "IE Manager", "Active"),
        ("RSK-05", "Temporary FG stock dip during ABC racking relocation", "Logistics", 3, 4, "A-SKU dock stock falls below 4 days", "Stage 3-day safety buffer on floor pallets before moving Zone-A", "Logistics Mgr", "Open"),
        ("RSK-06", "Vacuum degassing retrofit electrical load trip", "HSE/Facility", 2, 5, "Feeder breaker > 85% rated amps", "Upgrade panel MCCB & stagger varnish heater start with press", "Maint Lead", "Mitigated"),
        ("RSK-07", "Budget escalation on imported barcode interlock sensors", "Cost", 3, 3, "FX INR/USD moves > 3% vs baseline", "Substitute local Omron/IFM equivalent; hold 5% contingency", "Finance Lead", "Open"),
        ("RSK-08", "Carrier pushback on fixed FTL dispatch calendar", "Logistics", 3, 3, "Carrier rejection rate > 10% of tenders", "Dual-award primary/backup lanes with monthly volume commitment", "Logistics Mgr", "Open"),
        ("RSK-09", "Key IE or Controls engineer attrition mid-project", "Resource", 2, 4, "Notice period or extended sick leave", "Pair backup deputy on T04/T08 documentation & CAD files", "PMO Lead", "Open"),
        ("RSK-10", "Seasonality spike (summer) pressures stress-test window", "Schedule", 3, 4, "Distributor orders > 1,350 u/day in Wk 13", "Run stress test during scheduled Saturday overtime block", "Ops Manager", "Open"),
    ]
    rows = []
    for r in risks:
        score = r[3] * r[4]
        sev = "Critical" if score >= 16 else ("High" if score >= 12 else ("Medium" if score >= 8 else "Low"))
        rows.append(
            {
                "risk_id": r[0],
                "risk_title": r[1],
                "category": r[2],
                "probability_1_5": r[3],
                "impact_1_5": r[4],
                "risk_score": score,
                "severity_band": sev,
                "trigger_indicator": r[5],
                "mitigation_plan": r[6],
                "owner_role": r[7],
                "status": r[8],
            }
        )
    return pd.DataFrame(rows)


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    rng = np.random.default_rng(SEED)

    datasets = {
        "time_study_and_layout.csv": generate_time_study_and_layout(rng),
        "production_logs_90d.csv": generate_production_logs_90d(rng),
        "smed_and_fmea.csv": generate_smed_and_fmea(),
        "bom_mrp_and_demand.csv": generate_bom_mrp_and_demand(rng),
        "suppliers_inbound.csv": generate_suppliers_inbound(),
        "logistics_shipments_otif.csv": generate_logistics_shipments_otif(rng),
        "warehouse_slotting.csv": generate_warehouse_slotting(),
        "project_wbs_pert_evm.csv": generate_project_wbs_pert_evm(),
        "project_risk_register.csv": generate_project_risk_register(),
    }

    for fname, df in datasets.items():
        path = DATA_DIR / fname
        df.to_csv(path, index=False)
        print(f"[DATA] Wrote {fname:<32s} ({len(df):4d} rows x {df.shape[1]:2d} cols)")

    # Quick calibration sanity printout
    pl = datasets["production_logs_90d.csv"]
    avail = (pl["operating_min"] / pl["available_min"]).mean()
    perf = ((pl["total_produced"] * pl["ideal_ct_sec"] / 60.0) / pl["operating_min"]).mean()
    qual = (pl["good_units"] / pl["total_produced"]).mean()
    oee = avail * perf * qual
    good_per_day = pl["good_units"].mean() * 2
    ship = datasets["logistics_shipments_otif.csv"]
    print(f"[CAL]  Baseline Winding -> Avail={avail*100:.1f}%, Perf={perf*100:.1f}%, Qual={qual*100:.1f}%, OEE={oee*100:.1f}%, Good/day={good_per_day:.0f}")
    print(f"[CAL]  Baseline Logistics -> OTIF={ship['otif_pass'].mean()*100:.1f}%, CubeUtil={ship['cube_util_pct'].mean():.1f}%, PTL%={(ship['mode']=='PTL').mean()*100:.1f}%")


if __name__ == "__main__":
    main()
