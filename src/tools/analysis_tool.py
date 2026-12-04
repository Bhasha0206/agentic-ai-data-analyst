
import sqlite3
from pathlib import Path

import pandas as pd


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DB_PATH = PROJECT_ROOT / "data" / "processed" / "novamart.db"


def load_data(query: str) -> pd.DataFrame:
    """Load query results from the NovaMart database into a DataFrame."""

    connection = sqlite3.connect(
        f"file:{DB_PATH.as_posix()}?mode=ro",
        uri=True
    )

    try:
        return pd.read_sql_query(query, connection)
    finally:
        connection.close()


def get_sales_summary() -> dict:
    """Return overall sales metrics for completed orders."""

    query = """
        SELECT
            COUNT(DISTINCT o.order_id) AS completed_orders,
            COUNT(DISTINCT o.customer_id) AS unique_customers,
            COALESCE(SUM(oi.quantity * oi.unit_price), 0) AS total_revenue
        FROM orders o
        LEFT JOIN order_items oi
            ON o.order_id = oi.order_id
        WHERE o.status = 'completed'
    """

    try:
        df = load_data(query)

        completed_orders = int(df.iloc[0]["completed_orders"])
        unique_customers = int(df.iloc[0]["unique_customers"])
        total_revenue = float(df.iloc[0]["total_revenue"])

        average_order_value = (
            total_revenue / completed_orders
            if completed_orders > 0
            else 0
        )

        return {
            "success": True,
            "metrics": {
                "completed_orders": completed_orders,
                "unique_customers": unique_customers,
                "total_revenue": round(total_revenue, 2),
                "average_order_value": round(average_order_value, 2),
            },
        }

    except (sqlite3.Error, pd.errors.DatabaseError, ValueError) as error:
        return {"success": False, "error": str(error)}


def get_revenue_by_country() -> dict:
    """Calculate completed-order revenue for each customer country."""

    query = """
        SELECT
            c.country,
            SUM(oi.quantity * oi.unit_price) AS revenue
        FROM orders o
        JOIN customers c
            ON o.customer_id = c.customer_id
        JOIN order_items oi
            ON o.order_id = oi.order_id
        WHERE o.status = 'completed'
        GROUP BY c.country
        ORDER BY revenue DESC
    """

    try:
        df = load_data(query)

        records = df.round({"revenue": 2}).to_dict(orient="records")

        return {
            "success": True,
            "row_count": len(records),
            "results": records,
        }

    except (sqlite3.Error, pd.errors.DatabaseError) as error:
        return {"success": False, "error": str(error)}


def get_top_products(limit: int = 5) -> dict:
    """Return the highest-revenue products from completed orders."""

    if not isinstance(limit, int) or isinstance(limit, bool) or not 1 <= limit <= 20:
        return {
            "success": False,
            "error": "Limit must be an integer between 1 and 20.",
        }

    query = """
        SELECT
            p.product_name,
            p.category,
            SUM(oi.quantity) AS units_sold,
            SUM(oi.quantity * oi.unit_price) AS revenue
        FROM order_items oi
        JOIN orders o
            ON oi.order_id = o.order_id
        JOIN products p
            ON oi.product_id = p.product_id
        WHERE o.status = 'completed'
        GROUP BY p.product_id, p.product_name, p.category
        ORDER BY revenue DESC
        LIMIT ?
    """

    try:
        connection = sqlite3.connect(
            f"file:{DB_PATH.as_posix()}?mode=ro",
            uri=True
        )

        try:
            df = pd.read_sql_query(query, connection, params=(limit,))
        finally:
            connection.close()

        df["revenue"] = df["revenue"].round(2)

        records = df.to_dict(orient="records")

        return {
            "success": True,
            "row_count": len(records),
            "results": records,
        }

    except (sqlite3.Error, pd.errors.DatabaseError) as error:
        return {"success": False, "error": str(error)}


def get_monthly_revenue() -> dict:
    """Calculate completed-order revenue grouped by calendar month."""

    query = """
        SELECT
            strftime('%Y-%m', o.order_date) AS month,
            SUM(oi.quantity * oi.unit_price) AS revenue
        FROM orders o
        JOIN order_items oi
            ON o.order_id = oi.order_id
        WHERE o.status = 'completed'
        GROUP BY month
        ORDER BY month
    """

    try:
        df = load_data(query)

        df["revenue"] = df["revenue"].round(2)

        records = df.to_dict(orient="records")

        return {
            "success": True,
            "row_count": len(records),
            "results": records,
        }

    except (sqlite3.Error, pd.errors.DatabaseError) as error:
        return {"success": False, "error": str(error)}


if __name__ == "__main__":
    print("\n--- SALES SUMMARY ---")
    print(get_sales_summary())

    print("\n--- REVENUE BY COUNTRY ---")
    print(get_revenue_by_country())

    print("\n--- TOP 5 PRODUCTS ---")
    print(get_top_products())

    print("\n--- MONTHLY REVENUE ---")
    print(get_monthly_revenue())
