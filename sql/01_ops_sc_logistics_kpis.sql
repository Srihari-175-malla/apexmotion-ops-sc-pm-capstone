-- ============================================================================
-- ApexMotion Appliances: Integrated Ops, SC & Logistics SQL KPI Layer (SQLite)
-- Engine: SQLite 3 (CTEs + Window Functions | Zero-OR Analytical SQL)
-- ============================================================================

-- QUERY: monthly_otif_summary
-- Monthly On-Time, In-Full, Damage-Free, OTIF % and 3-month rolling average
WITH monthly_base AS (
    SELECT
        month,
        COUNT(*) AS total_shipments,
        SUM(ordered_cases) AS ordered_cases,
        SUM(shipped_cases) AS shipped_cases,
        ROUND(100.0 * AVG(on_time), 2) AS on_time_pct,
        ROUND(100.0 * AVG(in_full), 2) AS in_full_pct,
        ROUND(100.0 * AVG(damage_free), 2) AS damage_free_pct,
        ROUND(100.0 * AVG(otif_pass), 2) AS otif_pct,
        ROUND(AVG(cube_util_pct), 2) AS avg_cube_util_pct,
        ROUND(SUM(base_freight_inr + rush_surcharge_inr), 0) AS total_freight_inr
    FROM logistics_shipments
    GROUP BY month
)
SELECT
    month,
    total_shipments,
    ordered_cases,
    shipped_cases,
    on_time_pct,
    in_full_pct,
    damage_free_pct,
    otif_pct,
    ROUND(
        AVG(otif_pct) OVER (
            ORDER BY month
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ),
        2
    ) AS otif_3m_rolling_pct,
    avg_cube_util_pct,
    total_freight_inr
FROM monthly_base
ORDER BY month;

-- QUERY: shift_oee_summary
-- Shift-wise Availability, Performance, Quality, OEE, and Good Output vs. Target
WITH shift_metrics AS (
    SELECT
        shift,
        COUNT(*) AS shifts_logged,
        ROUND(AVG(available_min), 1) AS avg_avail_min,
        ROUND(AVG(changeover_min), 1) AS avg_changeover_min,
        ROUND(AVG(breakdown_min), 1) AS avg_breakdown_min,
        ROUND(AVG(minor_stop_min), 1) AS avg_minor_stop_min,
        ROUND(AVG(operating_min), 1) AS avg_operating_min,
        ROUND(AVG(operating_min * 1.0 / available_min), 4) AS availability,
        ROUND(AVG((total_produced * ideal_ct_sec / 60.0) / operating_min), 4) AS performance,
        ROUND(AVG(good_units * 1.0 / total_produced), 4) AS quality,
        ROUND(AVG(good_units), 1) AS avg_good_units_per_shift,
        ROUND(AVG(rework_units * 100.0 / total_produced), 2) AS avg_reject_pct,
        ROUND(AVG(overtime_hours), 1) AS avg_ot_hours
    FROM production_logs
    GROUP BY shift
)
SELECT
    shift,
    shifts_logged,
    avg_avail_min,
    avg_changeover_min,
    avg_breakdown_min,
    avg_minor_stop_min,
    avg_operating_min,
    ROUND(availability * 100.0, 2) AS availability_pct,
    ROUND(performance * 100.0, 2) AS performance_pct,
    ROUND(quality * 100.0, 2) AS quality_pct,
    ROUND(availability * performance * quality * 100.0, 2) AS oee_pct,
    avg_good_units_per_shift,
    ROUND(avg_good_units_per_shift - 600.0, 1) AS gap_vs_600_shift_target,
    avg_reject_pct,
    avg_ot_hours
FROM shift_metrics
ORDER BY shift;

