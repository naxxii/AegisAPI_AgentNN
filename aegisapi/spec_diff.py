from typing import Dict, List, Tuple

def diff_paths(old: Dict, new: Dict) -> Tuple[List[str], List[str], List[str]]:
    oldp = set((old or {}).get("paths", {}).keys())
    newp = set((new or {}).get("paths", {}).keys())
    added = sorted(list(newp - oldp))
    removed = sorted(list(oldp - newp))
    changed = sorted([p for p in (oldp & newp) if (old.get("paths",{}).get(p) != new.get("paths",{}).get(p))])
    return added, removed, changed
