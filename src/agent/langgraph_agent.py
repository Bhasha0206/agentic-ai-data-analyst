
import json
import re
from typing import Any, TypedDict

from langgraph.graph import StateGraph, END

from src.agent.agent import (
    call_ollama,
    execute_tool,
    TOOLS,
    SYSTEM_PROMPT,
    postprocess_answer,
)


MAX_TOOL_ROUNDS = 3


def detect_requested_chart(question: str) -> str | None:
    """Identify a chart type explicitly requested in the question."""

    text = question.lower()

    chart_requested = re.search(
        r"\b(chart|graph|plot|visuali[sz]ation|visuali[sz]e)\b",
        text,
    )
    if not chart_requested:
        return None

    if re.search(r"\b(country|countries|geograph|market)\b", text):
        return "create_country_revenue_chart"

    if re.search(r"\b(month|monthly|trend|over time)\b", text):
        return "create_monthly_revenue_chart"

    if re.search(r"\b(product|products|top five|top 5)\b", text):
        return "create_top_products_chart"

    return None


def ensure_requested_chart(
    question: str,
    tool_results: list[dict],
) -> list[dict]:
    """Run an explicitly requested chart tool if the LLM skipped it."""

    chart_tool = detect_requested_chart(question)
    if chart_tool is None:
        return tool_results

    # Do not execute the same chart tool twice in one request.
    attempted = any(
        isinstance(item, dict) and item.get("tool") == chart_tool
        for item in tool_results
    )
    if attempted:
        return tool_results

    arguments = {}
    if (
        chart_tool == "create_top_products_chart"
        and re.search(r"\b(top five|top 5|five)\b", question.lower())
    ):
        arguments = {"limit": 5}

    tool_call = {
        "type": "function",
        "function": {
            "name": chart_tool,
            "arguments": arguments,
        },
    }

    try:
        chart_result = execute_tool(tool_call)
        if not isinstance(chart_result, dict):
            chart_result = {
                "success": False,
                "error": "Chart tool returned an invalid result.",
            }
    except Exception as error:
        chart_result = {
            "success": False,
            "error": str(error),
        }

    tool_results.append({
        "tool": chart_tool,
        "result": chart_result,
    })
    return tool_results


# --------------------------------------------------
# 1. AGENT STATE
# --------------------------------------------------

class AgentState(TypedDict):
    """State maintained throughout the LangGraph workflow."""

    messages: list[dict[str, Any]]
    tool_results: list[dict[str, Any]]
    tool_rounds: int
    status: str
    error: str


# --------------------------------------------------
# 2. AGENT NODE
# --------------------------------------------------

def agent_node(state: AgentState) -> dict:
    """Ask Ollama to respond or select tools."""

    try:
        response = call_ollama(
            state["messages"],
            tools=TOOLS,
        )

        assistant_message = response.get("message")

        if not isinstance(assistant_message, dict):
            raise ValueError(
                "Ollama returned an invalid assistant message."
            )

        tool_calls = assistant_message.get("tool_calls", [])

        if not isinstance(tool_calls, list):
            raise ValueError("Ollama returned invalid tool calls.")

        updated_messages = state["messages"] + [assistant_message]

        new_status = "running" if tool_calls else "completed"

        return {
            "messages": updated_messages,
            "status": new_status,
            "error": "",
        }

    except Exception as error:
        return {
            "status": "error",
            "error": str(error),
        }


# --------------------------------------------------
# 3. TOOL NODE
# --------------------------------------------------

def tool_node(state: AgentState) -> dict:
    """Execute all tools selected by the assistant."""

    messages = list(state["messages"])
    tool_results = list(state["tool_results"])

    assistant_message = messages[-1]
    tool_calls = assistant_message.get("tool_calls", [])

    for tool_call in tool_calls:

        # Extract the tool name for reporting.
        if isinstance(tool_call, dict):
            function_data = tool_call.get("function", {})

            tool_name = (
                function_data.get("name", "unknown_tool")
                if isinstance(function_data, dict)
                else "unknown_tool"
            )
        else:
            tool_name = "unknown_tool"

        try:
            # execute_tool expects ONE complete tool-call dictionary.
            tool_result = execute_tool(tool_call)

            if not isinstance(tool_result, dict):
                tool_result = {
                    "success": False,
                    "error": "Tool returned an invalid result.",
                }

        except Exception as error:
            tool_result = {
                "success": False,
                "error": str(error),
            }

        # Store the execution result.
        tool_results.append({
            "tool": tool_name,
            "result": tool_result,
        })

        # Send the tool result back to Ollama.
        messages.append({
            "role": "tool",
            "content": json.dumps(
                tool_result,
                default=str,
            ),
        })

    return {
        "messages": messages,
        "tool_results": tool_results,
        "tool_rounds": state["tool_rounds"] + 1,
        "status": "running",
    }


# --------------------------------------------------
# 4. LIMIT NODE
# --------------------------------------------------

def limit_node(state: AgentState) -> dict:
    """Stop the workflow when the tool-round limit is reached."""

    limit_message = {
        "role": "assistant",
        "content": (
            f"Maximum tool execution limit of "
            f"{MAX_TOOL_ROUNDS} rounds reached. "
            "Please narrow your question or try again."
        ),
    }

    return {
        "messages": state["messages"] + [limit_message],
        "status": "limit_reached",
        "error": "",
    }


# --------------------------------------------------
# 5. ROUTING
# --------------------------------------------------

