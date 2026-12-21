from services.sql_validator import validate_sql

test_queries = {

    "valid_select":
        "SELECT * FROM shipments",

    "valid_aggregation":
        """
        SELECT country, COUNT(*)
        FROM shipments
        GROUP BY country
        """,

    "invalid_delete":
        "DELETE FROM shipments",

    "invalid_update":
        "UPDATE shipments SET cost = 0",

    "invalid_drop":
        "DROP TABLE shipments",

    "multiple_statements":
        "SELECT * FROM shipments; DROP TABLE shipments",

    "invalid_syntax":
        "SELECT FROM shipments"
}


for name, query in test_queries.items():

    result = validate_sql(query)

    print(f"\nTest: {name}")
    print(f"Valid: {result['valid']}")
    print(f"Reason: {result['reason']}")