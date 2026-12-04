
import unittest

from src.tools.sql_tool import execute_sql


class TestSQLTool(unittest.TestCase):

    def test_valid_select_query(self):
        result = execute_sql(
            "SELECT COUNT(*) AS total FROM customers"
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["results"][0]["total"], 200)

    def test_valid_join_query(self):
        result = execute_sql("""
            SELECT c.country, COUNT(*) AS total_orders
            FROM customers c
            JOIN orders o ON c.customer_id = o.customer_id
            GROUP BY c.country
        """)

        self.assertTrue(result["success"])
        self.assertGreater(result["row_count"], 0)

    def test_delete_is_rejected(self):
        result = execute_sql("DELETE FROM customers")

        self.assertFalse(result["success"])

    def test_update_is_rejected(self):
        result = execute_sql(
            "UPDATE customers SET city = 'Berlin'"
        )

        self.assertFalse(result["success"])

    def test_insert_is_rejected(self):
        result = execute_sql("""
            INSERT INTO customers
            VALUES (999, 'Test', 'Berlin', 'Germany', '2025-01-01')
        """)

        self.assertFalse(result["success"])

    def test_unknown_table_is_rejected(self):
        result = execute_sql(
            "SELECT * FROM confidential_data"
        )

        self.assertFalse(result["success"])

    def test_multiple_statements_are_rejected(self):
        result = execute_sql(
            "SELECT * FROM customers; SELECT * FROM orders"
        )

        self.assertFalse(result["success"])

    def test_sql_comments_are_rejected(self):
        result = execute_sql(
            "SELECT * FROM customers -- comment"
        )

        self.assertFalse(result["success"])

    def test_empty_query_is_rejected(self):
        result = execute_sql("")

        self.assertFalse(result["success"])

    def test_system_table_access_is_rejected(self):
        result = execute_sql(
            "SELECT name FROM sqlite_master"
        )

        self.assertFalse(result["success"])

    def test_nested_system_table_access_is_rejected(self):
        result = execute_sql("""
            SELECT customer_id
            FROM customers
            WHERE customer_id IN (
                SELECT name FROM sqlite_master
            )
        """)

        self.assertFalse(result["success"])

    def test_expensive_query_is_interrupted(self):
        query = """
            SELECT COUNT(*)
            FROM customers AS a
            CROSS JOIN customers AS b
            CROSS JOIN customers AS c
            CROSS JOIN customers AS d
        """

        result = execute_sql(query)

        self.assertFalse(result["success"])
        self.assertIn(
            "execution limit",
            result["error"].lower()
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
