"""Evaluate ai_data_assistant.py against reference SQL queries on clean_shipment_pricing."""

from __future__ import annotations

import argparse
import csv
import sys
import time
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

import pandas as pd

TESTS_DIR = Path(__file__).resolve().parent
PYTHON_DIR = TESTS_DIR.parent

if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

try:
    import ai_data_assistant as assistant
except Exception as exc:
    raise SystemExit(f"Could not load ai_data_assistant.py: {exc}") from exc

LOG_FILE = TESTS_DIR / "evaluation_log.csv"
ON_TIME_RATE = (
    "100.0 * SUM(CASE WHEN is_on_time = 'YES' THEN 1 ELSE 0 END) "
    "/ NULLIF(COUNT(is_on_time), 0)"
)


@dataclass(frozen=True)
class EvalCase:
    case_id: int
    group: str
    kind: str  # "scalar" | "top" | "table"
    question: str
    refs: tuple[str, ...]
    tol_abs: float = 0.0
    tol_rel: float = 0.0


def build_cases(table: str) -> list[EvalCase]:
    return [
        EvalCase(1, "Delivery", "scalar", "What is the overall on-time delivery rate?",
                 (f"SELECT {ON_TIME_RATE} FROM {table}",), tol_abs=0.01),
        EvalCase(2, "Delivery", "top", "Which country has the lowest on-time delivery rate?",
                 (f"SELECT country, {ON_TIME_RATE} AS v FROM {table} GROUP BY country ORDER BY v ASC",)),
        EvalCase(3, "Delivery", "top", "Which shipment mode has the highest on-time delivery rate?",
                 (f"SELECT shipment_mode, {ON_TIME_RATE} AS v FROM {table} GROUP BY shipment_mode ORDER BY v DESC",)),
        EvalCase(4, "Delivery", "scalar", "How many shipments were late?",
                 (f"SELECT COUNT(*) FROM {table} WHERE is_on_time = 'NO'",)),
        EvalCase(5, "Delivery", "scalar", "What is the average actual lead time in days?",
                 (f"SELECT AVG(actual_lead_time_days) FROM {table}",), tol_abs=0.05),
        EvalCase(6, "Cost", "scalar", "What is the total freight cost for Ocean shipments?",
                 (f"SELECT SUM(freight_cost_usd) FROM {table} WHERE shipment_mode = 'Ocean'",),
                 tol_abs=0.01, tol_rel=1e-6),
        EvalCase(7, "Cost", "table", "What is the average unit price for each product group?",
                 (f"SELECT product_group, AVG(unit_price) FROM {table} GROUP BY product_group",),
                 tol_abs=0.01),
        EvalCase(8, "Cost", "top", "Which shipment mode has the highest freight cost as a share of shipment value?",
                 (
                     f"SELECT shipment_mode, AVG(freight_pct_of_value) AS v FROM {table} GROUP BY shipment_mode ORDER BY v DESC",
                     f"SELECT shipment_mode, SUM(freight_cost_usd) / NULLIF(SUM(line_item_value), 0) AS v FROM {table} GROUP BY shipment_mode ORDER BY v DESC",
                 )),
        EvalCase(9, "Cost", "scalar", "How many shipments had an order quantity above 10,000 units?",
                 (f"SELECT COUNT(*) FROM {table} WHERE line_item_quantity > 10000",)),
        EvalCase(10, "Cost", "table", "What is the total order value for each product group?",
                 (f"SELECT product_group, SUM(line_item_value) FROM {table} GROUP BY product_group",),
                 tol_abs=0.01, tol_rel=1e-6),
        EvalCase(11, "Vendors", "top", "Which vendor has the highest total order value?",
                 (f"SELECT vendor, SUM(line_item_value) AS v FROM {table} GROUP BY vendor ORDER BY v DESC",)),
        EvalCase(12, "Vendors", "top", "Which vendor has the lowest on-time delivery rate?",
                 (f"SELECT vendor, {ON_TIME_RATE} AS v FROM {table} GROUP BY vendor ORDER BY v ASC",)),
        EvalCase(13, "Vendors", "scalar", "How many different vendors are there?",
                 (f"SELECT COUNT(DISTINCT vendor) FROM {table}",)),
        EvalCase(14, "Vendors", "scalar", "How many shipments went to Kenya?",
                 (f"SELECT COUNT(*) FROM {table} WHERE country = 'Kenya'",)),
        EvalCase(15, "Delivery", "scalar", "How many orders were sent to vendors in 2015?",
                 (f"SELECT COUNT(*) FROM {table} WHERE EXTRACT(YEAR FROM po_sent_to_vendor_date) = 2015",)),
    ]


