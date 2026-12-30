"""
run_all.py
----------
End-to-end orchestrator for the ApexMotion Appliances Capstone Repository.
  1. Verifies ZERO forbidden OR imports across all src/*.py using Python AST
  2. Executes scripts 01 -> 08 sequentially
  3. Prints a reconciled Executive Master KPI Summary Table
"""

from __future__ import annotations

import ast
import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = ROOT / "src"
RESULTS_DIR = ROOT / "outputs" / "results"

# Forbidden OR solver packages (checked via AST imports, never imported)
FORBIDDEN_PREFIXES = (
    "pulp",
    "pyomo",
    "ortools",
    "gurobi",
    "gurobipy",
    "cvxpy",
    "scipy.optimize",
)

PIPELINE = [
    "01_generate_data.py",
    "02_sql_kpi_layer.py",
    "03_ie_shopfloor_diagnostics.py",
    "04_ops_analysis_and_manager.py",
    "05_supply_chain_and_mrp.py",
    "06_logistics_and_warehouse.py",
    "07_project_planning_pmo.py",
    "08_financial_bridge_and_excel.py",
]


def verify_zero_or() -> None:
    violations: list[str] = []
    for py_file in sorted(SRC_DIR.glob("*.py")):
        tree = ast.parse(py_file.read_text(encoding="utf-8"), filename=str(py_file))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    for bad in FORBIDDEN_PREFIXES:
                        if alias.name == bad or alias.name.startswith(bad + "."):
                            violations.append(f"{py_file.name}:{node.lineno} import {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                mod = node.module or ""
                for bad in FORBIDDEN_PREFIXES:
                    if mod == bad or mod.startswith(bad + "."):
                        violations.append(f"{py_file.name}:{node.lineno} from {mod} import ...")
    if violations:
        raise RuntimeError("ZERO-OR VIOLATION DETECTED:\n" + "\n".join(violations))
    print("[CHECK] Solver-free AST audit PASSED (0 forbidden OR solver imports across src/*.py).")


def print_master_table() -> None:
    m = json.loads((RESULTS_DIR / "master_kpis.json").read_text(encoding="utf-8"))
    ie, ops, sc, lg, pmo, fin = m["ie"], m["ops"], m["sc"], m["log"], m["pmo"], m["finance"]
    opts = fin["options_3yr_inr_lakh"]
    be = fin["sensitivity"]["breakeven"]
    rows = [
        ("IE", "Winding OEE (%)", f"{ie['oee']['baseline_oee_pct']:.1f}%", f"{ie['oee']['post_oee_pct']:.1f}% (assumed target)"),
        ("IE", "Good Output (units/day)", f"{ie['oee']['baseline_good_units_day']:.0f}", f"{ie['oee']['post_good_units_day']:.0f} (assumed target)"),
        ("IE", "SMED Changeover (min)", f"{ie['smed']['internal_before_min']:.1f}", f"{ie['smed']['internal_after_min']:.1f} (assumed target)"),
        ("IE", "RPW Line Balance Eff.", f"{ie['rpw']['baseline_efficiency_pct']:.1f}%", f"{ie['rpw']['rpw_efficiency_pct']:.1f}% (modeled)"),
        ("IE", "VSM Lead Time (days)", f"{ie['vsm']['total_lead_time_before_days']:.1f} d", f"{ie['vsm']['total_lead_time_after_days']:.1f} d (assumed target)"),
        ("BE", "Min Share -> 1,200 u/day", f"OEE {be['oee_at_1200_uday_pct']:.1f}%", f"{be['min_share_1200_uday_pct']:.1f}% of assumed gains"),
        ("BE", "Min Share -> NPV > 0 (WC)", "Whole prog. incl. 75% WC", f"{be['min_share_npv_pos_incl_wc_pct']:.1f}% of assumed gains"),
        ("BE", "Min Share -> NPV > 0 (OpEx)", "Whole prog. excl. WC", f"{be['min_share_npv_pos_ex_wc_pct']:.1f}% of assumed gains"),
        ("BE", "Winding-Only 3Y NPV > 0", "OT+Scrap only, no WC/Log", f"{be['min_share_wind_only_3y_npv_pos_pct']:.1f}% (100% NPV {be['wind_only_3y_npv_100_lakh']:+.2f} L)"),
        ("Fin", "Cost-to-Serve (INR/unit)", f"INR {fin['cts_waterfall_inr_unit']['baseline_total_cts']:.1f}", f"INR {fin['cts_waterfall_inr_unit']['post_total_cts']:.1f} (assumed target)"),
        ("Fin", "Whole Prog. 3Y NPV (80 L)", f"OpEx {fin['opex_split_lakh_yr']['whole_programme_total_lakh_yr']:.2f} L/yr + WC", f"{opts['turnaround_80l']['npv_lakh']:+.1f} L (PB {opts['turnaround_80l']['payback_yrs']:.2f} yr)"),
        ("Fin", "Winding-Only 3Y NPV (80 L)", f"OpEx {fin['opex_split_lakh_yr']['winding_only_total_lakh_yr']:.2f} L/yr (no WC)", f"{opts['winding_only_80l']['npv_lakh']:+.2f} L (PB {opts['winding_only_80l']['payback_yrs']:.2f} yr)"),
        ("Ops", "Dynamic Balance Cpk", f"{ops['spc_capability']['cpk_overall']:.2f}", ">= 1.33 (assumed target)"),
        ("Ops", "FMEA Avg RPN (12 modes)", f"{ops['fmea']['avg_rpn_before']:.1f}", f"{ops['fmea']['avg_rpn_after']:.1f} (assumed target)"),
        ("SC", "WAPE vs. MAPE (Portfolio)", f"MAPE {sc['forecast']['portfolio_mape_pct']:.1f}%", f"WAPE {sc['forecast']['portfolio_wape_pct']:.1f}%"),
        ("SC", "Cash-to-Cash Cycle (days)", f"{sc['c2c_cycle']['c2c_before_days']:.0f} d", f"{sc['c2c_cycle']['c2c_after_days']:.0f} d (assumed target)"),
        ("Log", "Network OTIF (%)", f"{lg['otif']['baseline_otif_pct']:.1f}%", f"{lg['otif']['target_otif_pct']:.1f}% (assumed target)"),
        ("Log", "Outbound Cube Util. (%)", f"{lg['freight']['baseline_cube_util_pct']:.1f}%", f"{lg['freight']['target_cube_util_pct']:.0f}% (assumed target)"),
        ("Log", "ABC Pick Travel (km/day)", f"{lg['slotting']['daily_travel_before_km']:.1f}", f"{lg['slotting']['daily_travel_after_km']:.1f} (assumed target)"),
        ("PMO", "CPM / PERT Duration", f"{pmo['cpm']['deterministic_duration_wk']:.1f} wk", f"PERT {pmo['pert']['expected_duration_wk']:.2f} wk (P<=16w: {pmo['pert']['prob_finish_le_16_wk_pct']:.1f}%)"),
        ("PMO", "Wk-8 EVM (BAC=INR 80.0 L)", f"SPI {pmo['evm']['SPI']:.3f} | CPI {pmo['evm']['CPI']:.3f}", f"EAC INR {pmo['evm']['EAC_lakh']:.2f} L"),
    ]

    print("\n" + "=" * 96)
    print("APEXMOTION APPLIANCES — EXECUTIVE MASTER KPI & SENSITIVITY SUMMARY")
    print("=" * 96)
    print(f"{'Fn':<5s} | {'KPI / Metric':<28s} | {'Baseline':<24s} | {'Target / Projected':<30s}")
    print("-" * 96)
    for fn, kpi, b, t in rows:
        print(f"{fn:<5s} | {kpi:<28s} | {b:<24s} | {t:<30s}")
    print("=" * 96)


def main() -> None:
    verify_zero_or()
    for script in PIPELINE:
        path = SRC_DIR / script
        print(f"\n>>> Running {script} ...")
        res = subprocess.run([sys.executable, str(path)], cwd=str(ROOT), check=False)
        if res.returncode != 0:
            raise RuntimeError(f"Script failed: {script} (exit code {res.returncode})")
    print_master_table()
    print("\n[DONE] Full end-to-end ApexMotion pipeline completed cleanly.")


if __name__ == "__main__":
    main()
