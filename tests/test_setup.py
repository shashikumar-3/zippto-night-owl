from pathlib import Path


def test_project_directories_exist():
    root = Path(__file__).resolve().parents[1]
    for relative in ("data/raw", "data/processed", "data/quarantine", "outputs/audit", "outputs/validation", "docs", "scripts"):
        assert (root / relative).is_dir()


def test_source_dataset_is_present():
    root = Path(__file__).resolve().parents[1]
    assert (root / "1797833337810-zippto_night_owl_v1.1" / "orders.csv").is_file()
