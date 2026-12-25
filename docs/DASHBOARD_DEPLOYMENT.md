# Dashboard deployment

## Local and clean-checkout run
Install the pinned direct dependencies with `python -m pip install -r requirements.txt`, then run `python -m streamlit run streamlit_app.py`. The runtime needs only `streamlit_app.py`, `dashboard/logic.py`, and committed aggregate files in `dashboard/data/`. It must not require `D:\zipto`, raw data, local Parquet, credentials or secret environment variables. To regenerate the aggregates offline, canonical local datasets are required: `python scripts/export_dashboard_data.py`.

## Streamlit Community Cloud
The deployment uses GitHub repository `shashikumar-3/zippto-night-owl`, branch `main`, entrypoint `streamlit_app.py`, with Python compatible with the pinned dependencies in `requirements.txt`. No secrets are required. The known URL is recorded below. The original Phase 6 dashboard was browser-checked with four sections and scenario switching. The Phase 7 update has not been verified live.

Live dashboard: [https://zippto-night-owl-an.streamlit.app/](https://zippto-night-owl-an.streamlit.app/).

Deployment status: an earlier deployment exists, but current Phase 7 deployment status is unverified. A web fetch returned inaccessible and Python urllib encountered an HTTP 303 redirect loop. Do not treat repository publication, AppTest, or the isolated health endpoint as proof that Streamlit Cloud has completed its update. The public URL is available for a manual signed-out check; allow several seconds for cold start.

For an additional anonymous-access check, open the URL above in a signed-out/private window and allow the cold start to finish. A Git push or local health endpoint alone is not evidence of deployment.
