# AegisAPI – Agentic API Test Automation (LLMs + Neural Networks)

Features:
- LLM-assisted planning (optional, via OPENAI_API_KEY).
- Agent loop: plan → generate → run → analyze → heal → re-run (N iterations).
- Self-healing from JUnit patterns (2xx on negatives → skip/relax).
- Coverage diff generation between OpenAPI specs.
- React (Vite) UI + FastAPI backend.
- Optional neural nets (tiny MLP) to predict if negatives apply, used as a hint.

## Quick start (Windows PowerShell)
```powershell
cd .\AegisAPI_AgentNN
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -U pip
python -m pip install -e .

# (Optional) set OpenAI key in a NEW shell
# setx OPENAI_API_KEY "sk-..."

# Generate tests
python .\cli.py generate .\inputs\openapi.yaml --out .\tests_generated\

# Run
python .\cli.py run --tests .\tests_generated\ --report .\reports\

# Agent loop (up to 2 iterations by default)
python .\cli.py agent-run --spec .\inputs\openapi.yaml --out .\tests_generated\ --iterations 2
```


## New: Multi-step flows & schema-driven data
- Generate CRUD flows:
```powershell
python .\cli.py flowgen .\inputs\openapi.yaml --out .\tests_generated\
```
- Data synthesis uses JSON Schema to shape payloads (email/date/arrays/objects).

## CI
A GitHub Actions workflow is included at `.github/workflows/ci.yml` to run on push/PR, generate tests, run them, and upload the HTML report.
