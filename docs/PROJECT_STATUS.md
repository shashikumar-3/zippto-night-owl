# Project status

Updated 25 December 2026.

## Completed and preserved
- Phases 0–2: source audit, deterministic cleaning, reconciliation, and validation.
- Phase 3: canonical financial ledger, both refund scenarios, complete 896 store-night calendar, waterfall and unit economics.
- Phase 4: all twelve official SQL answers with independent checks.
- Phase 5: intention-to-treat experiment analysis, randomisation diagnostics, intervals, weekly attenuation and incremental variable economics.
- Phase 6A–6D: corrected aggregate data and KPI logic; four-section Streamlit dashboard; frozen experiment integration; regression, privacy and isolated deployment checks.

The validated full-window answers remain 173,726 post-launch delivered orders, gross GMV ₹97,003,805.44, net GMV ₹95,121,024.41, AOV ₹558.372411 and on-time 119,702/173,726 = 68.902755%. Night repeat is 7,687/8,968 = 85.7159%. Q4 and Q5 SQL answers are unchanged.

## Current authorized work
- Phase 6E: complete; commit `1c544e29c3aead1b4e6a6ea761009563178eb784` is pushed and a fresh clone passed app render/health checks.
- Phase 6F: deployed at [Zippto Night Operations Command Center](https://zippto-night-owl-an.streamlit.app/). Browser review confirmed all four sections and the Experiment Lab recommendation; scenario B switched successfully. The initial shell took several seconds to load the dashboard. Signed-out/incognito access has not been separately tested.

## Phase 7 bonus implementation (current work)
- 7A daytime customer analysis: computed on equal 56-day windows, keeps the 42,000 assigned population and reports retrospective night-customer cohorts separately from randomized ITT. Night customers: 8,968; 7,740 also placed a daytime order; 6,224 placed at least two daytime orders. Descriptive cohort/day-frequency comparison cannot establish cannibalization. Scenario A/B aggregates and independent canonical checks are present.
- 7B forecast: daily post-launch data through 2026-11-22 only; 56 observations and no pre-launch structural zeros. Rolling-origin comparison selected seven-day moving averages by city. Four-week portfolio point forecast is 14,152 orders; 80% conditional residual-block range 13,961–14,299, based on only four aligned residual blocks.
- 7C Ask the Data: public-aggregate semantic assistant; optional Gemini structured intent extraction; no arbitrary SQL/Python execution or customer-level data. Supports official questions, filtered KPIs, experiment, daytime and forecast topics, with clarification/rejection for unsupported scopes. Thirty-plus prompts are covered by tests.
- 7D dashboard integration: all seven sections render in the isolated simulation and fresh GitHub clone. The local full pytest and analytical checks pass; Phase 7 code is committed and pushed. Fresh clone SHA `e40422123a539a2950038caf2a188c53c6e4f6fa` passed dependency, section, filter, scenario, Ask-the-Data and health checks. A following documentation-only commit updates final status without changing the app or public assets. Updated Streamlit Cloud deployment verification remains pending because the URL fetch returned inaccessible/redirect-loop responses from this environment.

Phase 6 evidence is in `outputs/validation/dashboard_*.json` and `docs/PHASE6_PROGRESS.md`. Desktop browser review previously covered the four-section app. Phase 7 screenshot and narrow-screen checks have not been performed; peak memory was not measured.

## Architecture and limits
Canonical data remains local and ignored. The dashboard uses only compact aggregate assets in `dashboard/data/`; it does not need raw or user-level data at runtime. Repeat filters are exact only for full-window night queries across supported city unions and assignment-arm selections. Global experiment effects preserve both arms and all assigned users. Allocated fixed costs are not causal treatment expenses.


## Phase 7F ? Gemini chatbot integration (current release work)
- `.env` key is loaded without printing it; `.env` is Git-ignored and untracked. The user-supplied environment variable name had trailing whitespace, which the loader now trims.
- Real Gemini API connectivity was tested. Google returned 404 for the prior `gemini-2.5-flash` configuration and recommended `gemini-3.5-flash-lite`; after switching, a live structured extraction passed. A first schema request also revealed an unsupported `additional_properties` field from the Pydantic schema; the integration now removes that unsupported JSON Schema keyword, and the live request validated.
- Structured intents execute directly in `dashboard/intent_engine.py`; the previous intent-to-keyword-query conversion was removed. All values still come from validated public aggregates. API timeout/retry, strict validation, privacy checks, deterministic fallback and a 40-attempt session cap are in place.
- Final local release gates passed: full pytest 54/54, Gemini and Ask the Data focused tests 20/20, dependency check clean, seven-section AppTest and isolated Streamlit health `ok`. A real Gemini structured request succeeded locally and its intent produced the verified experiment answer. GitHub publication and a post-push depth-1 clone smoke check passed; Streamlit Cloud production for this update remains unverified.
