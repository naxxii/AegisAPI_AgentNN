def is_high_risk(path: str, method: str) -> bool:
    return any(k in path.lower() for k in ['auth','payment','user','pii'])