# ---------------------------------------------------------------------------
# Assistant adapter
# ---------------------------------------------------------------------------

class AssistantAdapter:
    def __init__(self, module: Any) -> None:
        self.module = module
        self.table = getattr(module, "TABLE_NAME", "clean_shipment_pricing")
        self.model = getattr(module, "MODEL", "unknown")

    def schema(self) -> str:
        return self.module.get_table_schema(self.table)

    def generate_sql(self, question: str, schema: str) -> str:
        for attempt in range(2):
            try:
                return self.module.generate_sql(question, schema)
            except Exception as exc:
                msg = str(exc)
                if attempt == 0 and ("429" in msg or "RESOURCE_EXHAUSTED" in msg):
                    print("      rate limit hit; waiting 65s for one retry...")
                    time.sleep(65)
                    continue
                raise

    def validate_sql(self, sql: str) -> tuple[bool, str]:
        result = self.module.validate_sql(sql)
        if isinstance(result, dict):
            return bool(result.get("valid")), str(result.get("reason") or "")
        allowed, reason = result
        return bool(allowed), str(reason or "")

    def run_sql(self, sql: str) -> pd.DataFrame:
        outcome = self.module.execute_query(sql)
        if not outcome.get("success"):
            raise RuntimeError(outcome.get("error") or "query failed")
        data = outcome.get("data")
        df = data if isinstance(data, pd.DataFrame) else pd.DataFrame(data)
        return normalize_numbers(df)


# ---------------------------------------------------------------------------
# Grading helpers
# ---------------------------------------------------------------------------

