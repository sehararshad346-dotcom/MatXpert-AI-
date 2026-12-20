import streamlit as st
import csv
import os
import io
import matplotlib.pyplot as plt


# ============================================================
# PAGE CONFIGURATION
# ============================================================

st.set_page_config(
    page_title="Material Selection Assistant",
    page_icon="⚙️",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ============================================================
# CUSTOM PROFESSIONAL CSS
# ============================================================

st.markdown(
    """
    <style>

    /* Main application */

    .main {
        padding-top: 1rem;
    }


    /* Main title */

    .project-title {
        font-size: 42px;
        font-weight: 700;
        text-align: center;
        margin-bottom: 5px;
    }


    .project-subtitle {
        text-align: center;
        font-size: 18px;
        margin-bottom: 30px;
    }


    /* Information cards */

    .info-card {
        padding: 20px;
        border-radius: 12px;
        border: 1px solid #d9d9d9;
        background-color: #f8f9fa;
        text-align: center;
        margin-bottom: 15px;
    }


    .info-card-title {
        font-size: 14px;
        font-weight: 600;
    }


    .info-card-value {
        font-size: 25px;
        font-weight: 700;
        margin-top: 5px;
    }


    /* Recommended material */

    .recommendation-box {
        padding: 28px;
        border-radius: 15px;
        border: 2px solid #d9d9d9;
        background-color: #f8f9fa;
        margin-top: 15px;
        margin-bottom: 20px;
    }


    .recommendation-title {
        font-size: 16px;
        font-weight: 600;
    }


    .recommendation-material {
        font-size: 32px;
        font-weight: 700;
        margin-top: 8px;
    }


    .recommendation-score {
        font-size: 26px;
        font-weight: 700;
        margin-top: 10px;
    }


    /* Alternative cards */

    .alternative-card {
        padding: 18px;
        border-radius: 12px;
        border: 1px solid #d9d9d9;
        background-color: #ffffff;
        min-height: 145px;
        margin-bottom: 10px;
    }


    .alternative-rank {
        font-size: 22px;
        font-weight: 700;
    }


    .alternative-name {
        font-size: 20px;
        font-weight: 600;
        margin-top: 5px;
    }


    .alternative-score {
        font-size: 17px;
        margin-top: 8px;
    }


    /* Explanation box */

    .explanation-box {
        padding: 22px;
        border-radius: 12px;
        border: 1px solid #d9d9d9;
        background-color: #f8f9fa;
        line-height: 1.7;
        margin-top: 10px;
        margin-bottom: 20px;
    }


    /* Section headings */

    .section-heading {
        font-size: 27px;
        font-weight: 700;
        margin-top: 25px;
        margin-bottom: 15px;
    }


    /* Footer */

    .footer {
        text-align: center;
        margin-top: 40px;
        padding-top: 20px;
        border-top: 1px solid #d9d9d9;
        font-size: 13px;
    }

    </style>
    """,
    unsafe_allow_html=True
)


# ============================================================
# DATABASE FILE
# ============================================================

# Keep the 101-record CSV in the same GitHub repository as app.py.
# The app loads this file automatically when no user file is uploaded.
DATA_FILE = "material_selection_dataset_v2.csv"


# ============================================================
# REQUIRED DATABASE COLUMNS
# ============================================================

REQUIRED_COLUMNS = [
    "Material",
    "Family",
    "Condition",
    "Yield_Strength_MPa",
    "Density_g_cm3",
    "Hardness_HB",
    "Relative_Cost_Rating_1_10"
]

NUMERIC_COLUMNS = [
    "Yield_Strength_MPa",
    "Density_g_cm3",
    "Hardness_HB",
    "Relative_Cost_Rating_1_10"
]


# ============================================================
# LOAD AND VALIDATE MATERIAL DATABASE
# ============================================================

def clean_material_data(raw_rows, fieldnames):
    if not fieldnames:
        raise ValueError("The CSV file does not contain column names.")

    missing_columns = [
        column for column in REQUIRED_COLUMNS
        if column not in fieldnames
    ]

    if missing_columns:
        raise ValueError(
            "The following required columns are missing from the CSV file: "
            + ", ".join(missing_columns)
        )

    cleaned_data = []
    skipped_rows = 0

    for raw_row in raw_rows:
        try:
            row = dict(raw_row)

            for column in REQUIRED_COLUMNS:
                if row.get(column) is None:
                    raise ValueError("Missing value")

            for column in NUMERIC_COLUMNS:
                row[column] = float(row[column])

            if row["Density_g_cm3"] <= 0:
                raise ValueError("Density must be greater than zero")

            if not 1 <= row["Relative_Cost_Rating_1_10"] <= 10:
                raise ValueError("Cost rating must be between 1 and 10")

            cleaned_data.append(row)

        except (ValueError, TypeError):
            skipped_rows += 1

    if not cleaned_data:
        raise ValueError(
            "No valid material records were found. Check the CSV values."
        )

    return cleaned_data, skipped_rows


@st.cache_data
def load_data(file_path):
    if not os.path.exists(file_path):
        raise FileNotFoundError(
            f"Default material database was not found: {file_path}"
        )

    with open(
        file_path,
        mode="r",
        encoding="utf-8-sig",
        newline=""
    ) as file:
        reader = csv.DictReader(file)
        return clean_material_data(list(reader), reader.fieldnames)


def load_uploaded_data(uploaded_file):
    uploaded_file.seek(0)
    text_data = uploaded_file.getvalue().decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(text_data))
    return clean_material_data(list(reader), reader.fieldnames)


