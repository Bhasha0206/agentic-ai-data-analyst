
import unittest

from pathlib import Path
from unittest.mock import patch

from src.agent.agent import run_agent, execute_tool
from src.tools.chart_tool import CHART_DIR


class TestAgentCharts(unittest.TestCase):

    def test_country_chart_tool_execution(self):
        result = execute_tool({
            "function": {
                "name": "create_country_revenue_chart",
                "arguments": {}
            }
        })

        self.assertTrue(result["success"])
        self.assertEqual(result["chart_type"], "bar")
        self.assertTrue(Path(result["chart"]).exists())

    def test_monthly_chart_tool_execution(self):
        result = execute_tool({
            "function": {
                "name": "create_monthly_revenue_chart",
                "arguments": {}
            }
        })

        self.assertTrue(result["success"])
        self.assertEqual(result["chart_type"], "line")
        self.assertTrue(Path(result["chart"]).exists())

    def test_top_products_chart_tool_execution(self):
        result = execute_tool({
            "function": {
                "name": "create_top_products_chart",
                "arguments": {"limit": 3}
            }
        })

        self.assertTrue(result["success"])
        self.assertEqual(result["chart_type"], "horizontal_bar")

    def test_invalid_chart_limit(self):
        result = execute_tool({
            "function": {
                "name": "create_top_products_chart",
                "arguments": {"limit": 50}
            }
        })

        self.assertFalse(result["success"])

    @patch("src.agent.agent.call_ollama")
    def test_agent_chart_workflow(self, mock_ollama):

        mock_ollama.side_effect = [
            {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "function": {
                                "name": "create_country_revenue_chart",
                                "arguments": {}
                            }
                        }
                    ]
                }
            },
            {
                "message": {
                    "role": "assistant",
                    "content": "The country revenue chart has been generated."
                }
            }
        ]

        result = run_agent(
            "Show me a chart of revenue by country."
        )

        self.assertTrue(result["success"])
        self.assertEqual(
            result["tools_used"],
            ["create_country_revenue_chart"]
        )
        self.assertTrue(
            result["tool_results"][0]["result"]["success"]
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
