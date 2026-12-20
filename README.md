# AI Material Selection Assistant

A Streamlit application that combines:
- A deterministic Python material-ranking engine
- A Groq-powered conversational engineering assistant
- CSV upload, material database viewing, comparison and export

## 1. Project files

- `app.py` — main application
- `requirements.txt` — Python dependencies

## 2. Required CSV format

Upload a CSV with these exact column names:

```csv
Material,Family,Condition,Yield_Strength_MPa,Density_g_cm3,Hardness_HB,Relative_Cost_Rating_1_10
```

Numeric columns must contain numeric values. The app ranks only materials present in the uploaded database.

## 3. Run locally

Use Python 3.10 or newer.

```bash
python -m venv .venv
```

Activate the environment, then:

```bash
pip install -r requirements.txt
```

Create `.streamlit/secrets.toml`:

```toml
GROQ_API_KEY = "gsk_your_key_here"
```

Do not upload `secrets.toml` to GitHub. It is ignored by the included `.gitignore`.

Run:

```bash
streamlit run app.py
```

You can also set `GROQ_API_KEY` as an environment variable instead of using `secrets.toml`.

## 4. Deploy with GitHub + Streamlit Community Cloud

1. Create a GitHub repository.
2. Upload `app.py`, `requirements.txt`, `README.md`, and `.gitignore`.
3. Do not commit your API key or `.streamlit/secrets.toml`.
4. Open Streamlit Community Cloud and connect your GitHub account.
5. Create a new app, select your repository, branch, and `app.py`.
6. In the app's Advanced settings / Secrets, add:

```toml
GROQ_API_KEY = "gsk_your_key_here"
```

7. Deploy. Upload your material CSV through the app sidebar.

## 5. Important engineering note

The Python ranking is a weighted, normalized comparison of the uploaded data. The Groq model generates explanations and answers questions; it does not validate material properties or replace engineering standards. Treat the output as preliminary decision support, not a certified material-selection decision.

The default Groq model ID in the sidebar is `llama-3.3-70b-versatile`. If that model is unavailable to your account, choose a currently available chat model in Groq and enter its model ID in the sidebar.