# ============================================================
# SELECT DATABASE: GITHUB DEFAULT OR USER UPLOAD
# ============================================================

try:
    default_data, default_skipped_rows = load_data(DATA_FILE)
except FileNotFoundError:
    default_data = None
    default_skipped_rows = 0
except ValueError as error:
    st.error("Problem with the GitHub material database.")
    st.write(str(error))
    st.stop()

st.sidebar.subheader("Material Database")
st.sidebar.caption(
    "The GitHub CSV is loaded automatically. You can also upload "
    "your own CSV for this session."
)

uploaded_file = st.sidebar.file_uploader(
    "Upload your own material database (CSV)",
    type=["csv"],
    help="Your CSV must contain all seven required column names."
)

if uploaded_file is not None:
    try:
        data, skipped_rows = load_uploaded_data(uploaded_file)
        data_source_label = f"Uploaded file: {uploaded_file.name}"
        st.sidebar.success(f"Loaded {len(data)} valid records.")
        if skipped_rows:
            st.sidebar.warning(
                f"{skipped_rows} invalid row(s) were skipped."
            )
    except Exception as error:
        st.sidebar.error(f"Could not read uploaded CSV: {error}")
        if default_data is None:
            st.error("No valid database is available.")
            st.stop()
        data = default_data
        data_source_label = f"GitHub default: {DATA_FILE}"
else:
    if default_data is None:
        st.error(
            f"Default database '{DATA_FILE}' was not found in the GitHub "
            "repository. Add the CSV beside app.py or upload a CSV in the sidebar."
        )
        st.stop()

    data = default_data
    data_source_label = f"GitHub default: {DATA_FILE}"
    if default_skipped_rows:
        st.sidebar.warning(
            f"{default_skipped_rows} invalid row(s) were skipped in the default CSV."
        )


# ============================================================
# DATA-BASED STARTING VALUES FOR ENGINEERING CONSTRAINTS
# ============================================================

def percentile_default(rows, column, fraction):
    values = sorted(float(row[column]) for row in rows)
    if not values:
        return 0.0

    index = round((len(values) - 1) * fraction)
    return float(values[index])


default_min_strength = percentile_default(
    data, "Yield_Strength_MPa", 0.25
)
default_max_density = percentile_default(
    data, "Density_g_cm3", 0.75
)
default_min_hardness = percentile_default(
    data, "Hardness_HB", 0.25
)


# ============================================================
# IMPORTANCE WEIGHTS
# ============================================================

importance_weights = {

    "Low": 0.10,

    "Medium": 0.25,

    "High": 0.40,

    "Critical": 0.60
}


# ============================================================
# HELPER FUNCTION
# ============================================================

def get_numeric_values(data, column):

    return [

        float(row[column])

        for row in data
    ]


# ============================================================
# MATERIAL SELECTION ALGORITHM
# ============================================================