def route_after_agent(state: AgentState) -> str:
    """Determine the next graph node after the assistant responds."""

    if state["status"] == "error":
        return END

    last_message = state["messages"][-1]
    tool_calls = last_message.get("tool_calls", [])

    if not tool_calls:
        return END

    if state["tool_rounds"] >= MAX_TOOL_ROUNDS:
        return "limit"

    return "tools"


# --------------------------------------------------
# 6. BUILD LANGGRAPH WORKFLOW
# --------------------------------------------------

def build_agent():
    """Build and compile the LangGraph workflow."""

    workflow = StateGraph(AgentState)

    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", tool_node)
    workflow.add_node("limit", limit_node)

    workflow.set_entry_point("agent")

    workflow.add_conditional_edges(
        "agent",
        route_after_agent,
        {
            "tools": "tools",
            "limit": "limit",
            END: END,
        },
    )

    workflow.add_edge("tools", "agent")
    workflow.add_edge("limit", END)

    return workflow.compile()


# Compile the graph once.
agent_graph = build_agent()


# --------------------------------------------------
# 7. RUN LANGGRAPH AGENT
# --------------------------------------------------

def run_langgraph_agent(question: str) -> dict:
    """Run the NovaMart business analyst using LangGraph."""

    if not isinstance(question, str) or not question.strip():
        return {
            "success": False,
            "status": "invalid_input",
            "error": "Question cannot be empty.",
            "tools_used": [],
            "tool_results": [],
            "tool_rounds": 0,
            "answer": "",
        }

    # Additional instructions for complete and accurate answers.
    enhanced_system_prompt = SYSTEM_PROMPT + """

ADDITIONAL FINAL ANSWER REQUIREMENTS:

- Answer every part of the user's question.
- For questions asking for multiple metrics, include every
  requested metric in the final answer.
- For questions combining a summary and a ranking, include
  both the summary figures and the highest or lowest result.
- Include the actual numerical values from the tool results.
- Do not omit a requested numerical result merely because
  another result is more important.
- For comparisons, include the relevant names and values.
- Never add a currency symbol because the database currency
  has not been specified.
- Do not invent missing information.
- Keep the answer concise but complete.
"""

    initial_state: AgentState = {
        "messages": [
            {
                "role": "system",
                "content": enhanced_system_prompt,
            },
            {
                "role": "user",
                "content": question.strip(),
            },
        ],
        "tool_results": [],
        "tool_rounds": 0,
        "status": "running",
        "error": "",
    }

    try:
        result = agent_graph.invoke(initial_state)

        tool_results = result.get("tool_results", [])

        # If the user explicitly requested a chart but the LLM
        # skipped the chart tool, execute the matching chart tool.
        tool_results = ensure_requested_chart(
            question,
            tool_results,
        )

        # Identify unsuccessful tool executions.
        tool_errors = [
            item
            for item in tool_results
            if (
                isinstance(item, dict)
                and isinstance(item.get("result"), dict)
                and item["result"].get("success") is False
            )
        ]

        # Determine the public workflow status.
        public_status = result.get("status", "error")

        if public_status == "completed" and tool_errors:
            public_status = "completed_with_tool_errors"

        messages = result.get("messages", [])
        final_message = messages[-1] if messages else {}

        tools_used = [
            item["tool"]
            for item in tool_results
            if isinstance(item, dict) and item.get("tool")
        ]

        # Extract the final answer.
        answer = (
            final_message.get("content", "")
            if isinstance(final_message, dict)
            else ""
        )

        # Apply the shared response formatter.
        # This removes unsupported currency symbols and
        # appends authoritative chart paths when applicable.
        answer = postprocess_answer(
            answer,
            tool_results,
        )

        # Do not let the model claim a chart was generated unless
        # the requested chart tool succeeded and returned a path.
        requested_chart = detect_requested_chart(question)
        if requested_chart:
            chart_result = next(
                (
                    item.get("result", {})
                    for item in tool_results
                    if isinstance(item, dict)
                    and item.get("tool") == requested_chart
                ),
                {},
            )

            chart_succeeded = (
                isinstance(chart_result, dict)
                and chart_result.get("success") is True
                and bool(chart_result.get("chart"))
            )

            if not chart_succeeded:
                answer = re.sub(
                    r"(?i)[^\n.]*chart[^\n.]*generated[^\n.]*\.?",
                    "",
                    answer,
                ).strip()
                answer += (
                    "\n\nChart generation failed. "
                    "Check the chart tool execution details."
                )

        success = (
            result.get("status") == "completed"
            and not tool_errors
        )

        return {
            "success": success,
            "status": public_status,
            "error": result.get("error", ""),
            "tools_used": tools_used,
            "tool_results": tool_results,
            "tool_rounds": result.get("tool_rounds", 0),
            "answer": answer,
        }

    except Exception as error:
        return {
            "success": False,
            "status": "error",
            "error": str(error),
            "tools_used": [],
            "tool_results": [],
            "tool_rounds": 0,
            "answer": "",
        }


# --------------------------------------------------
# 8. EXECUTION
# --------------------------------------------------

if __name__ == "__main__":

    question = (
        "Give me the overall sales summary and identify "
        "the country with the highest revenue."
    )

    result = run_langgraph_agent(question)

    print("\nQuestion:", question)
    print("Status:", result["status"])
    print("Success:", result["success"])
    print("Tools used:", result["tools_used"])
    print("Tool rounds:", result["tool_rounds"])
    print("Error:", result["error"])

    print("\nFINAL ANSWER:")
    print(result["answer"])
