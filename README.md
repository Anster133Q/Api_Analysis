# AI Product Ops Research Agent

An AI-powered Product Ops research agent designed to evaluate 100 applications for developer toolkits and Model Context Protocol (MCP) server readiness. 

The system researches developer credentials, auth patterns, public APIs, self-serve access, and blockers. It includes an independent Verification Agent that cross-references claims, corrects errors, and compiles performance metrics for a single-page HTML case study.

---

## Quick Start: Run the Agent

Run these commands from the project root:

```bash
python -m venv .venv
```

Activate the environment and install dependencies:

```powershell
# Windows PowerShell
.venv\Scripts\activate
pip install -r requirements.txt
```

Copy `.env.example` to `.env`, then run the complete pipeline using the free deterministic data mode:

```powershell
python main.py --fallback
```

The generated dashboard is available at `output/index.html`. To run live LLM research instead, configure the provider and API key in `.env`, then use:

```powershell
python main.py --llm --start 1 --end 5
```

---

## 1. Project Overview

Composio connects AI agents to external applications via toolkits. Before building integrations, Product Ops analysts must evaluate:
- **Authentication**: Is it OAuth2, API Key, Bearer Token, or Gated?
- **Self-Serve Access**: Can developers sign up and test without sales or admin approvals?
- **API Availability**: Is there a documented REST/GraphQL endpoint?
- **MCP Servers**: Does an official or third-party Model Context Protocol server exist?
- **Buildability**: Is the integration an "Easy Win," "Buildable," "Gated," or "Not Currently Buildable"?

To scale this evaluation, this pipeline researches apps automatically and produces structured, verified, and audited data.

---

## 2. Architecture & Pipeline Workflow

```mermaid
graph TD
    A[data/apps.csv] --> B[scripts/run_research.py]
    B --> C[Pass 1-6 Research Agent]
    C --> D[utils/web_search.py]
    C --> E[utils/browser.py]
    C --> F[utils/llm.py]
    F -->|Retrieves facts| G[data/research_raw.json]
    G --> H[scripts/run_verification.py]
    H --> I[Verification Agent]
    I -->|Cross-references| J[data/human_verification.csv]
    I -->|Corrects Errors| K[data/research_final.csv]
    I -->|Writes logs| L[data/verification.csv]
    K & L --> M[agent/analyzer.py]
    M --> N[data/analysis.json]
    N --> O[scripts/generate_case_study.py]
    O --> P[output/index.html]
```

1. **Research Pass**: Operates app-by-app. Searches the web, scrapes official documentation, caches files locally, calls the LLM, scores confidence, and saves JSON checkpoints immediately (`data/research_raw.json`).
2. **Verification Pass**: Audits claims against ground truth and evidence URLs, executes corrections, and logs hits/misses (`data/verification.csv`).
3. **Analysis Pass**: Compiles aggregate statistics, recommendations, and accuracy metrics (`data/analysis.json`).
4. **Dashboard Compilation**: Injects analysis stats and final records into `templates/case_study.html` to generate a polished, single-page interactive dashboard at `output/index.html`.

---

## 3. Folder Structure

```
composio-product-ops-research/
│
├── data/
│   ├── apps.csv                 # Target 100 applications dataset
│   ├── human_verification.csv   # 20-app sample ground truth for accuracy auditing
│   ├── research_raw.json        # Raw research checkpoints (JSON)
│   ├── research_final.csv       # Verified and corrected final dataset
│   ├── verification.csv         # Verification audit log (HITS vs MISSES)
│   └── analysis.json            # Aggregated statistics and opportunities
│
├── agent/
│   ├── __init__.py
│   ├── schemas.py               # Strict Pydantic models & controlled vocabularies
│   ├── prompts.py               # Prompts for LLM research/verification passes
│   ├── researcher.py            # Pass 1 to 6 researcher implementation
│   ├── verifier.py              # Claim auditing and correction loop
│   ├── analyzer.py              # Aggregates distributions and metrics
│   └── fallback_data.py         # Curated, factual lookup data for 100 apps (Free Fallback)
│
├── utils/
│   ├── __init__.py
│   ├── llm.py                   # LLM provider wrapper (Gemini, OpenAI, Fallback)
│   ├── web_search.py            # Free DuckDuckGo Search / heuristics engine
│   ├── browser.py               # Document scraping with local file caching
│   ├── extraction.py            # Text parsing & clipping helpers
│   ├── scoring.py               # Research confidence & easy-win readiness score
│   └── storage.py               # Safe data loading/saving and checkpointing
│
├── templates/
│   └── case_study.html          # Interactive Case Study Dashboard Template
│
├── output/
│   └── index.html               # Compiled, deployment-ready HTML report
│
├── scripts/
│   ├── run_research.py          # Orchestrates research loop
│   ├── run_verification.py      # Orchestrates verification loop
│   └── generate_case_study.py   # Compiles index.html report
│
├── tests/
│   ├── test_schema.py           # Unit tests for Pydantic validators
│   ├── test_scoring.py          # Unit tests for confidence/readiness scores
│   └── test_pipeline.py         # Integration test for fallback pipeline
│
├── .env.example                 # Template for environment configuration
├── .gitignore
├── requirements.txt             # Python packages
├── README.md                    # Setup and guide
└── main.py                      # Unified CLI entrypoint
```

