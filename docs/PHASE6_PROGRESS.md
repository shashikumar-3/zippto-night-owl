# Phase 6 execution record

## 6A–6D validated before final publication
- Corrected an earlier completion message that combined day-only totals with all-day-and-night order count. Canonical SQL/cube totals: 173,726 orders; ₹97,003,805.44 gross GMV; ₹95,121,024.41 net GMV; ₹558.372411 AOV; 119,702/173,726 on-time (68.902755%). Repeat count: 7,687/8,968 (85.7159%).
- Public aggregate export contains 20 small CSV/JSON assets (334,324 bytes in the recorded check). It omits customer/order identifiers and keeps city/date diagnostics at a minimum count of five.
- KPI logic calculates weighted ratios from sums, uses exact repeat numerators/denominators for 45 city-union/arm combinations, and makes unsupported partial-week or non-night repeat metrics unavailable.
- Dashboard has four sections: Executive Overview, Profitability Lab, Experiment Lab and Operational Diagnostics. Global experiment estimates keep both original assignment arms and zero-order users; experiment filters are separate from operational filters.
- Recorded earlier checks: 504 filter/scenario cases, 45 repeat union/arm cases; 24 foundation, 148 finance, 21 experiment checks; 27 pytest tests. Re-run evidence during Phase 6E before treating these as final.

## Phase 6E–6F in progress
Final documentation, visual review, full test run, privacy review, commit/push and real pushed-clone verification must be completed for 6E. Streamlit Community Cloud deployment and anonymous public URL verification are 6F and must not be inferred from local tests or GitHub publication.

## Known limitations
The isolated check is an explicit-file pre-commit simulation, not a remote Git clone. Public deployment has not yet been verified. The app’s fixed store cost is an accounting allocation; closing an hour does not make that cost automatically avoidable. Repeat rate is unavailable for partial-week/hour filters.

## Phase 6E local gate (25 December 2026)
- Cleaning pipeline PASS: 24/24 checks; 340,249 raw rows, 3,702 duplicate copies removed, 102,224 raw UTC rows, 316,981 delivered orders; DuckDB 512 MB/one thread.
- Financial analysis PASS: 148/148 checks; 896 store-nights, zero empty nights in this observed window, INR 2,060,800 fixed cost.
- Experiment analysis PASS: 21 checks; all 42,000 assigned users retained (20,902 control, 21,098 treatment).
- Aggregate export PASS: 21 files, 335,271 bytes. Isolated runtime PASS: four sections rendered in 2.34 seconds and health endpoint returned `ok`; missing-asset path handled.
- Full pytest PASS: 27 tests in 46.74 seconds. `git diff --check` PASS.
- Chrome review opened the local dashboard and reviewed overview/profitability; screenshot tool captured a 1960x887 image. No screenshot file was saved. Narrow viewport and peak memory were not measured.
- Community Cloud URL `https://zippto-night-owl-an.streamlit.app/` is live. Browser review confirmed all four sections and the experiment recommendation; scenario B switched. Initial Streamlit shell took several seconds to load. Signed-out/incognito access has not been separately tested.

After that local gate, commit `1c544e29c3aead1b4e6a6ea761009563178eb784` was pushed and fetched; local and remote SHAs matched. A real depth-1 clone from GitHub matched the same SHA. Its fresh virtual environment installed `requirements.txt`; clone AppTest rendered all four sections, changed to scenario B, Mumbai and week 8 with zero exceptions, and the Streamlit health endpoint returned `ok`. No raw data was present and app/runtime source had no `D:\zipto` reference. This is the current 6E evidence.
