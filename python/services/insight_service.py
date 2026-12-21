# This module will explain the generated SQL query without making another Gemini API call.
import sqlglot
from sqlglot import exp


def explain_sql(query):

    if not query:
        return "No SQL query is available."

    try:
        parsed = sqlglot.parse_one(
            query,
            read="postgres"
        )

        explanation = []

        # Selected columns
        select_columns = parsed.expressions

        selected = [
            column.sql(dialect="postgres")
            for column in select_columns
        ]

        explanation.append(
            f"**Selected fields:** {', '.join(selected)}"
        )

        # Tables
        tables = [
            table.name
            for table in parsed.find_all(exp.Table)
        ]

        if tables:
            explanation.append(
                f"**Source tables:** {', '.join(tables)}"
            )

        # Filters
        where_clause = parsed.args.get("where")

        if where_clause:
            explanation.append(
                f"**Filtering condition:** "
                f"`{where_clause.this.sql(dialect='postgres')}`"
            )

        # Grouping
        group_clause = parsed.args.get("group")

        if group_clause:
            explanation.append(
                "**Grouping:** Results are grouped by "
                + ", ".join(
                    item.sql(dialect="postgres")
                    for item in group_clause.expressions
                )
            )

        # Sorting
        order_clause = parsed.args.get("order")

        if order_clause:
            explanation.append(
                "**Sorting:** Results are ordered by "
                + ", ".join(
                    item.sql(dialect="postgres")
                    for item in order_clause.expressions
                )
            )

        # Limit
        limit_clause = parsed.args.get("limit")

        if limit_clause:
            explanation.append(
                f"**Result limit:** "
                f"{limit_clause.sql(dialect='postgres')}"
            )

        return "\n\n".join(explanation)

    except Exception as error:

        return f"Unable to explain SQL query: {error}"