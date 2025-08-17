from dataclasses import dataclass
from typing import Any, Dict, List, Optional


@dataclass
class TestPlanItem:
    path: str
    method: str  # uppercase HTTP verb
    scenarios: List[str]


HTTP_METHODS = {"get", "post", "put", "patch", "delete", "head", "options", "trace"}


class Planner:
    """
    Builds a list of TestPlanItem from an OpenAPI spec.
    Only real HTTP operations are considered; non-op keys like
    'parameters' are skipped to avoid type errors downstream.
    """

    def __init__(self, llm: Optional[Any] = None):
        self.llm = llm

    def build_plan(
        self,
        spec: Dict[str, Any],
        scenarios_override: Optional[List[str]] = None,
    ) -> List[TestPlanItem]:
        items: List[TestPlanItem] = []
        paths: Dict[str, Any] = (spec or {}).get("paths") or {}

        for path, ops in paths.items():
            ops = ops or {}
            for method, operation in ops.items():
                # 🔒 Skip non-HTTP keys like 'parameters'
                if method.lower() not in HTTP_METHODS:
                    continue

                # Decide scenarios
                if scenarios_override:
                    scenarios = list(scenarios_override)
                elif self.llm:
                    # Ask the LLM provider (now robust to non-dict in llm_provider, too)
                    scenarios = self.llm.plan_scenarios(path, method.upper(), operation or {})
                else:
                    # Heuristic: infer scenarios from available response codes
                    responses = (operation or {}).get("responses", {}) or {}
                    codes = {str(k) for k in responses.keys()}
                    scenarios = ["happy_path", "schema_contract", "boundary"]
                    if {"401", "403"} & codes:
                        scenarios.append("auth_negative")
                    if {"400", "404", "409"} & codes:
                        scenarios.append("error_codes")

                items.append(
                    TestPlanItem(
                        path=path,
                        method=method.upper(),
                        scenarios=scenarios,
                    )
                )

        return items