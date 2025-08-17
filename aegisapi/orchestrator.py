from pathlib import Path
from typing import Optional, List
from .spec_loader import load_openapi
from .planner import Planner
from .generator import Generator
from .executor import run_pytest_suite

class Orchestrator:
    def __init__(self, base_url: str = "https://api.example.com", timeout: int = 20):
        self.base_url = base_url
        self.timeout = timeout

    def generate_from_spec(self, spec_path: str, out_dir: str, *, neg_mode: str = "auto", scenarios_override: Optional[List[str]] = None, oauth_cfg: Optional[dict] = None) -> int:
        spec = load_openapi(spec_path)
        plan = Planner().build_plan(spec, scenarios_override=scenarios_override)
        Generator().emit_tests(plan, out_dir, base_url=self.base_url, timeout=self.timeout, neg_mode=neg_mode, oauth_cfg=oauth_cfg, spec=spec)
        return len(plan)

    def run_suite(self, tests_dir: str, report_dir: str) -> bool:
        Path(report_dir).mkdir(parents=True, exist_ok=True)
        return run_pytest_suite(tests_dir, report_dir)
