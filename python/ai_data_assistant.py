import re
from pathlib import Path
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import text

# ENVIRONMENT CONFIGURATION
BASE_DIR = Path(__file__).resolve().parent
ENV_PATH = BASE_DIR / ".env"
if not ENV_PATH.exists():
    ENV_PATH = BASE_DIR.parent / ".env"

load_dotenv(dotenv_path=ENV_PATH, override=False)

from services.database_service import get_engine
from services.gemini_service import generate_response
from services.sql_validator import validate_sql

engine = get_engine()
TABLE_NAME = "clean_shipment_pricing"

LOW_CARDINALITY_COLS = (
    "is_on_time",
    "shipment_mode",
    "product_group",
    "country",
)


def get_table_schema(table_name: str) -> str:
    query = text("""
        SELECT column_name, data_type
        FROM information_schema.columns
        WHERE table_name = :table_name
        ORDER BY ordinal_position;
    """)
    with engine.connect() as conn:
        result = conn.execute(query, {"table_name": table_name})
        columns = result.fetchall()

    schema_lines = [f"  - {col} ({dtype})" for col, dtype in columns]
    hints: list[str] = []

    col_names = {col for col, _ in columns}
    with engine.connect() as conn:
        conn.exec_driver_sql("SET TRANSACTION READ ONLY")
        for col in LOW_CARDINALITY_COLS:
            if col not in col_names:
                continue
            rows = conn.execute(
                text(
                    f"SELECT DISTINCT {col} FROM {table_name} "
                    f"WHERE {col} IS NOT NULL ORDER BY {col} LIMIT 25;"
                )
            ).fetchall()
            values = [str(r[0]) for r in rows]
            if values:
                hints.append(f"  - {col}: {', '.join(values)} (NULLs also exist)")

    hint_block = "\nSample values:\n" + "\n".join(hints) if hints else ""
    return f"Table: {table_name}\nColumns:\n" + "\n".join(schema_lines) + hint_block


def generate_sql(question, schema, context=None):
    conversation_context = context or "No previous conversation."

    prompt = f"""
                You are a PostgreSQL expert and supply chain data analyst.

                Database schema:
                {schema}

                Previous conversation:
                {conversation_context}

                Current question:
                {question}

                Rules:
                - Generate one PostgreSQL SELECT query.
                - Use only columns and exact values present in the schema and sample values.
                - For is_on_time, use 'YES' for on-time and 'NO' for late (never boolean TRUE/FALSE or lowercase).
                - For on-time delivery rate (percentage 0-100), use:
                100.0 * SUM(CASE WHEN is_on_time = 'YES' THEN 1 ELSE 0 END) / NULLIF(COUNT(is_on_time), 0)
                Do NOT use COUNT(*) in the denominator because NULL rows must be excluded.
                - Resolve references using previous conversation when relevant.
                - Do not generate INSERT, UPDATE, DELETE, DROP, or other data-modification statements.
                - Add LIMIT 20 for ordinary multi-row result queries (omit for single scalar aggregates).
                - Return SQL only, without markdown formatting.

                Examples:
                Q: What is the overall on-time delivery rate?
                SQL: SELECT 100.0 * SUM(CASE WHEN is_on_time = 'YES' THEN 1 ELSE 0 END) / NULLIF(COUNT(is_on_time), 0) AS on_time_rate FROM clean_shipment_pricing;

                Q: How many shipments were late?
                SQL: SELECT COUNT(*) AS late_shipments FROM clean_shipment_pricing WHERE is_on_time = 'NO';
            """

    sql = generate_response(prompt)
    sql = re.sub(
        r"^```(?:sql)?\s*|\s*```$",
        "",
        sql.strip(),
        flags=re.IGNORECASE | re.MULTILINE,
    ).strip()
    return sql


def execute_query(query):
    validation = validate_sql(query)
    if not validation["valid"]:
        return {
            "success": False,
            "data": None,
            "error": validation["reason"],
        }

    try:
        cleaned = query.strip().rstrip(";")
        limited_query = f"""
        SELECT *
        FROM ({cleaned}) AS validated_query
        LIMIT 1000
        """
        with engine.connect() as connection:
            connection.exec_driver_sql("SET TRANSACTION READ ONLY")
            result = pd.read_sql(text(limited_query), connection)

        return {
            "success": True,
            "data": result,
            "error": None,
        }
    except Exception as error:
        return {
            "success": False,
            "data": None,
            "error": str(error),
        }


def summarize_result(question: str, result_df: pd.DataFrame) -> str:
    if result_df.empty:
        return "No results found for that question."

    result_text = result_df.head(20).to_string(index=False)
    prompt = f"""
                You are a supply chain data analyst.

                Answer the user's question in 2-3 plain-English sentences.
                Use only the information present in the query results.
                Do not invent figures or make unsupported assumptions.

                User question:
                {question}

                Query results:
                {result_text}
            """
    return generate_response(prompt)


def ask(question: str, context=None, verbose: bool = True) -> dict:
    try:
        schema = get_table_schema(TABLE_NAME)
        sql = generate_sql(question=question, schema=schema, context=context)
        validation = validate_sql(sql)

        if not validation["valid"]:
            return {
                "question": question,
                "sql": sql,
                "valid": False,
                "answer": None,
                "result": None,
                "error": validation["reason"],
            }

        query_result = execute_query(sql)
        if not query_result["success"]:
            return {
                "question": question,
                "sql": sql,
                "valid": True,
                "answer": None,
                "result": None,
                "error": query_result["error"],
            }

        result_df = query_result["data"]
        answer = summarize_result(question, result_df)

        response = {
            "question": question,
            "sql": sql,
            "valid": True,
            "answer": answer,
            "result": result_df,
            "error": None,
        }

        if verbose:
            print(f"\nGenerated SQL:\n{sql}")
            print(f"\nAnswer:\n{answer}")
            print("\nQuery results:")
            print(result_df.head(10))

        return response

    except Exception as error:
        if verbose:
            print(f"Assistant error: {error}")
        return {
            "question": question,
            "sql": None,
            "valid": False,
            "answer": None,
            "result": None,
            "error": str(error),
        }


if __name__ == "__main__":
    print("Supply Chain Data Assistant — ask a question in plain English.")
    print("Type 'quit' to exit.\n")
    print("Example: 'Which vendor has the worst on-time delivery rate in Nigeria?'\n")

    while True:
        user_question = input("Your question: ").strip()
        if user_question.lower() in ("quit", "exit"):
            break
        if not user_question:
            continue
        try:
            ask(user_question)
        except Exception as e:
            print(f"Error: {e}")
        print("-" * 60)