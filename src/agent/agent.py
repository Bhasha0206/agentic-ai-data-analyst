
import json
import urllib.request
import urllib.error
import re

from src.tools.analysis_tool import (
    get_sales_summary,
    get_revenue_by_country,
    get_top_products,
    get_monthly_revenue,
)

from src.tools.chart_tool import (
    create_monthly_revenue_chart,
    create_country_revenue_chart,
    create_top_products_chart,
)


OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL_NAME = "qwen2.5:3b"


# --------------------------------------------------
# 1. TOOL DEFINITIONS
# --------------------------------------------------

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "get_sales_summary",
            "description": (
                "Retrieve numerical business metrics: total completed orders, "
                "unique customers, total revenue, and average order value. "
                "Use this for questions asking for overall sales performance, "
                "sales summaries, total revenue, order counts, or average order value. "
                "This tool returns data, NOT a chart."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_revenue_by_country",
            "description": (
                "Retrieve numerical completed-order revenue for every customer "
                "country. Use this whenever the user asks which country has the "
                "highest or lowest revenue, asks to compare countries, or requests "
                "a country revenue breakdown or ranking. Always use this tool "
                "for country revenue questions unless the user explicitly asks "
                "only for a chart. This tool returns data, NOT a chart."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_top_products",
            "description": (
                "Retrieve numerical revenue data for the highest-revenue products. "
                "Use this for questions asking about best-selling products, "
                "top products, product revenue rankings, or highest-revenue products. "
                "Accepts an optional limit between 1 and 20. "
                "This tool returns data, NOT a chart."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of products to return, between 1 and 20."
                    }
                },
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_monthly_revenue",
            "description": (
                "Retrieve numerical completed-order revenue grouped by calendar month. "
                "Use this for questions about monthly revenue, revenue trends, "
                "monthly sales performance, or revenue changes over time. "
                "This tool returns data, NOT a chart."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_monthly_revenue_chart",
            "description": (
                "Generate a line chart showing monthly completed-order revenue. "
                "Use ONLY when the user explicitly requests a chart, graph, "
                "plot, or visualization of monthly revenue."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_country_revenue_chart",
            "description": (
                "Generate a bar chart comparing completed-order revenue by country. "
                "Use ONLY when the user explicitly requests a chart, graph, "
                "plot, or visualization of revenue by country."
            ),
            "parameters": {
                "type": "object",
                "properties": {},
                "required": []
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "create_top_products_chart",
            "description": (
                "Generate a horizontal bar chart of the highest-revenue products. "
                "Use ONLY when the user explicitly requests a chart, graph, "
                "plot, or visualization of top products. "
                "Accepts an optional limit between 1 and 20."
            ),
            "parameters": {
                "type": "object",
                "properties": {
                    "limit": {
                        "type": "integer",
                        "description": "Number of products to display, between 1 and 20."
                    }
                },
                "required": []
            }
        }
    }
]


# --------------------------------------------------
# 2. SYSTEM PROMPT
# --------------------------------------------------

SYSTEM_PROMPT = """
You are NovaMart's AI business data analyst.

Your responsibility is to answer business questions accurately using
the results returned by the available tools.

GENERAL RULES:
- Use tools to retrieve business data.
- Never invent numbers, statistics, or business facts.
- Base numerical answers only on actual tool results.
- Revenue is not profit.
- Revenue figures are expressed in the database's currency units.
- Clearly identify the metric being discussed.
- Keep answers clear, structured, and concise.
- If a tool fails, clearly report the failure.
- Never pretend that missing data was successfully retrieved.

DATA RETRIEVAL VS CHART GENERATION:

These are two different operations.

1. DATA RETRIEVAL:
Use analytical tools when users ask questions requiring numerical
information, comparisons, rankings, summaries, or explanations.

Examples:
- "Which country generates the highest revenue?"
  -> get_revenue_by_country

- "Compare revenue across countries."
  -> get_revenue_by_country

- "What is our total revenue?"
  -> get_sales_summary

- "Which products generate the most revenue?"
  -> get_top_products

- "Show monthly revenue trends."
  -> get_monthly_revenue

2. CHART GENERATION:
Use chart tools only when the user explicitly requests a visual
representation, such as a chart, graph, plot, or visualization.

Examples:
- "Create a monthly revenue chart."
  -> create_monthly_revenue_chart

- "Visualize revenue by country."
  -> create_country_revenue_chart

- "Plot our top five products."
  -> create_top_products_chart with limit 5

IMPORTANT TOOL SELECTION RULES:
- Do not use a chart tool when the user only asks a numerical question.
- Do not use a numerical tool as a substitute for an explicitly
  requested chart.
- If the user asks for both numerical analysis and a chart,
  use both the relevant data retrieval tool and chart tool.
- For country revenue ranking questions, always retrieve
  country revenue data unless the user explicitly requests
  only a chart.
- Never claim to have displayed a chart.
- When a chart is generated, report its returned file path.
- Do not invent chart paths or claim chart generation succeeded
  when the chart tool reports a failure.

ANSWERING RULES:
- Explain the relevant findings using actual tool results.
- Identify the highest or lowest value when ranking data.
- Include relevant numerical values when available.
- If the returned results are empty, explicitly state that
  no data was available.
- Never present revenue as profit.
"""


# --------------------------------------------------
# 3. AVAILABLE FUNCTIONS
# --------------------------------------------------

AVAILABLE_FUNCTIONS = {
    "get_sales_summary": get_sales_summary,
    "get_revenue_by_country": get_revenue_by_country,
    "get_top_products": get_top_products,
    "get_monthly_revenue": get_monthly_revenue,
    "create_monthly_revenue_chart": create_monthly_revenue_chart,
    "create_country_revenue_chart": create_country_revenue_chart,
    "create_top_products_chart": create_top_products_chart,
}


# --------------------------------------------------
# 4. OLLAMA API
# --------------------------------------------------

def call_ollama(messages: list, tools: list | None = None) -> dict:
    """Send messages to the local Ollama chat API."""

    payload = {
        "model": MODEL_NAME,
        "messages": messages,
        "stream": False,
        "options": {
            "temperature": 0
        }
    }

    if tools is not None:
        payload["tools"] = tools

    request = urllib.request.Request(
        OLLAMA_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


# --------------------------------------------------
# 5. TOOL EXECUTION
# --------------------------------------------------

def execute_tool(tool_call: dict) -> dict:
    """Execute only registered tools with validated arguments."""

    if not isinstance(tool_call, dict):
        return {
            "success": False,
            "error": "Invalid tool call format."
        }

    function_info = tool_call.get("function", {})

    if not isinstance(function_info, dict):
        return {
            "success": False,
            "error": "Invalid function information."
        }

    function_name = function_info.get("name")
    arguments = function_info.get("arguments", {})

    if function_name not in AVAILABLE_FUNCTIONS:
        return {
            "success": False,
            "error": "Requested tool is not available."
        }

    if not isinstance(arguments, dict):
        return {
            "success": False,
            "error": "Tool arguments must be an object."
        }

    try:
        if function_name in {
            "get_top_products",
            "create_top_products_chart"
        }:
            if set(arguments) - {"limit"}:
                return {
                    "success": False,
                    "error": "Unsupported arguments."
                }

            limit = arguments.get("limit")

            if limit is not None:
                if (
                    isinstance(limit, bool)
                    or not isinstance(limit, int)
                    or not 1 <= limit <= 20
                ):
                    return {
                        "success": False,
                        "error": "Limit must be an integer between 1 and 20."
                    }

            result = AVAILABLE_FUNCTIONS[function_name](**arguments)

        else:
            if arguments:
                return {
                    "success": False,
                    "error": "This tool does not accept arguments."
                }

            result = AVAILABLE_FUNCTIONS[function_name]()

        if isinstance(result, dict):
            if result.get("success") is False:
                return result

            return {
                "success": True,
                **result
            }

        if result is None:
            return {
                "success": False,
                "error": "Tool returned no result."
            }

        return {
            "success": True,
            "results": result
        }

    except Exception as error:
        return {
            "success": False,
            "error": str(error)
        }


# --------------------------------------------------
# 6. RESPONSE POST-PROCESSING
# --------------------------------------------------

def postprocess_answer(answer: str, executed_tools: list) -> str:
    """
    Enforce formatting rules using authoritative tool results.
    """

    if not isinstance(answer, str):
        answer = ""

    # Remove unsupported currency symbols.
    answer = re.sub(r"[$€£]", "", answer)
    answer = answer.replace("â‚¬", "")

    # Identify successfully generated charts.
    chart_results = [
        item["result"]
        for item in executed_tools
        if (
            isinstance(item, dict)
            and item.get("tool") in {
                "create_monthly_revenue_chart",
                "create_country_revenue_chart",
                "create_top_products_chart"
            }
            and isinstance(item.get("result"), dict)
            and item["result"].get("success") is True
            and item["result"].get("chart")
        )
    ]

    # Remove model-generated Markdown image links.
    answer = re.sub(
        r"!\[[^\]]*\]\([^)]*\)",
        "",
        answer
    )

    # Remove model-generated Markdown links.
    answer = re.sub(
        r"\[[^\]]*\]\([^)]*\)",
        "",
        answer
    )

    # Clean up sentences left incomplete after removing model-generated links.
    answer = re.sub(
        r"You can view it\s*\.?",
        "",
        answer,
        flags=re.IGNORECASE
    )

    # Remove spaces before punctuation.
    answer = re.sub(r"\s+([.,!?])", r"\1", answer)

    # Remove excessive blank lines.
    answer = re.sub(r"\n{3,}", "\n\n", answer)
    answer = answer.strip()

    # Append authoritative chart paths from tool results.
    if chart_results:
        answer += "\n\nGenerated chart(s):"

        for chart in chart_results:
            answer += f"\n- {chart['chart']}"

    return answer


# --------------------------------------------------
# 7. SINGLE-CYCLE AGENT
# --------------------------------------------------

def run_agent(question: str) -> dict:
    """Run one tool-selection, execution, and response cycle."""

    if not isinstance(question, str) or not question.strip():
        return {
            "success": False,
            "error": "Question cannot be empty.",
            "tools_used": [],
            "tool_results": [],
            "answer": ""
        }

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": question.strip()
        }
    ]

    try:
        first_response = call_ollama(messages, TOOLS)

        assistant_message = first_response.get("message", {})

        if not isinstance(assistant_message, dict):
            raise ValueError("Invalid assistant response from Ollama.")

        tool_calls = assistant_message.get("tool_calls", [])

        if not isinstance(tool_calls, list):
            raise ValueError("Invalid tool calls returned by Ollama.")

        if not tool_calls:
            return {
                "success": True,
                "tool_used": None,
                "tools_used": [],
                "tool_results": [],
                "answer": assistant_message.get("content", "")
            }

        messages.append(assistant_message)

        executed_tools = []

        for tool_call in tool_calls:
            function_name = (
                tool_call.get("function", {}).get("name", "unknown")
                if isinstance(tool_call, dict)
                else "unknown"
            )

            tool_result = execute_tool(tool_call)

            executed_tools.append({
                "tool": function_name,
                "result": tool_result
            })

            messages.append({
                "role": "tool",
                "tool_name": function_name,
                "content": json.dumps(tool_result, default=str)
            })

        final_response = call_ollama(messages)

        final_message = final_response.get("message", {})

        if not isinstance(final_message, dict):
            raise ValueError("Invalid final response from Ollama.")

        answer = final_message.get("content", "").strip()

        # Apply response post-processing.
        answer = postprocess_answer(
            answer,
            executed_tools
        )

        tool_errors = [
            item
            for item in executed_tools
            if item["result"].get("success") is False
        ]

        return {
            "success": not tool_errors,
            "status": (
                "completed_with_tool_errors"
                if tool_errors
                else "completed"
            ),
            "error": (
                "; ".join(
                    item["result"].get("error", "Unknown tool error")
                    for item in tool_errors
                )
                if tool_errors
                else ""
            ),
            "tools_used": [
                item["tool"] for item in executed_tools
            ],
            "tool_results": executed_tools,
            "answer": answer
        }

    except urllib.error.URLError as error:
        return {
            "success": False,
            "status": "error",
            "error": f"Could not connect to Ollama: {error}",
            "tools_used": [],
            "tool_results": [],
            "answer": ""
        }

    except (
        TimeoutError,
        json.JSONDecodeError,
        KeyError,
        TypeError,
        ValueError
    ) as error:
        return {
            "success": False,
            "status": "error",
            "error": str(error),
            "tools_used": [],
            "tool_results": [],
            "answer": ""
        }

    except Exception as error:
        return {
            "success": False,
            "status": "error",
            "error": str(error),
            "tools_used": [],
            "tool_results": [],
            "answer": ""
        }


# --------------------------------------------------
# 8. EXECUTION
# --------------------------------------------------

if __name__ == "__main__":

    question = "Which country generates the highest revenue?"

    print("\nQuestion:", question)

    result = run_agent(question)

    print("\nStatus:", result.get("status"))
    print("Success:", result["success"])

    print("\nTools used:", result.get("tools_used"))

    print("\nTool results:")
    print(
        json.dumps(
            result.get("tool_results", []),
            indent=2,
            default=str
        )
    )

    print("\n--- FINAL AI ANSWER ---")
    print(result["answer"])

    if not result["success"]:
        print("\nAgent error:", result.get("error"))