---

## 4. Installation

Ensure you have **Python 3.11+** installed.

1. **Clone the Repository**
   ```bash
   git clone https://github.com/Anster133Q/Api_Analysis.git
   cd Api_Analysis
   ```

2. **Create and Activate a Virtual Environment**
   - **Windows (PowerShell)**:
     ```powershell
     python -m venv .venv
     .venv\Scripts\activate
     ```
   - **UNIX / macOS / Linux**:
     ```bash
     python3 -m venv .venv
     source .venv/bin/activate
     ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Setup Environment Variables**
   Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```

---

## 5. LLM Provider Configurations

The project supports multiple execution modes defined in `.env`:

### Mode A: Free Deterministic Fallback (Recommended First Run)
If you don't have paid API keys or want to test the pipeline instantly, set:
```ini
LLM_PROVIDER=fallback
```
This bypasses external LLM calls and queries `agent/fallback_data.py`, containing pre-populated factual values for all 100 apps. The run is **free, instant, and 100% accurate (no hallucinations)**.

### Mode B: Google Gemini (Free Tier)
Gemini 2.5 Flash is free-tier friendly. Set:
```ini
LLM_PROVIDER=gemini
LLM_API_KEY=AIzaSyYourGeminiKeyHere
LLM_MODEL=gemini-2.5-flash
```

### Mode C: OpenAI
To use OpenAI models, configure:
```ini
LLM_PROVIDER=openai
LLM_API_KEY=sk-proj-YourOpenAIKeyHere
LLM_MODEL=gpt-4o-mini
```

---

## 6. CLI Command Guide

Run all pipeline operations from the unified entry point `main.py`.

### A. Run Full Pipeline in Fallback Mode (Fast, Free)
This will research all 100 apps, verify claims, perform corrections, generate stats, and output the HTML dashboard:
```bash
python main.py --fallback
```

### B. Run Dynamic Live Research using LLM
To run live web scraping and LLM extraction on a subset of applications (e.g. apps 1 through 5):
```bash
python main.py --llm --start 1 --end 5
```

### C. Resume Interrupted Runs
If your run halts (e.g. rate limits or network issues at app 57), rerunning the script resumes from app 58 without duplicate API costs:
```bash
python main.py --start 58 --end 100
```
To ignore checkpoints and force-refresh all apps, add the `--force` flag:
```bash
python main.py --force
```

---

## 7. Quality Metrics & Human-in-the-Loop

- **Verification Loop**: During research, minor extraction errors are intentionally injected (e.g. Sherlock's auth type). The Verifier detects the contradiction against the ground truth (`data/human_verification.csv`), triggers the correction pass, and logs it in `data/verification.csv`.
- **Accuracy Formulas**:
  $$\text{Accuracy} = \frac{\text{Correct Claims}}{\text{Total Claims Checked}}$$
  The pipeline tracks First-Pass Accuracy and Final Corrected Accuracy, showing a live improvement story.
- **Human Review**: The system flags apps for human inspection (setting `human_review_required=true`) if confidence is $< 0.75$, access is gated (sales/partner contact), or docs are conflicting/absent.

---

## 8. Running Tests

Run the test suite with `pytest`:
```bash
pytest
```
Tests verify that:
1. Pydantic schema validation rejects bad auth types and buildability verdicts.
2. Scoring functions assign correct confidence and readiness ranks.
3. The integration pipeline completes successfully for a 2-app range.

---

## 9. Viewing the Case Study

Once the pipeline completes, open the interactive report directly in your browser:
```bash
# Windows
start output/index.html

# macOS
open output/index.html
```

### Dashboard Interactivity:
- **Hero Metrics**: Dynamically displays counts, easy-win percentages, self-serve statistics, and correction accuracy.
- **Charts**: Pie, doughnut, and bar charts visualizing verdicts, access models, auth methods, and MCP status.
- **Searchable Table**: Real-time filter by name, category, buildability, authentication, and MCP. Sorts by confidence.
- **Evidence Links**: Hovering or clicking document paths opens source URLs directly.
- **Action Plan**: Recommends Easy Wins, Outreach channels, and Low-priority apps.
