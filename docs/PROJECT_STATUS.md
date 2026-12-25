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

Phase 7 is not started. Chrome review covered the deployed dashboard at desktop size; a 1960x887 screenshot was captured but not saved. Narrow-screen layout and peak memory were not measured. Phase 6 evidence is in `outputs/validation/dashboard_*.json` and `docs/PHASE6_PROGRESS.md`.

## Architecture and limits
Canonical data remains local and ignored. The dashboard uses only compact aggregate assets in `dashboard/data/`; it does not need raw or user-level data at runtime. Repeat filters are exact only for full-window night queries across supported city unions and assignment-arm selections. Global experiment effects preserve both arms and all assigned users. Allocated fixed costs are not causal treatment expenses.
