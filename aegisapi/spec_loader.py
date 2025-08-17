from pathlib import Path
import yaml, json

def load_openapi(path: str) -> dict:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Spec not found: {path}")
    with open(p, "r", encoding="utf-8") as f:
        if p.suffix.lower() in [".yaml", ".yml"]:
            return yaml.safe_load(f)
        elif p.suffix.lower() == ".json":
            return json.load(f)
        else:
            raise ValueError("Unsupported spec format. Use .yaml/.yml/.json")
