import json
from pathlib import Path


def test_validation_report_is_green_after_pipeline():
    root = Path(__file__).resolve().parents[1]
    path = root / "outputs" / "validation" / "validation_report.json"
    assert path.is_file(), "Run scripts/run_pipeline.py before pytest."
    report = json.loads(path.read_text(encoding="utf-8"))
    assert report["status"] == "PASS"
    assert report["failed"] == 0


def test_requested_edge_fixtures_are_covered():
    root = Path(__file__).resolve().parents[1]
    path = root / "outputs" / "validation" / "validation_report.json"
    report = json.loads(path.read_text(encoding="utf-8"))
    checks = {row["check"]: row["status"] for row in report["checks"]}
    assert checks["synthetic_timezone_and_boundaries"] == "PASS"
    assert checks["synthetic_duplicate_refund_test_zero_user"] == "PASS"
