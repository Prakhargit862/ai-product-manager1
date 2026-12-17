# 🚀 AI Product Manager

Streamlit app that turns a project idea into requirements, tasks, a weekly timeline and risks using a LangGraph workflow (`graph.py`, `nodes.py`, `state.py`), then tracks team progress and exports PDF reports.

## Run locally
```bash
pip install -r requirements.txt
streamlit run app.py
```
Demo login: `admin` / `1234`. Override with `APP_USER` / `APP_PASS` (env vars or `.streamlit/secrets.toml`).
Optional email reports need `EMAIL_USER` and `EMAIL_PASS` (Gmail app password).

## Deploy free
Streamlit Community Cloud: push this folder to GitHub, then share.streamlit.io -> New app -> pick the repo and `app.py`.
Add `APP_USER`, `APP_PASS` (and optional email vars) under **Advanced settings -> Secrets**.
Note: the SQLite progress file resets when the app restarts on free hosting.