def normalize_numbers(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    for col in out.columns:
        if out[col].dtype == object:
            non_null = out[col].dropna()
            if len(non_null) and all(isinstance(v, (Decimal, int, float)) for v in non_null):
                out[col] = out[col].astype(float)
    return out


def split_columns(df: pd.DataFrame) -> tuple[list[str], list[str]]:
    numeric = [c for c in df.columns if pd.api.types.is_numeric_dtype(df[c])]
    labels = [c for c in df.columns if c not in numeric]
    return labels, numeric


def is_close(got: float, want: float, case: EvalCase) -> bool:
    tol = max(case.tol_abs, case.tol_rel * abs(want), 1e-9)
    return abs(got - want) <= tol


def fmt_num(value: float) -> str:
    return f"{value:,.2f}".rstrip("0").rstrip(".")


def compare_scalar(case: EvalCase, ref: pd.DataFrame, got: pd.DataFrame) -> tuple[bool, str, str]:
    want = float(ref.iloc[0, 0])
    _, numeric = split_columns(got)
    if got.empty or not numeric:
        return False, fmt_num(want), "no number returned"
    if len(got) != 1:
        return False, fmt_num(want), f"{len(got)} rows instead of 1"
    value = float(got[numeric[0]].iloc[0])
    return is_close(value, want, case), fmt_num(want), fmt_num(value)


def compare_top(ref: pd.DataFrame, got: pd.DataFrame) -> tuple[bool, str, str]:
    label_col, value_col = ref.columns[0], ref.columns[1]
    clean_ref = ref.dropna(subset=[value_col])
    best = clean_ref[value_col].iloc[0]
    winners = [str(x) for x in clean_ref.loc[(clean_ref[value_col] - best).abs() < 1e-9, label_col]]
    labels, _ = split_columns(got)
    if got.empty or not labels:
        return False, " / ".join(winners), "no category returned"
    first = str(got[labels[0]].iloc[0])
    matched = first.strip().lower() in {w.strip().lower() for w in winners}
    return matched, " / ".join(winners), first


def compare_table(case: EvalCase, ref: pd.DataFrame, got: pd.DataFrame) -> tuple[bool, str, str]:
    label_col, value_col = ref.columns[0], ref.columns[1]
    want = {str(k).strip().lower(): float(v) for k, v in zip(ref[label_col], ref[value_col]) if pd.notna(v)}
    labels, numeric = split_columns(got)
    if got.empty or not labels or not numeric:
        return False, f"{len(want)} groups", "no label and number returned"
    have = {str(k).strip().lower(): float(v) for k, v in zip(got[labels[0]], got[numeric[0]]) if pd.notna(v)}
    if set(have) != set(want):
        return False, f"{len(want)} groups", f"{len(have)} groups (mismatch)"
    diffs = [k for k in want if not is_close(have[k], want[k], case)]
    status = "all values match" if not diffs else f"differs for {', '.join(diffs[:2])}"
    return not diffs, f"{len(want)} groups", status


def grade_case(case: EvalCase, ref: pd.DataFrame, got: pd.DataFrame) -> tuple[bool, str, str]:
    if case.kind == "scalar":
        return compare_scalar(case, ref, got)
    if case.kind == "top":
        return compare_top(ref, got)
    return compare_table(case, ref, got)


# ---------------------------------------------------------------------------
# Runner & reporting
# ---------------------------------------------------------------------------

def first_line(exc: Exception) -> str:
    return str(exc).strip().splitlines()[0][:160]


def evaluate_case(case: EvalCase, adapter: AssistantAdapter, schema: str) -> dict[str, str]:
    row = {
        "id": str(case.case_id),
        "group": case.group,
        "question": case.question,
        "outcome": "",
        "expected": "",
        "got": "",
        "sql": "",
    }

    try:
        refs = [adapter.run_sql(sql) for sql in case.refs]
    except Exception as exc:
        row["outcome"] = "skipped"
        row["got"] = f"reference query failed: {first_line(exc)}"
        return row

    row["expected"] = grade_case(case, refs[0], pd.DataFrame())[1]

    try:
        sql = adapter.generate_sql(case.question, schema)
        row["sql"] = " ".join(sql.split())
    except Exception as exc:
        row["outcome"] = "error"
        row["got"] = first_line(exc)
        return row

    allowed, reason = adapter.validate_sql(sql)
    if not allowed:
        row["outcome"] = "blocked"
        row["got"] = reason
        return row

    try:
        got = adapter.run_sql(sql)
    except Exception as exc:
        row["outcome"] = "error"
        row["got"] = first_line(exc)
        return row

    verdicts = [grade_case(case, ref, got) for ref in refs]
    ok, expected, actual = next((v for v in verdicts if v[0]), verdicts[0])
    row["outcome"] = "correct" if ok else "wrong"
    row["expected"] = expected
    row["got"] = actual
    return row


def print_summary(records: list[dict[str, str]]) -> None:
    scored = [r for r in records if r["outcome"] != "skipped"]
    correct = sum(r["outcome"] == "correct" for r in scored)
    counts = {k: sum(r["outcome"] == k for r in records) for k in ("wrong", "blocked", "error", "skipped")}

    print("\n" + "=" * 60)
    if scored:
        print(f"Correct: {correct} of {len(scored)} ({100 * correct / len(scored):.0f}%)")
    print(
        f"Wrong: {counts['wrong']} | Blocked by the SQL check: {counts['blocked']} | "
        f"Errors: {counts['error']} | Skipped: {counts['skipped']}"
    )
    for group in dict.fromkeys(r["group"] for r in scored):
        in_group = [r for r in scored if r["group"] == group]
        print(f"  {group:<9} {sum(r['outcome'] == 'correct' for r in in_group)} of {len(in_group)}")
    print("A small test set: one miss moves the score by several points, so treat it as a guide, not a grade.")


def append_log(records: list[dict[str, str]], model: str) -> None:
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    new_file = not LOG_FILE.exists()
    run_at = datetime.now().strftime("%Y-%m-%d %H:%M")
    with open(LOG_FILE, "a", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if new_file:
            writer.writerow(["run_at", "model", "id", "group", "question", "outcome", "expected", "got", "sql"])
        for r in records:
            writer.writerow([run_at, model, r["id"], r["group"], r["question"], r["outcome"], r["expected"], r["got"], r["sql"]])


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Score the AI data assistant on test questions.")
    parser.add_argument("--delay", type=float, default=7.0, help="seconds to wait between questions (default 7)")
    parser.add_argument("--limit", type=int, help="only run the first N questions")
    parser.add_argument("--only", help="comma-separated question numbers, e.g. 2,7,12")
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    adapter = AssistantAdapter(assistant)
    cases = build_cases(adapter.table)

    if args.only:
        wanted = {int(x) for x in args.only.split(",")}
        cases = [c for c in cases if c.case_id in wanted]
    if args.limit:
        cases = cases[: args.limit]

    print(
        f"Testing the assistant ({adapter.model}) on {len(cases)} questions. "
        "Reference answers come from your database; the assistant is never shown them.\n"
    )
    schema = adapter.schema()

    records: list[dict[str, str]] = []
    for idx, case in enumerate(cases):
        record = evaluate_case(case, adapter, schema)
        records.append(record)
        line = f"{int(record['id']):>2} [{record['group']:<8}] {record['outcome'].upper():<8} {record['question']}"
        if record["outcome"] != "correct":
            line += f"\n      expected: {record['expected'] or '-'} | got: {record['got'] or '-'}"
        print(line)
        if idx < len(cases) - 1 and args.delay and record["outcome"] != "skipped":
            time.sleep(args.delay)

    print_summary(records)
    append_log(records, adapter.model)
    print(f"Saved to {LOG_FILE}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())