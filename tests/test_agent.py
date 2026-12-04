
import unittest
from unittest.mock import patch

from src.agent.agent import run_agent, execute_tool


class TestAgent(unittest.TestCase):

    def test_empty_question_is_rejected(self):
        result = run_agent("")

        self.assertFalse(result["success"])
        self.assertEqual(result["error"], "Question cannot be empty.")

    def test_unknown_tool_is_rejected(self):
        result = execute_tool({
            "function": {
                "name": "delete_database",
                "arguments": {}
            }
        })

        self.assertFalse(result["success"])

    def test_invalid_tool_arguments_are_rejected(self):
        result = execute_tool({
            "function": {
                "name": "get_sales_summary",
                "arguments": {"unexpected": "value"}
            }
        })

        self.assertFalse(result["success"])

    def test_invalid_product_limit_is_rejected(self):
        result = execute_tool({
            "function": {
                "name": "get_top_products",
                "arguments": {"limit": 100}
            }
        })

        self.assertFalse(result["success"])

    @patch("src.agent.agent.call_ollama")
    def test_complete_agent_cycle(self, mock_ollama):

        mock_ollama.side_effect = [
            {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "function": {
                                "name": "get_revenue_by_country",
                                "arguments": {}
                            }
                        }
                    ]
                }
            },
            {
                "message": {
                    "role": "assistant",
                    "content": "Germany generates the highest revenue."
                }
            }
        ]

        result = run_agent(
            "Which country generates the highest revenue?"
        )

        self.assertTrue(result["success"])

        self.assertEqual(
            result["tools_used"],
            ["get_revenue_by_country"]
        )

        self.assertEqual(
            result["answer"],
            "Germany generates the highest revenue."
        )

        self.assertEqual(mock_ollama.call_count, 2)

        tool_result = result["tool_results"][0]["result"]

        self.assertTrue(tool_result["success"])
        self.assertEqual(tool_result["results"][0]["country"], "Germany")

    @patch("src.agent.agent.call_ollama")
    def test_agent_handles_question_without_tool(self, mock_ollama):

        mock_ollama.return_value = {
            "message": {
                "role": "assistant",
                "content": "I can help analyze NovaMart sales."
            }
        }

        result = run_agent("What can you do?")

        self.assertTrue(result["success"])
        self.assertIsNone(result["tool_used"])
        self.assertEqual(
            result["answer"],
            "I can help analyze NovaMart sales."
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
