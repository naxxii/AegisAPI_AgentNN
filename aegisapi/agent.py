
from typing import Optional, List
from pathlib import Path
from .orchestrator import Orchestrator
from .spec_loader import load_openapi
from .planner import Planner
from .generator import Generator
import yaml
from .executor import run_pytest_suite
from .analyzer import Analyzer
from .healer import Healer
from .telemetry import log_event
from .nn_models import NegativeApplicabilityNN, build_dataset
from pathlib import Path
import os, sys, subprocess, re
import httpx

# bring in your telemetry utilities
from aegisapi.telemetry import parse_junit, append_events


class Agent:
    def __init__(self, base_url: str, timeout: int, neg_mode: str = "auto"):
        self.base_url = base_url
        self.timeout = timeout
        self.neg_mode = neg_mode
        self.nn = NegativeApplicabilityNN()

    def _record_outcomes(self, spec: dict, results: list):
        # Extract (path, method, scenario) from test name pattern: test_<safe>_<METHOD>[scenario]
        for r in results:
            name = r.get("name","")
            status = r.get("status","")
            # Expect name like: test_get_posts[auth_negative]
            if "[" in name and "]" in name:
                scenario = name.split("[")[-1].split("]")[0]
            else:
                scenario = "happy_path"
            # crude extraction of method from prefix
            if name.startswith("test_"):
                parts = name.split("_")
                method = parts[1].upper() if len(parts) > 1 else "GET"
            else:
                method = "GET"
            # Map safe name back to a path best-effort (not perfect)
            # We'll pick the first spec path using same method
            path = None
            for pth, ops in (spec.get("paths", {}) or {}).items():
                if method.lower() in ops:
                    path = pth; break
            responses = (spec.get("paths", {}).get(path, {}).get(method.lower(), {}) or {}).get("responses", {})
            event = {
                "path": path or "<unknown>",
                "method": method,
                "responses": responses,
                "scenario": scenario,
                "outcome": status,
            }
            log_event(event)

    def _train_from_telemetry(self):
        from .telemetry import load_events
        events = load_events()
        X, y = build_dataset(events)
        if len(y) >= 4:  # need a few points
            self.nn.fit(X, y, lr=0.2, epochs=300)

    def _regenerate_with_nn(self, spec_path: str, out_dir: str):
        spec = load_openapi(spec_path)
        planner = Planner()
        plan = planner.build_plan(spec)
        # NN gate: remove negatives if probability < 0.5
        for item in plan:
            responses = (spec.get("paths", {}).get(item.path, {}).get(item.method.lower(), {}) or {}).get("responses", {})
            import numpy as np
            x = self.nn.features(item.method, responses)
            p = self.nn.predict_proba(x)
            if p < 0.5:
                item.scenarios = [s for s in item.scenarios if s not in ("auth_negative", "error_codes")]
        cfg = yaml.safe_load(open('config/project.yaml','r',encoding='utf-8'))
        oauth = cfg.get('oauth', {})
        Generator().emit_tests(plan, out_dir, base_url=self.base_url, timeout=self.timeout, neg_mode=self.neg_mode, oauth_cfg=oauth, spec=spec)

    def run(self, spec_path: str, out_dir: str, iterations: int = 2) -> None:
        # Initial generate
        self._regenerate_with_nn(spec_path, out_dir)
        for i in range(iterations):
            ok = run_pytest_suite(out_dir, "reports")
            analyzer = Analyzer()
            results = analyzer.parse_all("reports/junit.xml")
            self._record_outcomes(load_openapi(spec_path), results)
            if ok:
                print(f"[Agent] Iteration {i+1}: Suite passed. Stopping.")
                break
            print(f"[Agent] Iteration {i+1}: Training from telemetry and healing...")
            self._train_from_telemetry()
            # Heal then regenerate with updated NN
            fails = [r for r in results if r.get("status")=="fail"]
            rules = analyzer.propose_rules(fails)
            healed = Healer().apply(rules, out_dir)
            print(f"[Agent] Iteration {i+1}: Healed files: {healed}")
            self._regenerate_with_nn(spec_path, out_dir)
        print("[Agent] Done.")
