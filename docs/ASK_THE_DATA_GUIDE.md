# Ask the Data guide

Ask the Data is a grounded business analytics assistant over committed, privacy-safe aggregate CSV/JSON assets. When configured, Gemini classifies the request into a strict Pydantic-validated intent (metric, scope, comparison, scenario, ranking and context). `dashboard/intent_engine.py` executes that intent directly using the validated aggregate readers; Gemini never calculates or supplies business numbers. If the key is absent, the response is malformed, the request times out, or the service is unavailable, the existing deterministic router in `dashboard/ask.py` answers or asks a targeted clarification.

## Supported question types

It supports the twelve official questions, filtered operational KPIs, city rankings and comparisons, both accounting scenarios, exact repeat rates for supported full-window city/arm unions, experiment effects and uncertainty, daytime cohorts, the archived four-week forecast, break-even scenarios, project explanations, basic analytical concepts and business-reasoning questions grounded in verified results. Greetings receive a brief welcome. Irrelevant questions are redirected. Individual customer/order requests are explicitly refused. Complex requests may return multiple supported metrics; ambiguous scope is clarified instead of guessed.

## Scope and limitations

The experiment view keeps the complete assigned-user population and both arms. Shared fixed store costs are accounting allocations and are not treated as treatment-caused expenses. Retrospective night-customer comparisons are descriptive. Forecasts are archived estimates, not later actuals. Repeat rates require the full eight-week night window. Gemini intent errors never authorize SQL, code, filesystem access, private records or fabricated values. Conversation context is bounded to the current question and one prior assistant turn. Each session is capped at 40 attempted Gemini requests; each request has a short timeout and at most one retry.

## Configuration

Local `.env` (ignored by Git): `GEMINI_API_KEY=...` and optionally `GEMINI_MODEL=gemini-3.5-flash-lite`. Streamlit Cloud Secrets use top-level TOML keys with the same names. Tests set `ZIPTO_DISABLE_GEMINI=1` so automated runs never contact the provider. Do not place a real key in source, issue text, logs, screenshots or Git.

## Main code and tests

- `dashboard/gemini_client.py`: key/model loading, bounded Gemini call and schema validation.
- `dashboard/intent_engine.py`: direct validated-intent execution over public aggregates.
- `dashboard/ask.py`: deterministic fallback, privacy refusal, project/concept help and conversation follow-up rules.
- `streamlit_app.py`: chat UI, session cap and stale-callable recovery adapter.
- `tests/test_gemini_intent.py`, `tests/test_ask_data.py`: mocked provider failures, numerical routing and chat behavior.
