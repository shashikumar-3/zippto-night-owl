# Dashboard deployment

## Local and clean-checkout run
Install the pinned direct dependencies with `python -m pip install -r requirements.txt`, then run `python -m streamlit run streamlit_app.py`. The runtime needs only `streamlit_app.py`, `dashboard/logic.py`, and committed aggregate files in `dashboard/data/`. It must not require `D:\zipto`, raw data, local Parquet, credentials or secret environment variables. To regenerate the aggregates offline, canonical local datasets are required: `python scripts/export_dashboard_data.py`.

## Streamlit Community Cloud
The deployment uses GitHub repository `shashikumar-3/zippto-night-owl`, branch `main`, entrypoint `streamlit_app.py`, with Python compatible with the pinned dependencies in `requirements.txt`. Gemini is optional; without a key, the deterministic assistant fallback remains available. To enable Gemini, add these top-level TOML settings in Streamlit Cloud App settings ? Secrets: `GEMINI_API_KEY = "your_key_here"` and `GEMINI_MODEL = "gemini-3.5-flash-lite"`. Never commit the real key. Local `.env` is ignored by Git. The known URL is recorded below. The original Phase 6 dashboard was browser-checked with four sections and scenario switching. The Phase 7 update has not been verified live.

Live dashboard: [https://zippto-night-owl-an.streamlit.app/](https://zippto-night-owl-an.streamlit.app/).

Deployment status: an earlier deployment exists, but current Phase 7 deployment status is unverified. A web fetch returned inaccessible and Python urllib encountered an HTTP 303 redirect loop. Do not treat repository publication, AppTest, or the isolated health endpoint as proof that Streamlit Cloud has completed its update. The public URL is available for a manual signed-out check; allow several seconds for cold start.

For an additional anonymous-access check, open the URL above in a signed-out/private window and allow the cold start to finish. A Git push or local health endpoint alone is not evidence of deployment.


## Gemini chatbot acceptance

The app makes one bounded structured-intent request per question when configured, with at most one retry and an eight-second timeout. Numerical answers come only from committed aggregate assets. On provider failure the deterministic engine remains available. After changing Cloud Secrets, reboot the app. Acceptance checks: submit the Hyderabad per-order loss question, free-delivery profitability, ?What about Scenario B?? after it, the daytime-customer question, Mumbai forecast and night on-time question; confirm an explicit refusal for individual order history; confirm fallback if the key is removed. The public deployment has not yet been reverified for this Gemini change.
