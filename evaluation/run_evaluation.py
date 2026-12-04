
import json
import re
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path

from src.agent.langgraph_agent import run_langgraph_agent


PROJECT_ROOT = Path(__file__).resolve().parents[1]

DATASET_PATH = PROJECT_ROOT / "evaluation" / "test_cases.json"
REPORT_DIR = PROJECT_ROOT / "evaluation" / "results"
REPORT_PATH = REPORT_DIR / "latest_report.json"


def extract_numbers(text: str) -> set:
    """Extract numerical values, supporting thousands separators."""

    pattern = r"(?<![\w.])-?(?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d+)?"

    numbers = set()

    for match in re.findall(pattern, text):
        try:
            numbers.add(Decimal(match.replace(",", "")))
        except InvalidOperation:
            continue

    return numbers


def evaluate_case(test_case: dict) -> dict:
    """Execute and evaluate one business question."""

    question = test_case["question"]

    print(f"\nRunning test {test_case['id']}: {question}")

    try:
        result = run_langgraph_agent(question)

    except Exception as error:
        return {
            "id": test_case["id"],
            "question": question,
            "passed": False,
            "error": str(error),
        }

    actual_tools = result.get("tools_used", [])
    expected_tools = test_case["expected_tools"]

    # 1. Tool selection validation.
    tool_selection_correct = (
        sorted(actual_tools) == sorted(expected_tools)
    )

    # 2. Final answer validation.
    answer = result.get("answer", "")

    if not isinstance(answer, str):
        answer = ""

    answer_lower = answer.lower()

    expected_terms = test_case.get(
        "expected_answer_terms", []
    )

    answer_terms_correct = all(
        term.lower() in answer_lower
        for term in expected_terms
    )

    # 3. Check expected values in tool results.
    tool_results_text = json.dumps(
        result.get("tool_results", []),
        default=str,
    )

    expected_values = test_case.get(
        "expected_result_values", []
    )

    tool_numbers = extract_numbers(tool_results_text)

    result_values_correct = all(
        Decimal(str(value)) in tool_numbers
        for value in expected_values
    )

    # 4. Check expected values in the FINAL ANSWER.
    answer_numbers = extract_numbers(answer)

    answer_values_correct = all(
        Decimal(str(value)) in answer_numbers
        for value in expected_values
    )

    # 5. Currency validation.
    # Dataset currency is unspecified.
    unsupported_currency_symbols = re.findall(
        r"[$€£]",
        answer
    )

    currency_format_correct = (
        len(unsupported_currency_symbols) == 0
    )

    # 6. Execution validation.
    execution_successful = (
        result.get("success") is True
        and result.get("status") == "completed"
    )

    # Overall result.
    passed = all([
        tool_selection_correct,
        answer_terms_correct,
        result_values_correct,
        answer_values_correct,
        currency_format_correct,
        execution_successful,
    ])

    evaluation = {
        "id": test_case["id"],
        "question": question,
        "passed": passed,

        "expected_tools": expected_tools,
        "actual_tools": actual_tools,
        "tool_selection_correct": tool_selection_correct,

        "expected_answer_terms": expected_terms,
        "answer_terms_correct": answer_terms_correct,

        "expected_result_values": expected_values,
        "result_values_correct": result_values_correct,

        "answer_values_correct": answer_values_correct,

        "unsupported_currency_symbols": (
            unsupported_currency_symbols
        ),
        "currency_format_correct": currency_format_correct,

        "execution_successful": execution_successful,
        "status": result.get("status"),
        "tool_rounds": result.get("tool_rounds"),

        "answer": answer,
        "tool_results": result.get("tool_results"),
        "error": result.get("error"),
    }

    print(
        f"Result: {'PASS' if passed else 'FAIL'} | "
        f"Status: {result.get('status')} | "
        f"Tools: {actual_tools} | "
        f"Answer values: {answer_values_correct} | "
        f"Currency: {currency_format_correct}"
    )

    return evaluation


def calculate_metrics(results: list) -> dict:
    """Calculate overall evaluation metrics."""

    total = len(results)

    if total == 0:
        return {}

    passed = sum(
        1 for item in results
        if item.get("passed", False)
    )

    successful = sum(
        1 for item in results
        if item.get("execution_successful", False)
    )

    correct_tools = sum(
        1 for item in results
        if item.get("tool_selection_correct", False)
    )

    correct_terms = sum(
        1 for item in results
        if item.get("answer_terms_correct", False)
    )

    correct_values = sum(
        1 for item in results
        if item.get("answer_values_correct", False)
    )

    correct_currency = sum(
        1 for item in results
        if item.get("currency_format_correct", False)
    )

    return {
        "total_questions": total,
        "passed": passed,
        "failed": total - passed,

        "overall_pass_rate": round(
            passed / total * 100, 2
        ),

        "execution_success_rate": round(
            successful / total * 100, 2
        ),

        "tool_selection_accuracy": round(
            correct_tools / total * 100, 2
        ),

        "answer_term_accuracy": round(
            correct_terms / total * 100, 2
        ),

        "final_answer_numeric_accuracy": round(
            correct_values / total * 100, 2
        ),

        "currency_format_accuracy": round(
            correct_currency / total * 100, 2
        ),
    }


def main():
    """Run the complete evaluation dataset."""

    print("=" * 65)
    print("NOVAMART AGENT EVALUATION")
    print("=" * 65)

    with open(DATASET_PATH, "r", encoding="utf-8") as file:
        test_cases = json.load(file)

    results = []

    for test_case in test_cases:
        evaluation = evaluate_case(test_case)
        results.append(evaluation)

    metrics = calculate_metrics(results)

    report = {
        "evaluation_timestamp": datetime.now().isoformat(),
        "dataset": DATASET_PATH.name,
        "metrics": metrics,
        "results": results,
    }

    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    with open(REPORT_PATH, "w", encoding="utf-8") as file:
        json.dump(
            report,
            file,
            indent=4,
            ensure_ascii=False,
        )

    print("\n" + "=" * 65)
    print("EVALUATION SUMMARY")
    print("=" * 65)

    for metric, value in metrics.items():
        print(f"{metric}: {value}")

    print("\nDetailed report saved to:")
    print(REPORT_PATH)


if __name__ == "__main__":
    main()
