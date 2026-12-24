import json
from pathlib import Path

def test_financial_validation_is_green():
    result=json.loads((Path(__file__).resolve().parents[1]/'outputs/validation/financial_validation.json').read_text())
    assert result['failed']==0
    assert result['passed']>=148
