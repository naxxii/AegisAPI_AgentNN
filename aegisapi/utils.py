def safe_name(path: str) -> str:
    return path.strip('/').replace('/','_').replace('{','_').replace('}','_') or 'root'
