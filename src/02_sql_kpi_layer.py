"""
02_sql_kpi_layer.py
-------------------
Loads generated CSV datasets into SQLite (outputs/results/apexmotion.db),
executes all analytical CTE / window-function queries in
sql/01_ops_sc_logistics_kpis.sql, and exports result CSVs.
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
SQL_PATH = ROOT / "sql" / "01_ops_sc_logistics_kpis.sql"
RESULTS_DIR = ROOT / "outputs" / "results"
DB_PATH = RESULTS_DIR / "apexmotion.db"


def parse_named_queries(sql_text: str) -> list[tuple[str, str]]:
    """Splits SQL file by `-- QUERY: <name>` marker comments."""
    pattern = re.compile(r"^--\s*QUERY:\s*([a-zA-Z0-9_]+)\s*$", re.MULTILINE)
    matches = list(pattern.finditer(sql_text))
    queries: list[tuple[str, str]] = []
    for i, m in enumerate(matches):
        name = m.group(1)
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(sql_text)
        body = sql_text[start:end].strip()
        if body:
            queries.append((name, body))
    return queries


def main() -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.exists():
        DB_PATH.unlink()

    table_map = {
        "time_study": "time_study_and_layout.csv",
        "production_logs": "production_logs_90d.csv",
        "smed_fmea": "smed_and_fmea.csv",
        "demand_bom": "bom_mrp_and_demand.csv",
        "suppliers": "suppliers_inbound.csv",
        "logistics_shipments": "logistics_shipments_otif.csv",
        "warehouse_slotting": "warehouse_slotting.csv",
        "project_wbs": "project_wbs_pert_evm.csv",
        "project_risks": "project_risk_register.csv",
    }

    conn = sqlite3.connect(DB_PATH)
    try:
        for table_name, csv_file in table_map.items():
            df = pd.read_csv(DATA_DIR / csv_file)
            df.to_sql(table_name, conn, if_exists="replace", index=False)

        # Helpful indexes for analytical queries
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ship_month ON logistics_shipments(month);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ship_sku ON logistics_shipments(sku_id);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_ship_carrier ON logistics_shipments(carrier_id);")
        conn.execute("CREATE INDEX IF NOT EXISTS idx_prod_shift ON production_logs(shift);")
        conn.commit()

        sql_text = SQL_PATH.read_text(encoding="utf-8")
        queries = parse_named_queries(sql_text)
        print(f"[SQL] Loaded 9 tables into {DB_PATH.name}; executing {len(queries)} KPI queries...")

        for q_name, q_sql in queries:
            res = pd.read_sql_query(q_sql, conn)
            out_path = RESULTS_DIR / f"sql_{q_name}.csv"
            res.to_csv(out_path, index=False)
            print(f"[SQL]  -> {out_path.name:<34s} ({len(res):2d} rows)")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
