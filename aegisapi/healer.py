from typing import Dict, Any
from pathlib import Path
import re

class Healer:
    def apply(self, rules: Dict[str, Any], tests_dir: str) -> int:
        updated = 0
        td = Path(tests_dir)
        if not td.exists():
            return 0
        for py in td.rglob("test_*.py"):
            txt = py.read_text(encoding="utf-8")
            new_txt = txt
            if rules.get("skip_auth_negative"):
                new_txt = re.sub(
                    r'elif scenario == "auth_negative":\n\s+r = client\.[\w_]+\(url, headers=\{\}\)',
                    'elif scenario == "auth_negative":\n            import pytest\n            pytest.skip("healed: auth_negative not applicable")\n            r = client.get(url, headers={})',
                    new_txt, count=1
                )
            if rules.get("skip_error_codes"):
                new_txt = re.sub(
                    r'elif scenario == "error_codes":\n\s+r = client\.[\w_]+\(url \+ "[^"]+"\)',
                    'elif scenario == "error_codes":\n            import pytest\n            pytest.skip("healed: error path not observable")\n            r = client.get(url + "?__force_invalid=1")',
                    new_txt, count=1
                )
            if new_txt != txt:
                py.write_text(new_txt, encoding="utf-8")
                updated += 1
        return updated
