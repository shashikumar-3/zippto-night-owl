# Dashboard deployment

## Local and clean-checkout run
Install the pinned direct dependencies with `python -m pip install -r requirements.txt`, then run `python -m streamlit run streamlit_app.py`. The runtime needs only `streamlit_app.py`, `dashboard/logic.py`, and committed aggregate files in `dashboard/data/`. It must not require `D:\zipto`, raw data, local Parquet, credentials or secret environment variables. To regenerate the aggregates offline, canonical local datasets are required: `python scripts/export_dashboard_data.py`.

## Streamlit Community Cloud
The deployment uses GitHub repository `shashikumar-3/zippto-night-owl`, branch `main`, entrypoint `streamlit_app.py`, with Python compatible with the pinned dependencies in `requirements.txt`. No secrets are required. The live URL is recorded below. Browser verification confirmed all four sections and scenario switching; signed-out/private verification remains outstanding.

Live dashboard: [https://zippto-night-owl-an.streamlit.app/](https://zippto-night-owl-an.streamlit.app/).

Deployment status: deployed. Browser review confirmed all four sections, the experiment recommendation, and scenario B switching. The initial app shell appeared before dashboard content; allow several seconds for cold start. Signed-out/incognito access has not been separately tested.

For an additional anonymous-access check, open the URL above in a signed-out/private window and allow the cold start to finish. A Git push or local health endpoint alone is not evidence of deployment.
