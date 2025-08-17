import typer, yaml
from pathlib import Path
from aegisapi.spec_loader import load_openapi
from aegisapi.planner import Planner
from aegisapi.generator import Generator
from aegisapi.executor import run_pytest_suite
from aegisapi.orchestrator import Orchestrator
from aegisapi.analyzer import Analyzer
from aegisapi.healer import Healer
from aegisapi.spec_diff import diff_paths
from aegisapi.agent import Agent

app = typer.Typer(help="AegisAPI CLI")

@app.command()
def generate(spec: str, out: str = "tests_generated/", config: str = "config/project.yaml", neg_mode: str = "auto"):
    cfg = {}
    if Path(config).exists():
        cfg = yaml.safe_load(open(config, "r", encoding="utf-8"))
    from aegisapi.orchestrator import Orchestrator
    base_url = cfg.get("base_url", "https://api.example.com")
    timeout = cfg.get("timeouts", {}).get("read", 20)
    oauth = cfg.get("oauth", {})
    count = Orchestrator(base_url=base_url, timeout=timeout).generate_from_spec(spec, out, neg_mode=neg_mode, oauth_cfg=oauth)
    typer.echo(f"Generated {count} test module(s) to {out}")

@app.command()
def run(tests: str = "tests_generated/", report: str = "reports/"):
    Path(report).mkdir(parents=True, exist_ok=True)
    ok = run_pytest_suite(tests, report)
    raise typer.Exit(code=0 if ok else 1)

@app.command()
def analyze(junit: str = "reports/junit.xml"):
    fails = Analyzer().parse_failures(junit)
    import json
    typer.echo(json.dumps(fails, indent=2))

@app.command()
def heal(tests: str = "tests_generated/", junit: str = "reports/junit.xml"):
    analyzer = Analyzer()
    rules = analyzer.propose_rules(analyzer.parse_failures(junit))
    updated = Healer().apply(rules, tests)
    typer.echo(f"Healed files updated: {updated}")

@app.command()
def diffgen(old_spec: str, new_spec: str, out: str = "tests_generated/", config: str = "config/project.yaml"):
    old = load_openapi(old_spec); new = load_openapi(new_spec)
    added, removed, changed = diff_paths(old, new)
    targets = sorted(set(added + changed))
    if not targets:
        typer.echo("No added/changed paths."); return
    p = Planner()
    plan = []
    for path, ops in new.get("paths", {}).items():
        if path in targets:
            for method, op in ops.items():
                scenarios = p.llm.plan_scenarios(path, method.upper(), op) if p.llm else ["happy_path","schema_contract","boundary"]
                from aegisapi.planner import TestPlanItem
                plan.append(TestPlanItem(path=path, method=method.upper(), scenarios=scenarios))
    cfg = yaml.safe_load(open(config, "r", encoding="utf-8"))
    base_url = cfg.get("base_url","https://api.example.com")
    Generator().emit_tests(plan, out, base_url=base_url, timeout=20, neg_mode="auto")
    typer.echo(f"Generated {len(plan)} module(s) for added/changed paths.")

@app.command()
def agent_run(spec: str, out: str = "tests_generated/", iterations: int = 2, neg_mode: str = "auto", config: str = "config/project.yaml"):
    """Run the full loop: plan -> generate -> run -> analyze -> heal -> repeat."""
    cfg = yaml.safe_load(open(config, "r", encoding="utf-8"))
    base_url = cfg.get("base_url","https://api.example.com")
    timeout = cfg.get("timeouts", {}).get("read", 20)
    agent = Agent(base_url=base_url, timeout=timeout, neg_mode=neg_mode)
    agent.run(spec, out, iterations=iterations)


from aegisapi.flow_planner import FlowPlanner
from aegisapi.flow_generator import FlowGenerator

@app.command()
def flowgen(spec: str, out: str = "tests_generated/", config: str = "config/project.yaml"):
    """Generate multi-step CRUD flow tests from the OpenAPI spec."""
    cfg = {}; 
    if Path(config).exists():
        cfg = yaml.safe_load(open(config, "r", encoding="utf-8"))
    specdict = load_openapi(spec)
    flows = FlowPlanner().build_crud_flows(specdict)
    base_url = cfg.get("base_url", "https://api.example.com")
    timeout = cfg.get("timeouts", {}).get("read", 20)
    FlowGenerator().emit_flows(flows, out, base_url=base_url, timeout=timeout)
    typer.echo(f"Generated {len(flows)} flow test(s) to {out}")


from aegisapi.telemetry import load_events
from aegisapi.nn_models import NegativeApplicabilityNN, build_dataset

@app.command()
def learn():
    """Train the neural model from telemetry (data/telemetry.jsonl)."""
    events = load_events()
    X, y = build_dataset(events)
    if len(y) < 4:
        typer.echo("Not enough telemetry to train (need >=4).")
        return
    nn = NegativeApplicabilityNN()
    nn.fit(X, y, lr=0.2, epochs=400)
    typer.echo(f"Trained on {len(y)} samples. Model saved to models/neg_nn.npz.")

@app.command()
def select(spec: str):
    """Preview the NN's scenario selection per endpoint."""
    from aegisapi.spec_loader import load_openapi
    specd = load_openapi(spec)
    from aegisapi.nn_models import NegativeApplicabilityNN
    nn = NegativeApplicabilityNN()
    for path, ops in (specd.get("paths", {}) or {}).items():
        for method in ops.keys():
            responses = ops[method].get("responses", {}) or {}
            p = nn.predict_proba(nn.features(method.upper(), responses))
            keep_neg = p >= 0.5
            typer.echo(f"{method.upper()} {path} -> neg_proba={p:.2f} -> {'KEEP negatives' if keep_neg else 'DROP negatives'}")
