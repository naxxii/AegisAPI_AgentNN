from pathlib import Path
import subprocess, sys

def run_pytest_suite(tests_dir: str, report_dir: str) -> bool:
    report_dir = Path(report_dir)
    junit_xml = report_dir / "junit.xml"
    html = report_dir / "report.html"
    cmd = [
        sys.executable, "-m", "pytest",
        tests_dir,
        "--junitxml", str(junit_xml),
        "--html", str(html),
        "--self-contained-html"
    ]
    print("Running:", " ".join(cmd))
    return subprocess.call(cmd) == 0
