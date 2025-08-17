from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
import tempfile, os
from aegisapi.orchestrator import Orchestrator
import yaml
from aegisapi.agent import Agent
from aegisapi.analyzer import Analyzer
from aegisapi.healer import Healer

app = FastAPI(title="AegisAPI Server")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.post("/api/generate")
async def generate(spec: UploadFile = File(...),
                   base_url: str = Form("https://jsonplaceholder.typicode.com"),
                   timeout: int = Form(20),
                   out_dir: str = Form("tests_generated"),
                   neg_mode: str = Form("auto"),
                   scenarios: str = Form("")):
    with tempfile.NamedTemporaryFile(delete=False, suffix=spec.filename) as tmp:
        tmp.write(await spec.read())
        tmp_path = tmp.name
    orch = Orchestrator(base_url=base_url, timeout=timeout)
    count = orch.generate_from_spec(tmp_path, out_dir, neg_mode=neg_mode, scenarios_override=[s for s in scenarios.split(",") if s] or None)
    return {"generated": count, "out_dir": out_dir, "neg_mode": neg_mode}

@app.post("/api/run")
async def run(tests_dir: str = Form("tests_generated"), report_dir: str = Form("reports")):
    orch = Orchestrator()
    ok = orch.run_suite(tests_dir, report_dir)
    return {"ok": ok, "report_dir": report_dir, "html_report": os.path.join(report_dir, "report.html")}

@app.post("/api/agent")
async def agent(spec: UploadFile = File(...),
                base_url: str = Form("https://jsonplaceholder.typicode.com"),
                timeout: int = Form(20),
                out_dir: str = Form("tests_generated"),
                iterations: int = Form(2),
                neg_mode: str = Form("auto")):
    with tempfile.NamedTemporaryFile(delete=False, suffix=spec.filename) as tmp:
        tmp.write(await spec.read()); tmp_path = tmp.name
    agent = Agent(base_url=base_url, timeout=timeout, neg_mode=neg_mode)
    agent.run(tmp_path, out_dir, iterations=iterations)
    return {"status": "done"}

@app.post("/api/analyze")
async def api_analyze(junit: str = Form("reports/junit.xml")):
    fails = Analyzer().parse_failures(junit)
    return {"failures": fails}

@app.post("/api/heal")
async def api_heal(tests_dir: str = Form("tests_generated"), junit: str = Form("reports/junit.xml")):
    analyzer = Analyzer()
    rules = analyzer.propose_rules(analyzer.parse_failures(junit))
    updated = Healer().apply(rules, tests_dir)
    return {"updated": updated}

@app.get("/api/health")
async def health():
    return {"status": "ok"}
