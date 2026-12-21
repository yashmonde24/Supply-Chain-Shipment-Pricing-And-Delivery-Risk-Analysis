import sqlglot
from sqlglot import exp



# SQL validation configuration
ALLOWED_STATEMENTS = {
    "SELECT"
}

FORBIDDEN_EXPRESSIONS = (
    exp.Insert,
    exp.Update,
    exp.Delete,
    exp.Drop,
    exp.Create,
    exp.Alter,
    exp.TruncateTable,
    exp.Command,
)


# SQL validation
def validate_sql(query: str):

    if not query or not query.strip():

        return {
            "valid": False,
            "reason": "Empty SQL query."
        }

    try:

        statements = sqlglot.parse(
            query,
            read="postgres"
        )

        statements = [
            statement
            for statement in statements
            if statement is not None
        ]

        # Only one SQL statement is allowed
        if len(statements) != 1:

            return {
                "valid": False,
                "reason": "Only one SQL statement is allowed."
            }

        statement = statements[0]

        # Only SELECT queries
        if not isinstance(statement, exp.Select):

            return {
                "valid": False,
                "reason": "Only SELECT queries are permitted."
            }

        # Check forbidden expressions
        for expression in FORBIDDEN_EXPRESSIONS:

            if statement.find(expression):

                return {
                    "valid": False,
                    "reason": (
                        f"Forbidden SQL operation: "
                        f"{expression.__name__}"
                    )
                }

        # Reject SELECT INTO
        if statement.find(exp.Into):

            return {
                "valid": False,
                "reason": "SELECT INTO is not permitted."
            }

        # Reject SELECT FOR UPDATE / locking
        if statement.args.get("locks"):

            return {
                "valid": False,
                "reason": "Locking queries are not permitted."
            }

        return {
            "valid": True,
            "reason": None
        }

    except Exception as error:

        return {
            "valid": False,
            "reason": f"Invalid SQL syntax: {error}"
        }