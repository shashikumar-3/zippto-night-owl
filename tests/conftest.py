import pytest


@pytest.fixture(autouse=True)
def disable_external_gemini_calls(monkeypatch):
    """Keep automated tests deterministic and prevent API/key use in pytest."""
    monkeypatch.setenv('ZIPTO_DISABLE_GEMINI','1')
