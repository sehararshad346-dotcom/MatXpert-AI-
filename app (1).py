import os
import io
import json
from urllib.parse import urlparse

import pandas as pd
import streamlit as st
from groq import Groq

st.set_page_config(page_title="AI Material Selection Assistant", page_icon="⚙️", layout="wide")

REQUIRED_COLUMNS = [
    "Material", "Family", "Condition", "Yield_Strength_MPa",
    "Density_g_cm3", "Hardness_HB", "Relative_Cost_Rating_1_10",
]
IMPORTANCE_WEIGHTS = {"Low": 0.10, "Medium": 0.25, "High": 0.40, "Critical": 0.60}

st.markdown("""
<style>
.block-container {padding-top: 1.5rem; max-width: 1250px;}
.hero {padding: 1.4rem; border: 1px solid rgba(128,128,128,.25); border-radius: 16px; text-align: center; margin-bottom: 1rem;}
.hero h1 {margin: 0; font-size: 2.2rem;}
.muted {opacity: .72;}
</style>
""", unsafe_allow_html=True)
st.markdown("""
<div class="hero">
<h1>⚙️ AI Material Selection Assistant</h1>
<p class="muted">Data-driven material screening with a Groq-powered engineering assistant</p>
</div>
""", unsafe_allow_html=True)


def get_api_key():
    try:
        return st.secrets.get("GROQ_API_KEY", "")
    except Exception:
        return os.getenv("GROQ_API_KEY", "")


@st.cache_data(show_spinner=False)
def read_csv(file_bytes):
    df = pd.read_csv(io.BytesIO(file_bytes))
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError("Missing required CSV columns: " + ", ".join(missing))
    for col in REQUIRED_COLUMNS[3:]:
        df[col] = pd.to_numeric(df[col], errors="coerce")
    df = df.dropna(subset=REQUIRED_COLUMNS).copy()
    df = df[df["Density_g_cm3"] > 0]
    df = df[df["Relative_Cost_Rating_1_10"].between(1, 10)]
    if df.empty:
        raise ValueError("The CSV has no valid material rows after validation.")
    return df.reset_index(drop=True)


@st.cache_data(ttl=3600, show_spinner=False)
def load_github_csv(csv_url):
    # Accept a GitHub raw URL. Standard github.com/blob links are converted to raw URLs.
    if "github.com" in csv_url and "/blob/" in csv_url:
        csv_url = csv_url.replace("github.com", "raw.githubusercontent.com").replace("/blob/", "/")
    if not csv_url.startswith(("https://", "http://")):
        raise ValueError("Enter a valid HTTPS GitHub raw CSV URL.")
    import requests
    response = requests.get(csv_url, timeout=20)
    response.raise_for_status()
    return read_csv(response.content)


def get_default_database(csv_url):
    if csv_url.strip():
        return load_github_csv(csv_url.strip()), "GitHub CSV"
    local_path = "material_selection_dataset_v2.csv"
    if os.path.exists(local_path):
        with open(local_path, "rb") as f:
            return read_csv(f.read()), "Repository CSV file"
    raise FileNotFoundError(
        "Add your GitHub CSV URL in the sidebar, or place material_selection_dataset_v2.csv beside app.py."
    )


def suggested_constraints(df):
    # Conservative starting points based on this dataset; user can edit or set any limit to zero.
    strength = float(df["Yield_Strength_MPa"].quantile(0.25))
    density = float(df["Density_g_cm3"].quantile(0.75))
    hardness = float(df["Hardness_HB"].quantile(0.25))
    return strength, density, hardness


def calculate_scores(df, strength_level, weight_level, hardness_level, cost_level,
                     min_strength, max_density, min_hardness):
    results = df.copy()
    if min_strength > 0:
        results = results[results["Yield_Strength_MPa"] >= min_strength]
    if max_density > 0:
        results = results[results["Density_g_cm3"] <= max_density]
    if min_hardness > 0:
        results = results[results["Hardness_HB"] >= min_hardness]
    if results.empty:
        return results

    criteria = {
        "Strength_Score": ("Yield_Strength_MPa", True),
        "Weight_Score": ("Density_g_cm3", False),
        "Hardness_Score": ("Hardness_HB", True),
        "Cost_Score": ("Relative_Cost_Rating_1_10", False),
    }
    for score_col, (source_col, higher_is_better) in criteria.items():
        low, high = results[source_col].min(), results[source_col].max()
        if high == low:
            results[score_col] = 1.0
        elif higher_is_better:
            results[score_col] = (results[source_col] - low) / (high - low)
        else:
            results[score_col] = (high - results[source_col]) / (high - low)

    weights = {
        "Strength_Score": IMPORTANCE_WEIGHTS[strength_level],
        "Weight_Score": IMPORTANCE_WEIGHTS[weight_level],
        "Hardness_Score": IMPORTANCE_WEIGHTS[hardness_level],
        "Cost_Score": IMPORTANCE_WEIGHTS[cost_level],
    }
    total_weight = sum(weights.values())
    results["Suitability_Percentage"] = sum(
        results[col] * weight for col, weight in weights.items()
    ) / total_weight * 100
    return results.sort_values("Suitability_Percentage", ascending=False).reset_index(drop=True)


