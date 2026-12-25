import sys,json,runpy
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root))
from src.experiment import run
from src.experiment_validation import run as validate
print(json.dumps({'experiment':run(),'independent_validation':validate()},indent=2))
runpy.run_path(str(root/'scripts/build_experiment_report.py'))