-- QUERY: downtime_pareto
-- Failure-code downtime Pareto with cumulative percentage (window function)
WITH fail_totals AS (
    SELECT
        primary_failure_code AS failure_code,
        COUNT(*) AS event_shifts,
        ROUND(SUM(breakdown_min), 1) AS total_breakdown_min,
        ROUND(AVG(breakdown_min), 1) AS avg_breakdown_min,
        SUM(rework_units) AS total_rework_units
    FROM production_logs
    GROUP BY primary_failure_code
),
ranked AS (
    SELECT
        failure_code,
        event_shifts,
        total_breakdown_min,
        avg_breakdown_min,
        total_rework_units,
        ROUND(100.0 * total_breakdown_min / SUM(total_breakdown_min) OVER (), 2) AS share_pct,
        SUM(total_breakdown_min) OVER (
            ORDER BY total_breakdown_min DESC
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS cum_min,
        SUM(total_breakdown_min) OVER () AS grand_total_min
    FROM fail_totals
)
SELECT
    failure_code,
    event_shifts,
    total_breakdown_min,
    avg_breakdown_min,
    total_rework_units,
    share_pct,
    ROUND(100.0 * cum_min / grand_total_min, 2) AS cum_share_pct
FROM ranked
ORDER BY total_breakdown_min DESC;

-- QUERY: top_cost_to_serve_skus
-- Top Cost-to-Serve SKUs combining outbound freight, rush surcharge, claims & unit cost
WITH sku_freight AS (
    SELECT
        sku_id,
        COUNT(*) AS shipments,
        SUM(shipped_cases) AS total_cases,
        SUM(shipped_cases * 4) AS total_units_shipped,
        ROUND(SUM(base_freight_inr), 0) AS base_freight_inr,
        ROUND(SUM(rush_surcharge_inr), 0) AS rush_surcharge_inr,
        ROUND(SUM(freight_claim_inr), 0) AS claims_inr,
        SUM(warranty_return_units) AS return_units,
        ROUND(100.0 * AVG(otif_pass), 2) AS otif_pct
    FROM logistics_shipments
    GROUP BY sku_id
),
sku_meta AS (
    SELECT
        sku_id,
        MAX(sku_name) AS sku_name,
        MAX(platform) AS platform,
        MAX(unit_cost_inr) AS mfg_unit_cost_inr,
        MAX(unit_price_inr) AS unit_price_inr
    FROM demand_bom
    GROUP BY sku_id
)
SELECT
    f.sku_id,
    m.sku_name,
    m.platform,
    f.total_units_shipped,
    m.unit_price_inr,
    m.mfg_unit_cost_inr,
    ROUND((f.base_freight_inr + f.rush_surcharge_inr) / f.total_units_shipped, 2) AS freight_per_unit_inr,
    ROUND(f.claims_inr / f.total_units_shipped, 2) AS claim_per_unit_inr,
    ROUND(f.return_units * 450.0 / f.total_units_shipped, 2) AS reverse_cost_per_unit_inr,
    ROUND(
        m.mfg_unit_cost_inr
        + (f.base_freight_inr + f.rush_surcharge_inr + f.claims_inr + f.return_units * 450.0) / f.total_units_shipped,
        2
    ) AS total_cost_to_serve_per_unit_inr,
    ROUND(
        (m.unit_price_inr - (m.mfg_unit_cost_inr + (f.base_freight_inr + f.rush_surcharge_inr + f.claims_inr + f.return_units * 450.0) / f.total_units_shipped))
        * 100.0 / m.unit_price_inr,
        2
    ) AS net_margin_pct,
    f.otif_pct,
    RANK() OVER (
        ORDER BY (f.base_freight_inr + f.rush_surcharge_inr + f.claims_inr + f.return_units * 450.0) / f.total_units_shipped DESC
    ) AS logistics_cts_rank
FROM sku_freight f
JOIN sku_meta m ON f.sku_id = m.sku_id
ORDER BY logistics_cts_rank;

-- QUERY: supplier_lt_cv_defects
-- Supplier Total Landed Cost, Lead-Time CV, Defect Rate & Weighted Risk Rank
WITH sup_calc AS (
    SELECT
        supplier_id,
        supplier_name,
        component,
        cluster_city,
        unit_price_inr,
        inbound_freight_inr,
        customs_duty_inr,
        ROUND(unit_price_inr + inbound_freight_inr + customs_duty_inr, 2) AS landed_cost_inr,
        reject_pct,
        on_time_delivery_pct,
        lead_time_mean_days,
        lead_time_std_days,
        ROUND(lead_time_std_days * 1.0 / lead_time_mean_days, 3) AS lt_cv,
        annual_spend_inr_lakh,
        milk_run_eligible,
        kraljic_hint
    FROM suppliers
)
SELECT
    *,
    ROUND(
        0.40 * (100.0 - on_time_delivery_pct)
        + 0.35 * (reject_pct * 10.0)
        + 0.25 * (lt_cv * 100.0),
        2
    ) AS supplier_risk_index,
    DENSE_RANK() OVER (
        ORDER BY (0.40 * (100.0 - on_time_delivery_pct) + 0.35 * (reject_pct * 10.0) + 0.25 * (lt_cv * 100.0)) DESC
    ) AS risk_rank
FROM sup_calc
ORDER BY risk_rank;

-- QUERY: carrier_scorecard
-- Carrier Performance Scorecard (OTIF, Late, Damage Claim Rate, Cost/Case, Composite Score)
WITH car_agg AS (
    SELECT
        carrier_id,
        carrier_name,
        COUNT(*) AS shipments,
        SUM(shipped_cases) AS total_cases,
        ROUND(100.0 * AVG(on_time), 2) AS on_time_pct,
        ROUND(100.0 * AVG(damage_free), 2) AS damage_free_pct,
        ROUND(100.0 * AVG(otif_pass), 2) AS otif_pct,
        ROUND(AVG(cube_util_pct), 2) AS avg_cube_util_pct,
        ROUND(SUM(base_freight_inr + rush_surcharge_inr) / SUM(shipped_cases), 2) AS freight_per_case_inr,
        ROUND(SUM(freight_claim_inr), 0) AS total_claims_inr,
        ROUND(SUM(rush_surcharge_inr), 0) AS total_rush_inr
    FROM logistics_shipments
    GROUP BY carrier_id, carrier_name
),
norm AS (
    SELECT
        *,
        MIN(freight_per_case_inr) OVER () AS min_cost_case,
        MAX(freight_per_case_inr) OVER () AS max_cost_case
    FROM car_agg
)
SELECT
    carrier_id,
    carrier_name,
    shipments,
    total_cases,
    on_time_pct,
    damage_free_pct,
    otif_pct,
    avg_cube_util_pct,
    freight_per_case_inr,
    total_claims_inr,
    total_rush_inr,
    ROUND(
        0.40 * on_time_pct
        + 0.25 * damage_free_pct
        + 0.20 * (100.0 * (max_cost_case - freight_per_case_inr) / NULLIF(max_cost_case - min_cost_case, 0))
        + 0.15 * avg_cube_util_pct,
        2
    ) AS composite_score
FROM norm
ORDER BY composite_score DESC;

-- QUERY: ptl_rush_freight_spend
-- PTL vs. FTL spend, rush surcharge leakage, and unit freight penalty by RDC
SELECT
    rdc_id,
    rdc_city,
    mode,
    COUNT(*) AS shipments,
    SUM(shipped_cases) AS total_cases,
    ROUND(AVG(cube_util_pct), 2) AS avg_cube_util_pct,
    ROUND(SUM(base_freight_inr), 0) AS base_freight_inr,
    ROUND(SUM(rush_surcharge_inr), 0) AS rush_surcharge_inr,
    ROUND(SUM(base_freight_inr + rush_surcharge_inr), 0) AS total_freight_inr,
    ROUND(SUM(base_freight_inr + rush_surcharge_inr) / SUM(shipped_cases), 2) AS freight_per_case_inr,
    ROUND(100.0 * AVG(is_rush), 2) AS rush_shipment_pct,
    ROUND(100.0 * SUM(rush_surcharge_inr) / SUM(SUM(rush_surcharge_inr)) OVER (), 2) AS share_of_total_rush_pct
FROM logistics_shipments
GROUP BY rdc_id, rdc_city, mode
ORDER BY rdc_id, mode;