def calculate_scores(

    data,

    strength_importance,

    weight_importance,

    hardness_importance,

    cost_importance,

    min_strength,

    max_density,

    min_hardness

):

    results = [

        row.copy()

        for row in data
    ]


    # ========================================================
    # ENGINEERING CONSTRAINTS
    # ========================================================

    if min_strength > 0:

        results = [

            row

            for row in results

            if row["Yield_Strength_MPa"]
            >= min_strength
        ]


    if max_density > 0:

        results = [

            row

            for row in results

            if row["Density_g_cm3"]
            <= max_density
        ]


    if min_hardness > 0:

        results = [

            row

            for row in results

            if row["Hardness_HB"]
            >= min_hardness
        ]


    if not results:

        return []


    # ========================================================
    # MINIMUM / MAXIMUM VALUES
    # ========================================================

    strength_values = get_numeric_values(
        results,
        "Yield_Strength_MPa"
    )

    strength_min = min(
        strength_values
    )

    strength_max = max(
        strength_values
    )


    density_values = get_numeric_values(
        results,
        "Density_g_cm3"
    )

    density_min = min(
        density_values
    )

    density_max = max(
        density_values
    )


    hardness_values = get_numeric_values(
        results,
        "Hardness_HB"
    )

    hardness_min = min(
        hardness_values
    )

    hardness_max = max(
        hardness_values
    )


    cost_values = get_numeric_values(
        results,
        "Relative_Cost_Rating_1_10"
    )

    cost_min = min(
        cost_values
    )

    cost_max = max(
        cost_values
    )


    # ========================================================
    # NORMALIZATION
    # ========================================================

    for row in results:

        # Strength

        if strength_max == strength_min:

            row["Strength_Score"] = 1.0

        else:

            row["Strength_Score"] = (

                (
                    row["Yield_Strength_MPa"]
                    - strength_min
                )

                /

                (
                    strength_max
                    - strength_min
                )
            )


        # Density / Weight

        if density_max == density_min:

            row["Weight_Score"] = 1.0

        else:

            row["Weight_Score"] = (

                (
                    density_max
                    - row["Density_g_cm3"]
                )

                /

                (
                    density_max
                    - density_min
                )
            )


        # Hardness

        if hardness_max == hardness_min:

            row["Hardness_Score"] = 1.0

        else:

            row["Hardness_Score"] = (

                (
                    row["Hardness_HB"]
                    - hardness_min
                )

                /

                (
                    hardness_max
                    - hardness_min
                )
            )


        # Cost

        if cost_max == cost_min:

            row["Cost_Score"] = 1.0

        else:

            row["Cost_Score"] = (

                (
                    cost_max
                    - row[
                        "Relative_Cost_Rating_1_10"
                    ]
                )

                /

                (
                    cost_max
                    - cost_min
                )
            )


    # ========================================================
    # USER WEIGHTS
    # ========================================================

    strength_weight = importance_weights[
        strength_importance
    ]

    weight_weight = importance_weights[
        weight_importance
    ]

    hardness_weight = importance_weights[
        hardness_importance
    ]

    cost_weight = importance_weights[
        cost_importance
    ]


    total_weight = (

        strength_weight

        + weight_weight

        + hardness_weight

        + cost_weight
    )


    # ========================================================
    # FINAL SUITABILITY SCORE
    # ========================================================

    for row in results:

        score = (

            (

                row["Strength_Score"]

                * strength_weight
            )

            +

            (

                row["Weight_Score"]

                * weight_weight
            )

            +

            (

                row["Hardness_Score"]

                * hardness_weight
            )

            +

            (

                row["Cost_Score"]

                * cost_weight
            )

        ) / total_weight


        row["Suitability_Score"] = score


        row["Suitability_Percentage"] = (

            score * 100
        )


    # ========================================================
    # SORT RESULTS
    # ========================================================

    results.sort(

        key=lambda row:
        row["Suitability_Score"],

        reverse=True
    )


    return results


# ============================================================
# MATPLOTLIB PROPERTY TABLE
# ============================================================

