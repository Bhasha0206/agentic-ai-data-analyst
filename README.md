# Agentic AI Data Analyst

A local-LLM business analytics application that converts natural-language business questions into SQL queries, analytical tool executions, charts, and business explanations.

The application uses **LangGraph, Ollama, SQLite, Python, and Streamlit** to demonstrate how an agentic AI system can interact with structured business data through controlled tools.

## 1. Project Overview

Business analysts often need to retrieve data, calculate metrics, compare performance, and communicate findings. This project explores how an AI agent can assist with those tasks using natural-language instructions.

Users can ask questions such as:

- What is the total revenue?
- Which country generates the highest revenue?
- What are the top five products by revenue?
- Show me monthly revenue.
- Compare revenue across countries.
- Generate a chart of the top-performing products.

The agent determines which tools are needed, executes them, and generates a natural-language response based on the results.

## 2. Key Features

- **Natural-language analytics:** Ask business questions without manually writing SQL.
- **Agentic tool selection:** The agent selects appropriate tools based on the question.
- **LangGraph orchestration:** Coordinates agent and tool execution.
- **Local LLM integration:** Uses Ollama with `qwen2.5:3b`.
- **SQL execution:** Queries a SQLite retail database through a restricted, read-only SQL tool.
- **Data analysis:** Calculates sales summaries, country revenue, product rankings, and monthly revenue.
- **Chart generation:** Creates revenue visualisations using Matplotlib.
- **Interactive interface:** Streamlit provides a conversational interface.
- **Evaluation framework:** Tests tool selection, answer accuracy, numeric accuracy, execution success, and formatting.

## 3. Technology Stack

| Component | Technology |
|---|---|
| Programming language | Python 3.12 |
| LLM runtime | Ollama |
| Language model | Qwen 2.5 3B |
| Agent orchestration | LangGraph |
| Database | SQLite |
| Data analysis | Pandas |
| Visualisation | Matplotlib |
| User interface | Streamlit |
| Testing | Python unittest |

## 4. Architecture

![NovaMart AI Data Analyst Architecture](docs/architecture.png.webp)

```text
                  USER
                    |
                    v
             STREAMLIT UI
                    |
                    v
              LANGGRAPH
             AGENT WORKFLOW
                    |
                    v
               OLLAMA
              QWEN 2.5
                    |
                    v
             TOOL SELECTION
                    |
          +---------+----------+
          |         |          |
          v         v          v
       SQL TOOL  ANALYSIS   CHART TOOL
          |         |          |
          v         v          v
       SQLITE    PYTHON     MATPLOTLIB
       DATABASE  ANALYSIS   CHARTS
          |         |          |
          +---------+----------+
                    |
                    v
             TOOL RESULTS
                    |
                    v
             FINAL RESPONSE
                    |
                    v
               STREAMLIT
```

## 5. Dataset

The project uses a reproducibly generated synthetic retail dataset called **NovaMart**.

Database location:

`data/processed/novamart.db`

| Table | Number of records |
|---|---:|
| Customers | 200 |
| Products | 30 |
| Orders | 500 |
| Order Items | 1,284 |

### Database schema

**customers**
- customer_id
- customer_name
- city
- country
- signup_date

**products**
- product_id
- product_name
- category
- unit_price

**orders**
- order_id
- customer_id
- order_date
- status

**order_items**
- item_id
- order_id
- product_id
- quantity
- unit_price

The dataset contains orders from January 2024 through December 2025.

Revenue calculations use completed orders. Revenue represents sales value, not profit. The dataset does not specify a currency.

## 6. Project Structure

```text
agentic-ai-data-analyst/
│
├── data/
│   └── processed/
│       ├── novamart.db
│       └── charts/
│
├── evaluation/
│   ├── __init__.py
│   ├── test_cases.json
│   ├── run_evaluation.py
│   └── results/
│       └── latest_report.json
│
├── src/
│   ├── agent/
│   │   ├── agent.py
│   │   └── langgraph_agent.py
│   │
│   ├── tools/
│   │   ├── sql_tool.py
│   │   ├── analysis_tool.py
│   │   └── chart_tool.py
│   │
│   └── app.py
│
├── tests/
├── requirements.txt
├── .gitignore
└── README.md
```

## 7. Setup and Installation

### Prerequisites

- Windows 10 or Windows 11
- Python 3.12
- Ollama
- Git

### Step 1: Clone the repository

```powershell
git clone YOUR_GITHUB_REPOSITORY_URL
cd agentic-ai-data-analyst
```

### Step 2: Create a virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

### Step 3: Install dependencies

```powershell
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### Step 4: Install and start Ollama

Install Ollama from:

https://ollama.com/

Download the required model:

```powershell
ollama pull qwen2.5:3b
```

Ensure Ollama is running and the model is available:

```powershell
ollama list
```

### Step 5: Run the application

From the project root:

```powershell
python -m streamlit run src/app.py
```

Open the application in your browser:

```text
http://localhost:8501
```

## 8. Example Questions

| Business question | Expected capability |
|---|---|
| What is the total revenue? | Sales summary |
| Which country generates the highest revenue? | Country revenue analysis |
| Show the top five products by revenue | Product ranking |
| Show monthly revenue | Monthly analysis |
| Generate a country revenue chart | Chart generation |
| Compare total revenue and the highest-performing country | Multi-tool analysis |

## 9. Evaluation

The project includes a benchmark of 15 predefined business questions.

The evaluation framework measures:

- Overall pass rate
- Execution success rate
- Tool selection accuracy
- Answer term accuracy
- Final answer numeric accuracy
- Currency formatting accuracy

### Latest benchmark results

| Metric | Result |
|---|---:|
| Questions evaluated | 15 |
| Passed | 15 |
| Failed | 0 |
| Overall pass rate | 100% |
| Execution success rate | 100% |
| Tool selection accuracy | 100% |
| Answer term accuracy | 100% |
| Numeric accuracy | 100% |
| Currency formatting accuracy | 100% |

**Important:** These results apply to the current 15-question benchmark. They do not establish production-level reliability or general accuracy across arbitrary business questions.

## 10. Testing

Run the unit tests from the project root:

```powershell
python -m unittest discover -s tests -v
```

Run the evaluation:

```powershell
python -m evaluation.run_evaluation
```

The previously validated baseline contains 43 passing unit tests and 15 passing evaluation cases.

## 11. Security and Limitations

### Security controls

- SQL access is read-only.
- SQL execution is restricted to approved tables.
- Non-SELECT statements are blocked.
- Multiple SQL statements and SQL comments are rejected.
- Query execution has a row limit and execution-step limit.
- Tool names and arguments are validated before execution.

### Current limitations

- Uses synthetic retail data rather than live enterprise data.
- Supports a defined set of analytical tools.
- Uses a relatively small local language model.
- Evaluation coverage is limited to the predefined benchmark.
- Does not currently provide enterprise authentication, multi-user access controls, or production deployment infrastructure.
- Revenue is not equivalent to profit or margin.

## 12. Future Improvements

Potential extensions include:

- Retrieval-augmented generation for business definitions and metric documentation.
- More comprehensive evaluation using larger and more diverse question sets.
- Additional analytical tools for customer segmentation and cohort analysis.
- FastAPI backend.
- MCP integration.
- Deployment and monitoring.
- Support for additional business datasets.

These are future enhancements, not claims about the current implementation.

## 13. Author

Developed as a portfolio project to explore agentic AI, local language models, data analytics, SQL automation, and business intelligence.

**Core technologies:** Python | LangGraph | Ollama | SQLite | Streamlit | Matplotlib