
import sqlite3
import re
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "data" / "processed" / "novamart.db"

ALLOWED_TABLES = {
    "customers",
    "products",
    "orders",
    "order_items",
}

MAX_ROWS = 100
MAX_QUERY_STEPS = 1_000_000
PROGRESS_CHECK_INTERVAL = 1_000


def sql_authorizer(action, arg1, arg2, database_name, trigger_name):
    """Allow only read operations on approved tables."""

    if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_RECURSIVE):
        return sqlite3.SQLITE_OK

    if action == sqlite3.SQLITE_READ:
        if arg1 and arg1.lower() in ALLOWED_TABLES:
            return sqlite3.SQLITE_OK
        return sqlite3.SQLITE_DENY

    if action == sqlite3.SQLITE_FUNCTION:
        return sqlite3.SQLITE_OK

    return sqlite3.SQLITE_DENY


def execute_sql(query: str) -> dict:
    """Execute a restricted, read-only SQL query against NovaMart."""

    query = query.strip()

    if not query:
        return {"success": False, "error": "Query cannot be empty."}

    if not re.match(r"^SELECT\b", query, re.IGNORECASE):
        return {
            "success": False,
            "error": "Only SELECT queries are allowed."
        }

    cleaned_query = query.rstrip().rstrip(";")

    if ";" in cleaned_query:
        return {
            "success": False,
            "error": "Multiple SQL statements are not allowed."
        }

    if "--" in query or "/*" in query or "*/" in query:
        return {
            "success": False,
            "error": "SQL comments are not allowed."
        }

    connection = None

    try:
        connection = sqlite3.connect(
            f"file:{DB_PATH.as_posix()}?mode=ro",
            uri=True
        )

        connection.row_factory = sqlite3.Row

        # Database-level read restrictions.
        connection.set_authorizer(sql_authorizer)

        # Limit the number of SQLite virtual machine instructions.
        progress_calls = 0

        def query_limit():
            nonlocal progress_calls
            progress_calls += 1

            executed_steps = progress_calls * PROGRESS_CHECK_INTERVAL

            if executed_steps >= MAX_QUERY_STEPS:
                return 1

            return 0

        connection.set_progress_handler(
            query_limit,
            PROGRESS_CHECK_INTERVAL
        )

        cursor = connection.execute(cleaned_query)

        rows = cursor.fetchmany(MAX_ROWS + 1)

        if len(rows) > MAX_ROWS:
            rows = rows[:MAX_ROWS]

        result = [dict(row) for row in rows]

        return {
            "success": True,
            "row_count": len(result),
            "results": result,
        }

    except sqlite3.Error as error:
        error_message = str(error)

        if "interrupted" in error_message.lower():
            error_message = "Query exceeded the execution limit."

        return {
            "success": False,
            "error": error_message
        }

    finally:
        if connection is not None:
            connection.close()


if __name__ == "__main__":
    test_query = """
        SELECT status, COUNT(*) AS order_count
        FROM orders
        GROUP BY status
    """

    print(execute_sql(test_query))
