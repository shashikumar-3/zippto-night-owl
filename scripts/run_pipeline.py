import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from src.clean import run
from src.validate import run as validate

if __name__ == "__main__":
    import json
    print(json.dumps({"pipeline": run(), "validation": validate()}, indent=2))