def create_material_table(

    rows,

    columns

):

    table_data = []


    for row in rows:

        formatted_row = []


        for column in columns:

            value = row.get(
                column,
                ""
            )


            if isinstance(
                value,
                float
            ):

                if column == "Suitability_Percentage":

                    value = (
                        f"{value:.1f}%"
                    )

                elif column == "Density_g_cm3":

                    value = (
                        f"{value:.2f}"
                    )

                else:

                    value = (
                        f"{value:.1f}"
                    )


            formatted_row.append(
                str(value)
            )


        table_data.append(
            formatted_row
        )


    figure_height = max(

        2.5,

        len(table_data)
        * 0.55
        + 1
    )


    fig, ax = plt.subplots(

        figsize=(
            12,
            figure_height
        )
    )


    ax.axis(
        "off"
    )


    table = ax.table(

        cellText=table_data,

        colLabels=[

            column.replace(
                "_",
                " "
            )

            for column in columns
        ],

        cellLoc="center",

        loc="center"
    )


    table.auto_set_font_size(
        False
    )


    table.set_fontsize(
        9
    )


    table.scale(
        1,
        1.6
    )


    for cell in table.get_celld().values():

        cell.set_linewidth(
            0.5
        )


    for index in range(
        len(columns)
    ):

        table[
            0,
            index
        ].set_text_props(
            weight="bold"
        )


    fig.tight_layout()


    return fig


# ============================================================
# SUITABILITY BAR CHART
# ============================================================

def create_suitability_chart(

    results

):

    top_results = results[:4]


    materials = [

        str(
            row["Material"]
        )

        for row in top_results
    ]


    scores = [

        row[
            "Suitability_Percentage"
        ]

        for row in top_results
    ]


    fig, ax = plt.subplots(

        figsize=(
            10,
            5
        )
    )


    ax.bar(

        materials,

        scores
    )


    ax.set_title(

        "Material Suitability Comparison",

        fontsize=15,

        fontweight="bold"
    )


    ax.set_ylabel(
        "Suitability (%)"
    )


    ax.set_xlabel(
        "Material"
    )


    ax.set_ylim(
        0,
        100
    )


    plt.xticks(

        rotation=25,

        ha="right"
    )


    for index, score in enumerate(
        scores
    ):

        ax.text(

            index,

            score + 2,

            f"{score:.1f}%",

            ha="center",

            fontweight="bold"
        )


    fig.tight_layout()


    return fig


# ============================================================
# DYNAMIC EXPLANATION
# ============================================================

def create_explanation(

    material,

    strength_importance,

    weight_importance,

    hardness_importance,

    cost_importance

):

    priorities = [

        (
            strength_importance,
            "yield strength"
        ),

        (
            weight_importance,
            "low density and weight"
        ),

        (
            hardness_importance,
            "hardness and wear resistance"
        ),

        (
            cost_importance,
            "cost efficiency"
        )
    ]


    priorities.sort(

        key=lambda item:
        importance_weights[item[0]],

        reverse=True
    )


    main_priority = priorities[0][1]


    second_priority = priorities[1][1]


    explanation = (

        f"The system recommends **{material['Material']}** "
        f"because it achieved the highest overall suitability "
        f"score among the materials that satisfied the specified "
        f"engineering constraints. "

        f"The result is strongly influenced by your priority "
        f"for **{main_priority}**, followed by "
        f"**{second_priority}**. "

        f"The material has a yield strength of "
        f"**{material['Yield_Strength_MPa']:.1f} MPa**, "
        f"a density of "
        f"**{material['Density_g_cm3']:.2f} g/cm³**, "
        f"a hardness of "
        f"**{material['Hardness_HB']:.1f} HB**, "
        f"and a relative cost rating of "
        f"**{material['Relative_Cost_Rating_1_10']:.1f}/10**. "

        f"These properties produced a final suitability score "
        f"of **{material['Suitability_Percentage']:.1f}%**."
    )


    return explanation


# ============================================================
# SIDEBAR NAVIGATION
# ============================================================

st.sidebar.title(
    "⚙️ Material Selection"
)


page = st.sidebar.radio(

    "Navigation",

    [
        "🏠 Material Selection",
        "📊 Database",
        "ℹ️ About Project"
    ]
)


st.sidebar.divider()


st.sidebar.write(
    "**Engineering Material Selection System**"
)


st.sidebar.caption(
    "Python-Based Data-Driven Decision Support"
)


# ============================================================
# ABOUT PROJECT PAGE
# ============================================================

