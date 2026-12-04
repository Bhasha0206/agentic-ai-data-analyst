
import unittest

from pathlib import Path

from src.tools.chart_tool import (
    CHART_DIR,
    create_monthly_revenue_chart,
    create_country_revenue_chart,
    create_top_products_chart,
)


class TestChartTool(unittest.TestCase):

    def setUp(self):
        CHART_DIR.mkdir(parents=True, exist_ok=True)

    def test_monthly_revenue_chart(self):
        result = create_monthly_revenue_chart()

        self.assertTrue(result["success"])
        self.assertEqual(result["chart_type"], "line")
        self.assertTrue(Path(result["chart"]).exists())
        self.assertGreater(Path(result["chart"]).stat().st_size, 0)

    def test_country_revenue_chart(self):
        result = create_country_revenue_chart()

        self.assertTrue(result["success"])
        self.assertEqual(result["chart_type"], "bar")
        self.assertTrue(Path(result["chart"]).exists())
        self.assertGreater(Path(result["chart"]).stat().st_size, 0)

    def test_top_products_chart(self):
        result = create_top_products_chart()

        self.assertTrue(result["success"])
        self.assertEqual(result["chart_type"], "horizontal_bar")
        self.assertTrue(Path(result["chart"]).exists())
        self.assertGreater(Path(result["chart"]).stat().st_size, 0)

    def test_top_products_chart_custom_limit(self):
        result = create_top_products_chart(limit=3)

        self.assertTrue(result["success"])
        self.assertTrue(Path(result["chart"]).exists())

    def test_top_products_chart_invalid_limit(self):
        result = create_top_products_chart(limit=25)

        self.assertFalse(result["success"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