def call_groq(messages, model):
    key = get_api_key()
    if not key:
        raise RuntimeError("Groq API key not found. Add GROQ_API_KEY to Streamlit Secrets.")
    client = Groq(api_key=key)
    completion = client.chat.completions.create(
        model=model, messages=messages, temperature=0.25, max_tokens=1200
    )
    return completion.choices[0].message.content


# Sidebar configuration: original Groq controls are retained.
with st.sidebar:
    st.header("⚙️ Configuration")
    model_name = st.text_input(
        "Groq model", value="llama-3.3-70b-versatile",
        help="Use a model ID currently available in your Groq account."
    )
    st.caption("Store GROQ_API_KEY in Streamlit Secrets; do not put it in this file.")
    st.divider()
    st.subheader("Material database")
    github_csv_url = st.text_input(
        "GitHub CSV URL",
        value=st.secrets.get("MATERIAL_CSV_URL", "") if hasattr(st, "secrets") else "",
        placeholder="https://raw.githubusercontent.com/username/repository/main/material_selection_dataset_v2.csv",
        help="Paste the raw GitHub URL of your 101-record CSV. You can also set MATERIAL_CSV_URL in Streamlit Secrets."
    )
    uploaded_csv = st.file_uploader("Or upload your own material CSV", type=["csv"])
    st.caption("Uploaded CSV is used for this session only. It does not overwrite the GitHub file.")

# Load uploaded data first; otherwise load GitHub default (or local repository CSV).
source_label = ""
try:
    if uploaded_csv is not None:
        df = read_csv(uploaded_csv.getvalue())
        source_label = "User-uploaded CSV"
    else:
        df, source_label = get_default_database(github_csv_url)
except Exception as exc:
    df = None
    st.sidebar.error(f"Database loading issue: {exc}")

if df is not None:
    st.sidebar.success(f"{len(df)} valid material records loaded · {source_label}")

# Keep the original three-tab experience.
tab_select, tab_chat, tab_database = st.tabs(
    ["🔎 Material Selection", "🤖 AI Engineering Assistant", "📊 Database"]
)

with tab_select:
    st.subheader("Engineering requirements")
    if df is None:
        st.warning("Add the GitHub CSV URL or upload a valid material database in the sidebar.")
    else:
        left, right = st.columns(2)
        with left:
            application = st.selectbox(
                "Intended application",
                ["General Engineering", "Automotive", "Aerospace", "Structural", "Machinery", "Other"]
            )
            strength_level = st.select_slider(
                "Importance of high yield strength",
                options=["Low", "Medium", "High", "Critical"], value="Medium"
            )
            weight_level = st.select_slider(
                "Importance of low density / weight",
                options=["Low", "Medium", "High", "Critical"], value="Medium"
            )
        with right:
            hardness_level = st.select_slider(
                "Importance of hardness / wear resistance",
                options=["Low", "Medium", "High", "Critical"], value="Medium"
            )
            cost_level = st.select_slider(
                "Importance of low cost",
                options=["Low", "Medium", "High", "Critical"], value="Medium"
            )

        st.subheader("Engineering constraints")
        default_strength, default_density, default_hardness = suggested_constraints(df)
        c1, c2, c3 = st.columns(3)
        min_strength = c1.number_input(
            "Minimum yield strength (MPa)", min_value=0.0,
            value=default_strength, step=10.0, key="minimum_strength_input"
        )
        max_density = c2.number_input(
            "Maximum density (g/cm³)", min_value=0.0,
            value=default_density, step=0.1, key="maximum_density_input"
        )
        min_hardness = c3.number_input(
            "Minimum hardness (HB)", min_value=0.0,
            value=default_hardness, step=5.0, key="minimum_hardness_input"
        )
        st.caption("Suggested starting limits are calculated from the loaded database. Set a limit to 0 to disable that constraint.")
        display_count = st.number_input(
            "Number of recommendations to display", min_value=1,
            max_value=max(1, len(df)), value=min(5, len(df)), step=1
        )

        if st.button("⚙️ GENERATE MATERIAL RECOMMENDATIONS", type="primary", use_container_width=True):
            ranked = calculate_scores(
                df, strength_level, weight_level, hardness_level, cost_level,
                min_strength, max_density, min_hardness
            )
            st.session_state["ranked_results"] = ranked
            st.session_state["selection_context"] = {
                "application": application,
                "strength_priority": strength_level,
                "weight_priority": weight_level,
                "hardness_priority": hardness_level,
                "cost_priority": cost_level,
                "minimum_strength_MPa": min_strength,
                "maximum_density_g_cm3": max_density,
                "minimum_hardness_HB": min_hardness,
                "database_source": source_label,
            }

        ranked = st.session_state.get("ranked_results")
        if ranked is not None:
            if ranked.empty:
                st.error("No database material satisfies all entered constraints. Relax one or more limits.")
            else:
                visible = ranked.head(int(display_count))
                best = visible.iloc[0]
                st.success(f"Ranking completed from {source_label}. {len(ranked)} materials qualified.")
                a, b = st.columns([2, 1])
                with a:
                    st.markdown("### 🏆 Best database match")
                    st.title(str(best["Material"]))
                    st.metric("Suitability score", f'{best["Suitability_Percentage"]:.1f}%')
                    st.write(f'**Family:** {best["Family"]}  |  **Condition:** {best["Condition"]}')
                with b:
                    st.metric("Yield strength", f'{best["Yield_Strength_MPa"]:.1f} MPa')
                    st.metric("Density", f'{best["Density_g_cm3"]:.2f} g/cm³')
                    st.metric("Hardness", f'{best["Hardness_HB"]:.1f} HB')
                    st.metric("Relative cost rating", f'{best["Relative_Cost_Rating_1_10"]:.1f}/10')

                st.markdown("### Top-ranked materials")
                display_cols = REQUIRED_COLUMNS + ["Suitability_Percentage"]
                st.dataframe(visible[display_cols], use_container_width=True, hide_index=True)
                st.bar_chart(visible.set_index("Material")["Suitability_Percentage"], y_label="Suitability (%)")
                st.caption("The requested count controls display only. It does not force materials to qualify; all qualifying materials are ranked first.")
                report = {
                    "selection_context": st.session_state.get("selection_context", {}),
                    "ranked_materials": visible[display_cols].to_dict(orient="records"),
                    "total_qualified": int(len(ranked)),
                }
                st.download_button(
                    "Download ranking as JSON", data=json.dumps(report, indent=2, default=str),
                    file_name="material_selection_results.json", mime="application/json"
                )

