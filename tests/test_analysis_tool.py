
import unittest

from src.tools.analysis_tool import (
    get_sales_summary,
    get_revenue_by_country,
    get_top_products,
    get_monthly_revenue,
)


class TestAnalysisTool(unittest.TestCase):

    def test_sales_summary(self):
        result = get_sales_summary()

        self.assertTrue(result["success"])

        metrics = result["metrics"]

        self.assertEqual(metrics["completed_orders"], 284)
        self.assertEqual(metrics["unique_customers"], 151)
        self.assertAlmostEqual(metrics["total_revenue"], 249728.60, places=2)
        self.assertAlmostEqual(metrics["average_order_value"], 879.33, places=2)

    def test_revenue_by_country(self):
        result = get_revenue_by_country()

        self.assertTrue(result["success"])
        self.assertEqual(result["row_count"], 6)

        countries = result["results"]

        self.assertEqual(countries[0]["country"], "Germany")
        self.assertAlmostEqual(
            countries[0]["revenue"], 146724.60, places=2
        )

        revenues = [item["revenue"] for item in countries]

        self.assertEqual(revenues, sorted(revenues, reverse=True))

    def test_top_products(self):
        result = get_top_products()

        self.assertTrue(result["success"])
        self.assertEqual(result["row_count"], 5)

        products = result["results"]

        self.assertEqual(
            products[0]["product_name"],
            "Laptop Model 22"
        )

        self.assertAlmostEqual(
            products[0]["revenue"], 69829.29, places=2
        )

    def test_top_products_custom_limit(self):
        result = get_top_products(limit=3)

        self.assertTrue(result["success"])
        self.assertEqual(result["row_count"], 3)

    def test_top_products_invalid_limit(self):
        invalid_limits = [0, -1, 21, 1.5, "5", True]

        for limit in invalid_limits:
            with self.subTest(limit=limit):
                result = get_top_products(limit=limit)

                self.assertFalse(result["success"])

    def test_monthly_revenue(self):
        result = get_monthly_revenue()

        self.assertTrue(result["success"])
        self.assertEqual(result["row_count"], 24)

        months = [item["month"] for item in result["results"]]

        self.assertEqual(months, sorted(months))
        self.assertEqual(months[0], "2024-01")
        self.assertEqual(months[-1], "2025-12")

    def test_country_revenue_matches_total_revenue(self):
        country_result = get_revenue_by_country()
        summary_result = get_sales_summary()

        self.assertTrue(country_result["success"])
        self.assertTrue(summary_result["success"])

        country_total = sum(
            item["revenue"]
            for item in country_result["results"]
        )

        total_revenue = summary_result["metrics"]["total_revenue"]

        self.assertAlmostEqual(
            country_total,
            total_revenue,
            places=2
        )

    def test_monthly_revenue_matches_total_revenue(self):
        monthly_result = get_monthly_revenue()
        summary_result = get_sales_summary()

        self.assertTrue(monthly_result["success"])
        self.assertTrue(summary_result["success"])

        monthly_total = sum(
            item["revenue"]
            for item in monthly_result["results"]
        )

        total_revenue = summary_result["metrics"]["total_revenue"]

        self.assertAlmostEqual(
            monthly_total,
            total_revenue,
            places=2
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
