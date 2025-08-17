from typing import Any, Dict, List, Optional


class LLMProvider:
    """
    Optional LLM-backed scenario planner.
    Even if an upstream caller passes a non-dict (e.g., a parameters list),
    this provider now guards and returns a safe default scenario set.
    """

    def __init__(self, client: Optional[Any] = None):
        self.client = client

    def plan_scenarios(self, path: str, method: str, operation: Any) -> List[str]:
        # If you later wire up a real LLM, keep this try/except
        # so failures gracefully fall back to heuristics.
        try:
            if self.client:
                # Example (pseudo):
                # prompt = f"Suggest test scenarios for {method} {path} given this OpenAPI op: {operation}"
                # return self.client.complete(prompt)
                pass
        except Exception:
            # Ignore LLM errors and use heuristics below
            pass

        # ✅ Robustness: operation might not be a dict (e.g., it's a list of parameters)
        if not isinstance(operation, dict):
            return ["happy_path", "schema_contract", "boundary"]

        responses = (operation or {}).get("responses", {}) or {}
        codes = {str(k) for k in responses.keys()}

        scenarios = ["happy_path", "schema_contract", "boundary"]
        if {"401", "403"} & codes:
            scenarios.append("auth_negative")
        if {"400", "404", "409"} & codes:
            scenarios.append("error_codes")
        return scenarios