"""Inspect distinct values in is_on_time (and related delivery columns) on clean_shipment_pricing."""

from pathlib import Path
import sys
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import text

# Ensure repo root / python folder imports work regardless of cwd
PROJECT_ROOT = Path(__file__).resolve().parent.parent if Path(__file__).resolve().parent.name == "python" else Path(__file__).resolve().parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

load_dotenv(PROJECT_ROOT / ".env", override=False)

from services.database_service import get_engine  # noqa: E402

TABLE = "clean_shipment_pricing"


def main() -> None:
    engine = get_engine()

    sql_distinct = text(f"""
        SELECT
            is_on_time,
            COUNT(*) AS row_count,
            ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS pct
        FROM {TABLE}
        GROUP BY is_on_time
        ORDER BY row_count DESC;
    """)

    sql_modes = text(f"""
        SELECT
            shipment_mode,
            is_on_time,
            COUNT(*) AS row_count
        FROM {TABLE}
        GROUP BY shipment_mode, is_on_time
        ORDER BY shipment_mode, row_count DESC;
    """)

    with engine.connect() as conn:
        conn.exec_driver_sql("SET TRANSACTION READ ONLY")
        dist_df = pd.read_sql(sql_distinct, conn)
        mode_df = pd.read_sql(sql_modes, conn)

    print("=== is_on_time value distribution ===")
    print(dist_df.to_string(index=False))

    print("\n=== shipment_mode x is_on_time (helps explain Q3: Air vs Air Charter) ===")
    print(mode_df.to_string(index=False))


if __name__ == "__main__":
    main()