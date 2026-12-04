
from pathlib import Path

import matplotlib
matplotlib.use("Agg")

import matplotlib.pyplot as plt

from src.tools.analysis_tool import (
    get_monthly_revenue,
    get_revenue_by_country,
    get_top_products,
)


PROJECT_ROOT = Path(__file__).resolve().parents[2]
CHART_DIR = PROJECT_ROOT / "data" / "processed" / "charts"


def create_chart_directory():
    """Create the chart output directory if it does not exist."""
    CHART_DIR.mkdir(parents=True, exist_ok=True)


def create_monthly_revenue_chart() -> dict:
    """Generate a line chart showing monthly revenue."""

    result = get_monthly_revenue()

    if not result["success"]:
        return result

    records = result["results"]

    if not records:
        return {"success": False, "error": "No monthly revenue data available."}

    months = [item["month"] for item in records]
    revenues = [item["revenue"] for item in records]

    create_chart_directory()

    output_path = CHART_DIR / "monthly_revenue.png"

    try:
        fig, ax = plt.subplots(figsize=(12, 6))

        ax.plot(months, revenues, marker="o")
        ax.set_title("Monthly Revenue")
        ax.set_xlabel("Month")
        ax.set_ylabel("Revenue")
        ax.tick_params(axis="x", rotation=45)
        ax.grid(True, alpha=0.3)

        fig.tight_layout()
        fig.savefig(output_path, dpi=150)
        plt.close(fig)

        return {
            "success": True,
            "chart": str(output_path),
            "chart_type": "line",
        }

    except (OSError, ValueError) as error:
        plt.close("all")
        return {"success": False, "error": str(error)}


def create_country_revenue_chart() -> dict:
    """Generate a bar chart showing revenue by country."""

    result = get_revenue_by_country()

    if not result["success"]:
        return result

    records = result["results"]

    if not records:
        return {"success": False, "error": "No country revenue data available."}

    countries = [item["country"] for item in records]
    revenues = [item["revenue"] for item in records]

    create_chart_directory()

    output_path = CHART_DIR / "country_revenue.png"

    try:
        fig, ax = plt.subplots(figsize=(10, 6))

        ax.bar(countries, revenues)
        ax.set_title("Revenue by Country")
        ax.set_xlabel("Country")
        ax.set_ylabel("Revenue")
        ax.grid(axis="y", alpha=0.3)

        fig.tight_layout()
        fig.savefig(output_path, dpi=150)
        plt.close(fig)

        return {
            "success": True,
            "chart": str(output_path),
            "chart_type": "bar",
        }

    except (OSError, ValueError) as error:
        plt.close("all")
        return {"success": False, "error": str(error)}


def create_top_products_chart(limit: int = 5) -> dict:
    """Generate a horizontal bar chart showing top products by revenue."""

    result = get_top_products(limit=limit)

    if not result["success"]:
        return result

    records = result["results"]

    if not records:
        return {"success": False, "error": "No product revenue data available."}

    products = [item["product_name"] for item in records]
    revenues = [item["revenue"] for item in records]

    create_chart_directory()

    output_path = CHART_DIR / "top_products.png"

    try:
        fig, ax = plt.subplots(figsize=(10, 6))

        ax.barh(products[::-1], revenues[::-1])
        ax.set_title("Top Products by Revenue")
        ax.set_xlabel("Revenue")
        ax.set_ylabel("Product")
        ax.grid(axis="x", alpha=0.3)

        fig.tight_layout()
        fig.savefig(output_path, dpi=150)
        plt.close(fig)

        return {
            "success": True,
            "chart": str(output_path),
            "chart_type": "horizontal_bar",
        }

    except (OSError, ValueError) as error:
        plt.close("all")
        return {"success": False, "error": str(error)}


if __name__ == "__main__":
    print("\n--- MONTHLY REVENUE CHART ---")
    print(create_monthly_revenue_chart())

    print("\n--- COUNTRY REVENUE CHART ---")
    print(create_country_revenue_chart())

    print("\n--- TOP PRODUCTS CHART ---")
    print(create_top_products_chart())
