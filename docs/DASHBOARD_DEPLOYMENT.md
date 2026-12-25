# Dashboard deployment

## Local and clean-checkout run
Install the pinned direct dependencies with `python -m pip install -r requirements.txt`, then run `python -m streamlit run streamlit_app.py`. The runtime needs only `streamlit_app.py`, `dashboard/logic.py`, and committed aggregate files in `dashboard/data/`. It must not require `D:\zipto`, raw data, local Parquet, credentials or secret environment variables. To regenerate the aggregates offline, canonical local datasets are required: `python scripts/export_dashboard_data.py`.

## Streamlit Community Cloud
The intended deployment is GitHub repository `shashikumar-3/zippto-night-owl`, branch `main`, entrypoint `streamlit_app.py`, with Python compatible with the pinned dependencies in `requirements.txt`. No secrets are required. Select the repository/branch/file in Streamlit Community Cloud, deploy, then open the resulting URL in a signed-out/private browser and verify each section and the scenario/filter controls. Only after that test should the URL be recorded here and in README.

Deployment status: pending genuine Community Cloud deployment and anonymous URL verification. A Git push or local health endpoint is not evidence of public deployment.

The available browser session reached the Streamlit sign-in page but was not authenticated. No deployment URL is available. After signing in, select `shashikumar-3/zippto-night-owl`, branch `main`, entrypoint `streamlit_app.py`, deploy, then verify all four sections in a signed-out/private browser. A Git push or local health endpoint is not evidence of public deployment.
