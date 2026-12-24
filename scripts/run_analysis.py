import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from src.finance import run as finance
from src.answers import run as answers
if __name__=='__main__':
    print(json.dumps({'finance':finance(),'answers_validation':answers()},indent=2))
