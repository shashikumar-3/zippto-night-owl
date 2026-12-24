from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SOURCE_DIR = ROOT / "1797833337810-zippto_night_owl_v1.1"
DATA_DIR = ROOT / "data"
AUDIT_DIR = ROOT / "outputs" / "audit"
VALIDATION_DIR = ROOT / "outputs" / "validation"
TEMP_DIR = ROOT / ".tmp"
DUCKDB_MEMORY_LIMIT = "512MB"
DUCKDB_THREADS = 1
LAUNCH_IST = "2026-09-28 00:00:00"
