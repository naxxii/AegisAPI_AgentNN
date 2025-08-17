from dataclasses import dataclass
from typing import List, Dict, Optional
from .llm_provider import LLMProvider

@dataclass
class TestPlanItem:
    path: str
    method: str
    scenarios: List[str]

class Planner:
    def __init__(self, use_llm: bool = True) -> None:
        self.use_llm = use_llm
        self.llm = LLMProvider() if use_llm else None

    def build_plan(self, spec: Dict, *, scenarios_override: Optional[List[str]] = None) -> List[TestPlanItem]:
        items: List[TestPlanItem] = []
        paths = (spec or {}).get("paths", {})
        for path, ops in paths.items():
            for method, op in ops.items():
                if scenarios_override:
                    scenarios = list(scenarios_override)
                elif self.llm:
                    scenarios = self.llm.plan_scenarios(path, method.upper(), op or {})
                else:
                    responses = (op or {}).get("responses", {}) or {}
                    codes = {str(k) for k in responses.keys()}
                    scenarios = ["happy_path","schema_contract","boundary"]
                    if {"401","403"} & codes: scenarios.append("auth_negative")
                    if any(c.startswith("4") for c in codes): scenarios.append("error_codes")
                items.append(TestPlanItem(path=path, method=method.upper(), scenarios=scenarios))
        if not items:
            items.append(TestPlanItem(path="/status", method="GET", scenarios=scenarios_override or ["happy_path"]))
        return items