if page == "ℹ️ About Project":

    st.markdown(
        '<div class="project-title">'
        '⚙️ Material Selection Assistant'
        '</div>',
        unsafe_allow_html=True
    )


    st.markdown(
        '<div class="project-subtitle">'
        'Python-Based Data-Driven Material Selection System'
        '</div>',
        unsafe_allow_html=True
    )


    st.divider()


    st.header(
        "About the Project"
    )


    st.write(

        """
        The Material Selection Assistant is a Python-based
        engineering decision-support system designed to help
        users identify suitable engineering materials according
        to selected mechanical and economic requirements.
        """
    )


    st.header(
        "Engineering Parameters"
    )


    st.write(

        """
        The system evaluates materials using four major
        parameters:

        • Yield strength  
        • Density  
        • Hardness  
        • Relative cost
        """
    )


    st.header(
        "How the System Works"
    )


    st.write(

        """
        1. The user specifies the intended application.

        2. The user defines the importance of strength,
           weight, hardness, and cost.

        3. Engineering constraints can be applied.

        4. The system filters unsuitable materials.

        5. Material properties are normalized.

        6. Weighted suitability scores are calculated.

        7. Materials are ranked according to their final
           suitability score.

        8. The highest-ranked material is presented as the
           recommended material.
        """
    )


    st.header(
        "Project Technology"
    )


    st.write(

        """
        • Python

        • Streamlit

        • Matplotlib

        • CSV-based material database

        • Weighted decision-making algorithm
        """
    )


    st.info(

        "This system is intended as an educational "
        "engineering decision-support tool. Final material "
        "selection should also consider service conditions, "
        "manufacturing processes, environmental effects, "
        "safety requirements, and relevant engineering standards."
    )


# ============================================================
# DATABASE PAGE
# ============================================================

elif page == "📊 Database":

    st.markdown(

        '<div class="project-title">'
        '📊 Material Database'
        '</div>',

        unsafe_allow_html=True
    )


    st.write(
        f"The current database contains **{len(data)} valid material records**."
    )
    st.caption(data_source_label)


    database_columns = [

        "Material",

        "Family",

        "Condition",

        "Yield_Strength_MPa",

        "Density_g_cm3",

        "Hardness_HB",

        "Relative_Cost_Rating_1_10"
    ]


    database_figure = create_material_table(

        data,

        database_columns
    )


    st.pyplot(
        database_figure
    )


    plt.close(
        database_figure
    )


# ============================================================
# MAIN MATERIAL SELECTION PAGE
# ============================================================