with tab_chat:
    st.subheader("Ask the AI engineering assistant")
    st.write("Ask about material properties, compare database materials, or request an explanation of your latest ranking.")
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []
    for message in st.session_state.chat_history:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Example: Compare the top two materials and explain the trade-offs.")
    if prompt:
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        context_parts = []
        if df is not None:
            context_parts.append(
                "MATERIAL DATABASE (authoritative for numerical values in this app):\n"
                + df[REQUIRED_COLUMNS].head(150).to_csv(index=False)
            )
        ranked = st.session_state.get("ranked_results")
        if ranked is not None and not ranked.empty:
            context_parts.append(
                "LATEST PYTHON-CALCULATED RANKING:\n"
                + ranked.head(15)[REQUIRED_COLUMNS + ["Suitability_Percentage"]].to_csv(index=False)
            )
            context_parts.append(
                "LATEST USER REQUIREMENTS:\n" + json.dumps(st.session_state.get("selection_context", {}))
            )
        system_message = (
            "You are an engineering materials assistant for educational decision support. "
            "Answer clearly and explain engineering trade-offs. Treat supplied CSV data as the "
            "only authoritative source for numerical values about materials in this app. "
            "Never invent a database value. If a requested material or property is absent, say "
            "it is not present in the database. Distinguish general engineering knowledge from "
            "database values. Do not claim a recommendation is certified or safe for real-world use. "
            "Mention that final selection requires validation against service conditions, standards, "
            "manufacturing, corrosion, fatigue, temperature and safety requirements. "
            "If no database context is supplied, answer conceptually and say so.\n\n"
            + "\n\n".join(context_parts)
        )
        messages = [{"role": "system", "content": system_message}]
        messages.extend(st.session_state.chat_history[-10:])
        with st.chat_message("assistant"):
            with st.spinner("Groq is generating a response..."):
                try:
                    answer = call_groq(messages, model_name)
                    st.markdown(answer)
                    st.session_state.chat_history.append({"role": "assistant", "content": answer})
                except Exception as exc:
                    error_text = f"AI request failed: {exc}"
                    st.error(error_text)
                    st.session_state.chat_history.append({"role": "assistant", "content": error_text})
    if st.button("Clear chat"):
        st.session_state.chat_history = []
        st.rerun()

with tab_database:
    st.subheader("Material database")
    if df is None:
        st.info("Load a GitHub CSV or upload a CSV in the sidebar to view its contents.")
    else:
        st.write(f"**{len(df)} valid records** · Source: {source_label}")
        st.dataframe(df, use_container_width=True, hide_index=True)
        st.download_button(
            "Download cleaned database", data=df.to_csv(index=False).encode("utf-8"),
            file_name="cleaned_material_database.csv", mime="text/csv"
        )

st.divider()
st.caption(
    "Educational decision-support tool. AI-generated explanations can be incorrect; "
    "verify engineering decisions using authoritative data, standards and qualified review."
)
