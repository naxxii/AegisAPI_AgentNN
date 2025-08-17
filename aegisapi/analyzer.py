
from typing import List, Dict, Any
from xml.etree import ElementTree as ET

class Analyzer:
    def parse_all(self, junit_xml_path: str) -> List[Dict[str, Any]]:
        """Return per-test outcomes with fields:
        {classname, name, status: pass|fail|skip, message}
        """
        out = []
        try:
            tree = ET.parse(junit_xml_path)
            root = tree.getroot()
            for case in root.iter('testcase'):
                record = {
                    "classname": case.attrib.get("classname",""),
                    "name": case.attrib.get("name",""),
                    "status": "pass",
                    "message": "",
                }
                sk = case.find('skipped')
                fl = case.find('failure')
                err = case.find('error')
                if sk is not None:
                    record["status"] = "skip"
                    record["message"] = (sk.attrib.get("message","") + "\n" + (sk.text or "")).strip()
                elif fl is not None:
                    record["status"] = "fail"
                    record["message"] = (fl.attrib.get("message","") + "\n" + (fl.text or "")).strip()
                elif err is not None:
                    record["status"] = "fail"
                    record["message"] = (err.attrib.get("message","") + "\n" + (err.text or "")).strip()
                out.append(record)
        except Exception as e:
            out.append({"classname":"<parse_error>","name":"","status":"fail","message":str(e)})
        return out

    def parse_failures(self, junit_xml_path: str) -> List[Dict[str, Any]]:
        return [r for r in self.parse_all(junit_xml_path) if r.get("status")=="fail"]

    def propose_rules(self, failures: List[Dict[str, Any]]) -> Dict[str, Any]:
        rules = {"skip_auth_negative": [], "skip_error_codes": []}
        for f in failures:
            name = f.get("name","")
            msg = f.get("message","")
            if "[auth_negative]" in name and "expected 4xx" in msg or "assert 200" in msg and "401" in msg:
                rules["skip_auth_negative"].append(name)
            if "[error_codes]" in name and "expected 4xx" in msg or "assert 200" in msg and "400" in msg:
                rules["skip_error_codes"].append(name)
        return rules
