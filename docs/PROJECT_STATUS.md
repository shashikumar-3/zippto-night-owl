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
- Phase 6E: local review, documentation, test/privacy gate completed; GitHub commit/push and pushed-clone verification are in progress.
- Phase 6F: Streamlit Community Cloud sign-in is required. No public deployment is claimed until the account-authorized publish and anonymous URL checks succeed.

Phase 7 is not started. Chrome review covered overview/profitability; a 1960x887 browser screenshot was captured but not saved. Narrow-screen layout and peak memory are not measured. Public deployment remains unverified. Phase 6 evidence is in `outputs/validation/dashboard_*.json` and `docs/PHASE6_PROGRESS.md`.

## Architecture and limits
Canonical data remains local and ignored. The dashboard uses only compact aggregate assets in `dashboard/data/`; it does not need raw or user-level data at runtime. Repeat filters are exact only for full-window night queries across supported city unions and assignment-arm selections. Global experiment effects preserve both arms and all assigned users. Allocated fixed costs are not causal treatment expenses.
