
import unittest
from unittest.mock import patch

from src.agent.langgraph_agent import run_langgraph_agent


class TestLangGraphAgent(unittest.TestCase):

    def test_empty_question(self):
        """Empty questions should be rejected."""

        result = run_langgraph_agent("")

        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "invalid_input")
        self.assertEqual(result["error"], "Question cannot be empty.")

    @patch("src.agent.langgraph_agent.call_ollama")
    def test_direct_answer_without_tool(self, mock_ollama):
        """The agent should finish when no tool is required."""

        mock_ollama.return_value = {
            "message": {
                "role": "assistant",
                "content": "Hello! I am NovaMart's AI analyst."
            }
        }

        result = run_langgraph_agent("Hello")

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["tools_used"], [])
        self.assertEqual(result["tool_rounds"], 0)
        self.assertIn("NovaMart", result["answer"])

    @patch("src.agent.langgraph_agent.execute_tool")
    @patch("src.agent.langgraph_agent.call_ollama")
    def test_successful_tool_execution(
        self,
        mock_ollama,
        mock_execute_tool
    ):
        """The agent should select and execute a tool."""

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
                    "content": "Germany has the highest revenue."
                }
            }
        ]

        mock_execute_tool.return_value = {
            "success": True,
            "results": [
                {
                    "country": "Germany",
                    "revenue": 146724.60
                }
            ]
        }

        result = run_langgraph_agent(
            "Which country generates the highest revenue?"
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "completed")

        self.assertEqual(
            result["tools_used"],
            ["get_revenue_by_country"]
        )

        self.assertEqual(result["tool_rounds"], 1)
        self.assertIn("Germany", result["answer"])

        mock_execute_tool.assert_called_once()

    @patch("src.agent.langgraph_agent.execute_tool")
    @patch("src.agent.langgraph_agent.call_ollama")
    def test_tool_failure_is_reported(
        self,
        mock_ollama,
        mock_execute_tool
    ):
        """Tool failures must not be reported as complete success."""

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
                    "content": "I could not retrieve country revenue."
                }
            }
        ]

        mock_execute_tool.return_value = {
            "success": False,
            "error": "Database connection failed."
        }

        result = run_langgraph_agent(
            "Which country generates the highest revenue?"
        )

        self.assertFalse(result["success"])
        self.assertEqual(
            result["status"],
            "completed_with_tool_errors"
        )

        self.assertIn(
            "Database connection failed.",
            str(result["tool_results"])
        )

    @patch("src.agent.langgraph_agent.execute_tool")
    @patch("src.agent.langgraph_agent.call_ollama")
    def test_multiple_tools_in_one_round(
        self,
        mock_ollama,
        mock_execute_tool
    ):
        """The agent should execute multiple selected tools."""

        mock_ollama.side_effect = [
            {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "function": {
                                "name": "get_sales_summary",
                                "arguments": {}
                            }
                        },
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
                    "content": "Here is the sales summary and country revenue."
                }
            }
        ]

        mock_execute_tool.side_effect = [
            {
                "success": True,
                "total_revenue": 249728.60
            },
            {
                "success": True,
                "top_country": "Germany"
            }
        ]

        result = run_langgraph_agent(
            "Give me the sales summary and revenue by country."
        )

        self.assertTrue(result["success"])

        self.assertEqual(
            result["tools_used"],
            [
                "get_sales_summary",
                "get_revenue_by_country"
            ]
        )

        self.assertEqual(result["tool_rounds"], 1)
        self.assertEqual(mock_execute_tool.call_count, 2)

    @patch("src.agent.langgraph_agent.execute_tool")
    @patch("src.agent.langgraph_agent.call_ollama")
    def test_multiple_tool_rounds(
        self,
        mock_ollama,
        mock_execute_tool
    ):
        """The graph should support more than one tool round."""

        mock_ollama.side_effect = [
            {
                "message": {
                    "role": "assistant",
                    "content": "",
                    "tool_calls": [
                        {
                            "function": {
                                "name": "get_sales_summary",
                                "arguments": {}
                            }
                        }
                    ]
                }
            },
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

        mock_execute_tool.side_effect = [
            {
                "success": True,
                "total_revenue": 249728.60
            },
            {
                "success": True,
                "top_country": "Germany"
            }
        ]

        result = run_langgraph_agent(
            "Analyze sales and identify the highest-revenue country."
        )

        self.assertTrue(result["success"])
        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["tool_rounds"], 2)

        self.assertEqual(
            result["tools_used"],
            [
                "get_sales_summary",
                "get_revenue_by_country"
            ]
        )

        self.assertEqual(mock_execute_tool.call_count, 2)

    @patch("src.agent.langgraph_agent.call_ollama")
    def test_ollama_failure(self, mock_ollama):
        """The graph should handle Ollama connection failures."""

        mock_ollama.side_effect = ConnectionError(
            "Ollama server unavailable"
        )

        result = run_langgraph_agent(
            "Which country generates the highest revenue?"
        )

        self.assertFalse(result["success"])
        self.assertEqual(result["status"], "error")

        self.assertIn(
            "Ollama server unavailable",
            result["error"]
        )


if __name__ == "__main__":
    unittest.main()
