from typing import Optional, Dict, Any, List

class LLMProvider:
    def __init__(self, model: str = "gpt-4o-mini") -> None:
        self.model = model
        self._openai_ready = False
        try:
            import os
            from openai import OpenAI  # type: ignore
            key = os.getenv("OPENAI_API_KEY")
            if key:
                self._client = OpenAI(api_key=key)
                self._openai_ready = True
        except Exception:
            self._openai_ready = False

    def plan_scenarios(self, path: str, method: str, operation: Dict[str, Any]) -> List[str]:
        if self._openai_ready:
            prompt = f"""Design API test scenarios for {method} {path}.
OpenAPI operation:
{operation}
Return a JSON list chosen from ["happy_path","schema_contract","boundary","auth_negative","error_codes"]."""
            try:
                rsp = self._client.chat.completions.create(
                    model=self.model,
                    messages=[{"role":"user","content":prompt}],
                    temperature=0.2,
                )
                content = rsp.choices[0].message.content.strip()
                import json
                data = json.loads(content)
                if isinstance(data, list) and all(isinstance(x,str) for x in data):
                    return data
            except Exception:
                pass
        # Heuristic fallback
        responses = (operation or {}).get("responses", {}) or {}
        codes = {str(k) for k in responses.keys()}
        scenarios = ["happy_path","schema_contract","boundary"]
        if {"401","403"} & codes: scenarios.append("auth_negative")
        if any(c.startswith("4") for c in codes): scenarios.append("error_codes")
        return scenarios
