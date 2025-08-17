
from dataclasses import dataclass
from typing import Dict, List, Optional

@dataclass
class FlowStep:
    method: str
    path: str
    request_body_schema: Optional[Dict] = None

@dataclass
class Flow:
    resource: str
    steps: List[FlowStep]

class FlowPlanner:
    def build_crud_flows(self, spec: Dict) -> List[Flow]:
        paths = (spec or {}).get("paths", {})
        # Naive grouping: group by first segment after leading '/'
        buckets = {}
        for path, ops in paths.items():
            parts = [p for p in path.split("/") if p]
            if not parts: 
                continue
            resource = parts[0]
            buckets.setdefault(resource, []).append((path, ops))
        flows: List[Flow] = []
        for resource, entries in buckets.items():
            # Detect CRUD endpoints
            post_path = None; get_one = None; put_path = None; del_path = None
            for path, ops in entries:
                if "post" in ops and "{"+resource[:-1]+"Id}" not in path:  # crude heuristic
                    post_path = (path, ops["post"])
                if "get" in ops and "{" in path:
                    get_one = (path, ops["get"])
                if "put" in ops or "patch" in ops:
                    m = "put" if "put" in ops else "patch"
                    put_path = (path, ops[m], m.upper())
                if "delete" in ops:
                    del_path = (path, ops["delete"])
            steps = []
            if post_path:
                body_schema = (
                    (post_path[1].get("requestBody", {}) or {}).get("content", {})                     .get("application/json", {})                     .get("schema")
                )
                steps.append(FlowStep(method="POST", path=post_path[0], request_body_schema=body_schema))
            if get_one:
                steps.append(FlowStep(method="GET", path=get_one[0]))
            if put_path:
                body_schema = (
                    (put_path[1].get("requestBody", {}) or {}).get("content", {})                     .get("application/json", {})                     .get("schema")
                )
                steps.append(FlowStep(method=put_path[2], path=put_path[0], request_body_schema=body_schema))
            if del_path:
                steps.append(FlowStep(method="DELETE", path=del_path[0]))
            if len(steps) >= 2:
                flows.append(Flow(resource=resource, steps=steps))
        return flows