else:

    # ========================================================
    # HEADER
    # ========================================================

    st.markdown(

        '<div class="project-title">'
        '⚙️ Material Selection Assistant'
        '</div>',

        unsafe_allow_html=True
    )


    st.markdown(

        '<div class="project-subtitle">'
        'Data-Driven Engineering Material Selection System'
        '</div>',

        unsafe_allow_html=True
    )


    # ========================================================
    # INFORMATION CARDS
    # ========================================================

    col1, col2, col3 = st.columns(3)


    with col1:

        st.markdown(

            f"""
            <div class="info-card">

            <div class="info-card-title">
            MATERIALS IN DATABASE
            </div>

            <div class="info-card-value">
            {len(data)}
            </div>

            </div>
            """,

            unsafe_allow_html=True
        )


    with col2:

        st.markdown(

            """
            <div class="info-card">

            <div class="info-card-title">
            DECISION PARAMETERS
            </div>

            <div class="info-card-value">
            4
            </div>

            </div>
            """,

            unsafe_allow_html=True
        )


    with col3:

        st.markdown(

            """
            <div class="info-card">

            <div class="info-card-title">
            ANALYSIS METHOD
            </div>

            <div class="info-card-value">
            Weighted
            </div>

            </div>
            """,

            unsafe_allow_html=True
        )


    st.divider()


    # ========================================================
    # ENGINEERING REQUIREMENTS
    # ========================================================

    st.markdown(

        '<div class="section-heading">'
        '🔧 Engineering Requirements'
        '</div>',

        unsafe_allow_html=True
    )


    application = st.selectbox(

        "Main application",

        [

            "General Engineering",

            "Automotive",

            "Aerospace",

            "Structural",

            "Machinery",

            "Other"
        ]
    )


    col1, col2 = st.columns(2)


    with col1:

        strength_importance = st.select_slider(

            "Importance of high strength",

            options=[

                "Low",

                "Medium",

                "High",

                "Critical"
            ],

            value="Medium"
        )


        weight_importance = st.select_slider(

            "Importance of low weight",

            options=[

                "Low",

                "Medium",

                "High",

                "Critical"
            ],

            value="Medium"
        )


    with col2:

        hardness_importance = st.select_slider(

            "Importance of hardness / wear resistance",

            options=[

                "Low",

                "Medium",

                "High",

                "Critical"
            ],

            value="Medium"
        )


        cost_importance = st.select_slider(

            "Importance of low cost",

            options=[

                "Low",

                "Medium",

                "High",

                "Critical"
            ],

            value="Medium"
        )


    # ========================================================
    # ENGINEERING CONSTRAINTS
    # ========================================================

    st.markdown(

        '<div class="section-heading">'
        '📐 Engineering Constraints'
        '</div>',

        unsafe_allow_html=True
    )


    st.caption(
        "Starting values are calculated from the active database. "
        "They are suggestions, not fixed limits. Use the arrows or type "
        "your own values. Set a value to 0 to disable that constraint."
    )

    col1, col2, col3 = st.columns(3)

    with col1:
        min_strength = st.number_input(
            "Minimum Yield Strength (MPa)",
            min_value=0.0,
            value=float(default_min_strength),
            step=10.0,
            key="minimum_yield_strength"
        )

    with col2:
        max_density = st.number_input(
            "Maximum Density (g/cm³)",
            min_value=0.0,
            value=float(default_max_density),
            step=0.1,
            key="maximum_density"
        )

    with col3:
        min_hardness = st.number_input(
            "Minimum Hardness (HB)",
            min_value=0.0,
            value=float(default_min_hardness),
            step=5.0,
            key="minimum_hardness"
        )

    st.caption(
        f"Suggested starting limits from the current database: "
        f"{default_min_strength:g} MPa minimum strength, "
        f"{default_max_density:g} g/cm³ maximum density, and "
        f"{default_min_hardness:g} HB minimum hardness."
    )

    st.divider()

    st.markdown("### Number of recommendations to display")
    display_count = st.number_input(
        "Preferred number of results",
        min_value=1,
        max_value=max(1, len(data)),
        value=min(5, len(data)),
        step=1,
        help=(
            "This is a display target, not an engineering constraint. "
            "If fewer materials qualify, the app will show all available matches."
        )
    )


    st.divider()


    # ========================================================
    # ANALYZE BUTTON
    # ========================================================

    analyze = st.button(

        "⚙️ GENERATE MATERIAL RECOMMENDATIONS",

        type="primary",

        use_container_width=True
    )


    if analyze:

        # ====================================================
        # RUN ALGORITHM
        # ====================================================

        results = calculate_scores(

            data,

            strength_importance,

            weight_importance,

            hardness_importance,

            cost_importance,

            min_strength,

            max_density,

            min_hardness
        )


        # ====================================================
        # NO RESULTS
        # ====================================================

        if not results:

            st.error(

                """
                No material satisfies all of the specified
                engineering requirements.

                Try relaxing one or more constraints.
                """
            )


        else:

            # =================================================
            # BEST MATERIAL
            # =================================================

            best_material = results[0]


            st.success(

                "Material analysis completed successfully."
            )


            st.markdown(

                '<div class="section-heading">'
                '🏆 Recommended Material'
                '</div>',

                unsafe_allow_html=True
            )


            st.markdown(

                f"""
                <div class="recommendation-box">

                <div class="recommendation-title">
                BEST MATCH FOR YOUR REQUIREMENTS
                </div>

                <div class="recommendation-material">
                {best_material["Material"]}
                </div>

                <div class="recommendation-score">
                Suitability Score:
                {best_material["Suitability_Percentage"]:.1f}%
                </div>

                </div>
                """,

                unsafe_allow_html=True
            )


            # =================================================
            # PROPERTY CARDS
            # =================================================

            st.write(
                "### Material Properties"
            )


            p1, p2, p3, p4 = st.columns(4)


            with p1:

                st.metric(

                    "Yield Strength",

                    f"{best_material['Yield_Strength_MPa']:.1f} MPa"
                )


            with p2:

                st.metric(

                    "Density",

                    f"{best_material['Density_g_cm3']:.2f} g/cm³"
                )


            with p3:

                st.metric(

                    "Hardness",

                    f"{best_material['Hardness_HB']:.1f} HB"
                )


            with p4:

                st.metric(

                    "Cost Rating",

                    f"{best_material['Relative_Cost_Rating_1_10']:.1f}/10"
                )


            st.write(

                f"**Material Family:** "
                f"{best_material['Family']}"
            )


            st.write(

                f"**Material Condition:** "
                f"{best_material['Condition']}"
            )


            # =================================================
            # EXPLANATION
            # =================================================

            st.markdown(

                '<div class="section-heading">'
                '💡 Why This Material?'
                '</div>',

                unsafe_allow_html=True
            )


            explanation = create_explanation(

                best_material,

                strength_importance,

                weight_importance,

                hardness_importance,

                cost_importance
            )


            st.markdown(

                f"""
                <div class="explanation-box">

                {explanation}

                </div>
                """,

                unsafe_allow_html=True
            )


            # =================================================
            # TOP 3 ALTERNATIVES
            # =================================================

            st.markdown(

                '<div class="section-heading">'
                '🥇 Top 3 Alternatives'
                '</div>',

                unsafe_allow_html=True
            )


            visible_results = results[:int(display_count)]

            st.caption(
                f"Showing {len(visible_results)} of {len(results)} qualifying materials. "
                f"Your requested display count was {int(display_count)}; this is not a strict requirement."
            )

            alternatives = visible_results[1:4]


            if alternatives:

                alternative_columns = st.columns(
                    len(alternatives)
                )


                rank_symbols = [
                    "🥈",
                    "🥉",
                    "🏅"
                ]


                for index, material in enumerate(
                    alternatives
                ):

                    with alternative_columns[index]:

                        st.markdown(

                            f"""
                            <div class="alternative-card">

                            <div class="alternative-rank">
                            {rank_symbols[index]}
                            </div>

                            <div class="alternative-name">
                            {material["Material"]}
                            </div>

                            <div class="alternative-score">
                            Suitability:
                            <strong>
                            {material["Suitability_Percentage"]:.1f}%
                            </strong>
                            </div>

                            </div>
                            """,

                            unsafe_allow_html=True
                        )


            # =================================================
            # PROPERTY COMPARISON TABLE
            # =================================================

            st.markdown(

                '<div class="section-heading">'
                '📋 Material Property Comparison'
                '</div>',

                unsafe_allow_html=True
            )


            comparison_columns = [

                "Material",

                "Yield_Strength_MPa",

                "Density_g_cm3",

                "Hardness_HB",

                "Relative_Cost_Rating_1_10",

                "Suitability_Percentage"
            ]


            comparison_results = visible_results[:4]


            comparison_figure = create_material_table(

                comparison_results,

                comparison_columns
            )


            st.pyplot(

                comparison_figure
            )


            plt.close(

                comparison_figure
            )


            # =================================================
            # GRAPH
            # =================================================

            st.markdown(

                '<div class="section-heading">'
                '📈 Suitability Analysis'
                '</div>',

                unsafe_allow_html=True
            )


            chart_figure = create_suitability_chart(

                results
            )


            st.pyplot(

                chart_figure
            )


            plt.close(

                chart_figure
            )


            # =================================================
            # USER REQUIREMENT SUMMARY
            # =================================================

            st.markdown(

                '<div class="section-heading">'
                '📌 Analysis Summary'
                '</div>',

                unsafe_allow_html=True
            )


            summary_col1, summary_col2 = st.columns(2)


            with summary_col1:

                st.write(
                    f"**Application:** {application}"
                )
                st.write(f"**Database source:** {data_source_label}")

                st.write(
                    f"**Strength priority:** "
                    f"{strength_importance}"
                )

                st.write(
                    f"**Weight priority:** "
                    f"{weight_importance}"
                )

                st.write(
                    f"**Hardness priority:** "
                    f"{hardness_importance}"
                )


            with summary_col2:

                st.write(
                    f"**Cost priority:** "
                    f"{cost_importance}"
                )

                st.write(
                    f"**Minimum strength:** "
                    f"{min_strength} MPa"
                )

                st.write(
                    f"**Maximum density:** "
                    f"{max_density} g/cm³"
                )

                st.write(
                    f"**Minimum hardness:** "
                    f"{min_hardness} HB"
                )


    # ========================================================
    # FOOTER
    # ========================================================

    st.markdown(

        """
        <div class="footer">

        Material Selection Assistant |
        Python-Based Engineering Data Analysis

        </div>
        """,

        unsafe_allow_html=True
    )