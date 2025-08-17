
from typing import List, Dict, Tuple
import numpy as np
from pathlib import Path
import json

MODEL_DIR = Path("models")
MODEL_PATH = MODEL_DIR / "neg_nn.npz"

class NegativeApplicabilityNN:
    def __init__(self):
        self.W = None
        self.b = None
        self.load()

    def _init_params(self, d: int):
        self.W = np.zeros((d,), dtype=float)
        self.b = 0.0

    def features(self, method: str, responses: Dict[str, dict]) -> np.ndarray:
        codes = set(str(k) for k in (responses or {}).keys())
        # Features: has_401, has_403, has_4xx_any, method_is_get, method_is_post
        x = np.array([
            1.0 if "401" in codes else 0.0,
            1.0 if "403" in codes else 0.0,
            1.0 if any(c.startswith("4") for c in codes) else 0.0,
            1.0 if method.upper()=="GET" else 0.0,
            1.0 if method.upper()=="POST" else 0.0,
        ], dtype=float)
        return x

    def sigmoid(self, z: np.ndarray) -> np.ndarray:
        return 1.0 / (1.0 + np.exp(-z))

    def predict_proba(self, x: np.ndarray) -> float:
        if self.W is None:
            self._init_params(x.shape[0])
        z = float(np.dot(self.W, x) + self.b)
        return float(self.sigmoid(np.array([z]))[0])

    def fit(self, X: np.ndarray, y: np.ndarray, lr: float = 0.1, epochs: int = 200):
        if self.W is None:
            self._init_params(X.shape[1])
        for _ in range(epochs):
            # logistic loss gradient
            z = X @ self.W + self.b
            p = self.sigmoid(z)
            grad_w = X.T @ (p - y) / len(y)
            grad_b = float(np.mean(p - y))
            self.W -= lr * grad_w
            self.b -= lr * grad_b
        self.save()

    def save(self):
        MODEL_DIR.mkdir(parents=True, exist_ok=True)
        np.savez(MODEL_PATH, W=self.W, b=self.b)

    def load(self):
        if MODEL_PATH.exists():
            data = np.load(MODEL_PATH)
            self.W = data["W"]
            self.b = float(data["b"])
        else:
            self._init_params(5)

def build_dataset(events: List[dict]) -> Tuple[np.ndarray, np.ndarray]:
    # Expect event: {"path":..., "method":..., "responses":{...}, "scenario":"auth_negative"|..., "outcome":"pass|fail|skip"}
    X = []; Y = []
    for e in events:
        method = e.get("method","GET")
        responses = e.get("responses",{}) or {}
        # Label: 1 if negative scenarios yielded 4xx (pass) or spec indicates; 0 if they were skipped or 2xx
        scenario = e.get("scenario","")
        if scenario not in ("auth_negative","error_codes"):
            continue
        outcome = e.get("outcome","")
        if outcome == "pass":
            y = 1.0
        elif outcome in ("skip",""):
            y = 0.0
        else:  # fail -> treat as 0, to encourage skipping or stricter handling later
            y = 0.0
        from .nn_models import NegativeApplicabilityNN as _NA  # safe import
        nn = _NA()
        x = nn.features(method, responses)
        X.append(x); Y.append(y)
    if not X:
        return np.zeros((0,5)), np.zeros((0,))
    return np.vstack(X), np.array(Y, dtype=float)
