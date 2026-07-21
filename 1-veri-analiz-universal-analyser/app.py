"""
Universal Data Analyser
A self-contained Streamlit application for exploratory data analysis.
No configuration required — upload a file and explore.
"""

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from io import StringIO
from datetime import datetime

# --------------------------------------------------------------------------------
# PAGE CONFIGURATION
# --------------------------------------------------------------------------------
st.set_page_config(
    page_title="Universal Data Analyser",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --------------------------------------------------------------------------------
# STYLING
# --------------------------------------------------------------------------------
CUSTOM_CSS = """
<style>
    :root {
        --primary-navy: #0F2C4C;
        --accent-blue: #1E6091;
        --accent-teal: #2A9D8F;
        --bg-light: #F7F9FB;
        --border-grey: #E2E8F0;
        --text-dark: #1A202C;
        --text-muted: #64748B;
    }

    html, body, [class*="css"] {
        font-family: 'Segoe UI', 'Helvetica Neue', Arial, sans-serif;
    }

    .main {
        background-color: var(--bg-light);
    }

    h1, h2, h3 {
        color: var(--primary-navy);
        font-weight: 600;
    }

    .app-header {
        padding: 1.4rem 1.8rem;
        background: linear-gradient(135deg, #0F2C4C 0%, #1E6091 100%);
        border-radius: 10px;
        margin-bottom: 1.6rem;
    }
    .app-header h1 {
        color: #FFFFFF;
        margin: 0;
        font-size: 1.9rem;
    }
    .app-header p {
        color: #D6E4F0;
        margin-top: 0.35rem;
        margin-bottom: 0;
        font-size: 0.95rem;
    }

    .metric-card {
        background-color: #FFFFFF;
        border: 1px solid var(--border-grey);
        border-radius: 10px;
        padding: 1rem 1.2rem;
        box-shadow: 0 1px 3px rgba(15, 44, 76, 0.06);
    }

    .section-divider {
        border-top: 1px solid var(--border-grey);
        margin: 1.5rem 0;
    }

    .footer-note {
        color: var(--text-muted);
        font-size: 0.82rem;
        text-align: center;
        padding-top: 2rem;
    }

    div[data-testid="stMetricValue"] {
        color: var(--primary-navy);
        font-weight: 700;
    }

    .stTabs [data-baseweb="tab-list"] {
        gap: 4px;
    }
    .stTabs [data-baseweb="tab"] {
        background-color: #FFFFFF;
        border-radius: 8px 8px 0 0;
        padding: 0.5rem 1rem;
        border: 1px solid var(--border-grey);
    }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)


# --------------------------------------------------------------------------------
# HEADER
# --------------------------------------------------------------------------------
st.markdown(
    """
    <div class="app-header">
        <h1>Data Analyser</h1>
        <p>Upload a dataset and receive an instant, structured statistical overview — no setup required.</p>
    </div>
    """,
    unsafe_allow_html=True,
)


# --------------------------------------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def load_data(uploaded_file):
    """Load a CSV or Excel file into a pandas DataFrame."""
    name = uploaded_file.name.lower()
    if name.endswith(".csv"):
        try:
            return pd.read_csv(uploaded_file)
        except UnicodeDecodeError:
            uploaded_file.seek(0)
            return pd.read_csv(uploaded_file, encoding="latin-1")
    elif name.endswith((".xlsx", ".xls")):
        return pd.read_excel(uploaded_file)
    else:
        raise ValueError("Unsupported file format.")


def get_numeric_columns(df):
    return df.select_dtypes(include=np.number).columns.tolist()


def get_categorical_columns(df):
    return df.select_dtypes(include=["object", "category", "bool"]).columns.tolist()


def get_datetime_columns(df):
    return df.select_dtypes(include=["datetime64"]).columns.tolist()


def compute_quality_score(df):
    """A simple composite data quality score out of 100."""
    total_cells = df.shape[0] * df.shape[1]
    if total_cells == 0:
        return 0, {}

    missing_cells = df.isna().sum().sum()
    completeness = 1 - (missing_cells / total_cells)

    duplicate_rows = df.duplicated().sum()
    uniqueness = 1 - (duplicate_rows / df.shape[0]) if df.shape[0] else 1

    # Consistency: proportion of columns with a single, stable dtype (always true in pandas,
    # so we approximate consistency via non-empty column names / no fully-empty columns)
    empty_columns = (df.isna().all()).sum()
    consistency = 1 - (empty_columns / df.shape[1]) if df.shape[1] else 1

    score = round((completeness * 0.5 + uniqueness * 0.3 + consistency * 0.2) * 100, 1)
    breakdown = {
        "Completeness": round(completeness * 100, 1),
        "Uniqueness": round(uniqueness * 100, 1),
        "Consistency": round(consistency * 100, 1),
    }
    return score, breakdown


def detect_outliers_iqr(series):
    """Return the count of outliers in a numeric series using the IQR method."""
    q1, q3 = series.quantile(0.25), series.quantile(0.75)
    iqr = q3 - q1
    lower, upper = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    return int(((series < lower) | (series > upper)).sum())


def build_summary_report(df, quality_score, breakdown):
    """Build a plain-text summary report for download."""
    lines = []
    lines.append("UNIVERSAL DATA ANALYSER — SUMMARY REPORT")
    lines.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')}")
    lines.append("=" * 55)
    lines.append(f"Rows: {df.shape[0]:,}")
    lines.append(f"Columns: {df.shape[1]:,}")
    lines.append(f"Duplicate rows: {df.duplicated().sum():,}")
    lines.append(f"Total missing values: {df.isna().sum().sum():,}")
    lines.append(f"Overall data quality score: {quality_score}/100")
    for k, v in breakdown.items():
        lines.append(f"   - {k}: {v}%")
    lines.append("")
    lines.append("COLUMN OVERVIEW")
    lines.append("-" * 55)
    for col in df.columns:
        dtype = str(df[col].dtype)
        missing = df[col].isna().sum()
        missing_pct = round((missing / len(df)) * 100, 1) if len(df) else 0
        lines.append(f"{col} | type: {dtype} | missing: {missing} ({missing_pct}%)")
    numeric_cols = get_numeric_columns(df)
    if numeric_cols:
        lines.append("")
        lines.append("NUMERIC SUMMARY STATISTICS")
        lines.append("-" * 55)
        lines.append(df[numeric_cols].describe().round(2).to_string())
    return "\n".join(lines)


# --------------------------------------------------------------------------------
# SIDEBAR — FILE UPLOAD
# --------------------------------------------------------------------------------
with st.sidebar:
    st.markdown("### Data Source")
    uploaded_file = st.file_uploader(
        "Upload a CSV or Excel file",
        type=["csv", "xlsx", "xls"],
        help="Maximum recommended size: 200 MB.",
    )

    st.markdown("---")
    st.markdown("### ℹAbout this tool")
    st.markdown(
        """
        This tool automatically profiles your dataset, providing:

        - Data quality scoring
        - Descriptive statistics
        - Distribution analysis
        - Correlation analysis
        - Categorical breakdowns
        - Downloadable reports

        Your file is processed only in this session and is not stored.
        """
    )
    st.markdown("---")
    st.caption("Universal Data Analyser · Built with Streamlit")


# --------------------------------------------------------------------------------
# MAIN LOGIC
# --------------------------------------------------------------------------------
if uploaded_file is None:
    st.info(
        "Please upload a **CSV** or **Excel** file from the sidebar to begin your analysis.",
    )

    with st.expander("What can this tool do? (click to expand)"):
        st.markdown(
            """
            **Universal Data Analyser** is designed for anyone who needs a fast,
            reliable first look at a dataset — analysts, students, researchers,
            or managers reviewing a spreadsheet before deeper analysis.

            Once you upload a file, you will receive:

            1. **Overview** — dimensions, column types, and a data preview
            2. **Data Quality** — missing values, duplicates, and a composite quality score
            3. **Statistics** — descriptive statistics for every numeric column
            4. **Distributions** — histograms, box plots, and outlier detection
            5. **Correlations** — an interactive correlation heatmap
            6. **Categorical Analysis** — frequency breakdowns for text/category columns
            7. **Export** — download a clean summary report
            """
        )
    st.stop()

# --- Load data ---
try:
    with st.spinner("Reading file..."):
        df_raw = load_data(uploaded_file)
except Exception as e:
    st.error(f"The file could not be read. Details: {e}")
    st.stop()

if df_raw.empty:
    st.warning("The uploaded file contains no data.")
    st.stop()

# --- Sidebar column filter ---
with st.sidebar:
    st.markdown("### Column Selection")
    all_columns = df_raw.columns.tolist()
    selected_columns = st.multiselect(
        "Columns to include in the analysis",
        options=all_columns,
        default=all_columns,
    )

df = df_raw[selected_columns] if selected_columns else df_raw

numeric_cols = get_numeric_columns(df)
categorical_cols = get_categorical_columns(df)
quality_score, quality_breakdown = compute_quality_score(df)

# --------------------------------------------------------------------------------
# TABS
# --------------------------------------------------------------------------------
tab_overview, tab_quality, tab_stats, tab_dist, tab_corr, tab_cat, tab_export = st.tabs(
    [
        "Overview",
        "Data Quality",
        "Statistics",
        "Distributions",
        "Correlations",
        "Categorical",
        "⬇Export",
    ]
)

# ---------------------------------------------------------------- OVERVIEW TAB
with tab_overview:
    st.subheader("Dataset Overview")

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rows", f"{df.shape[0]:,}")
    c2.metric("Columns", f"{df.shape[1]:,}")
    c3.metric("Numeric Columns", len(numeric_cols))
    c4.metric("Categorical Columns", len(categorical_cols))

    st.markdown("#### Data Preview")
    n_rows = st.slider("Rows to preview", 5, min(200, len(df)) if len(df) >= 5 else len(df), min(20, len(df)))
    st.dataframe(df.head(n_rows), use_container_width=True)

    st.markdown("#### Column Types")
    dtype_df = pd.DataFrame(
        {
            "Column": df.columns,
            "Data Type": [str(t) for t in df.dtypes],
            "Non-Null Count": [df[c].notna().sum() for c in df.columns],
            "Unique Values": [df[c].nunique() for c in df.columns],
        }
    )
    st.dataframe(dtype_df, use_container_width=True, hide_index=True)

# ---------------------------------------------------------------- QUALITY TAB
with tab_quality:
    st.subheader("Data Quality Assessment")

    col_gauge, col_breakdown = st.columns([1, 1.4])

    with col_gauge:
        fig_gauge = go.Figure(
            go.Indicator(
                mode="gauge+number",
                value=quality_score,
                title={"text": "Overall Quality Score"},
                gauge={
                    "axis": {"range": [0, 100]},
                    "bar": {"color": "#1E6091"},
                    "steps": [
                        {"range": [0, 50], "color": "#FDE2E2"},
                        {"range": [50, 80], "color": "#FEF3C7"},
                        {"range": [80, 100], "color": "#D1F2E9"},
                    ],
                },
            )
        )
        fig_gauge.update_layout(height=300, margin=dict(l=20, r=20, t=50, b=10))
        st.plotly_chart(fig_gauge, use_container_width=True)

    with col_breakdown:
        st.markdown("#### Score Breakdown")
        for label, value in quality_breakdown.items():
            st.progress(value / 100, text=f"{label}: {value}%")

        st.markdown("#### Summary")
        st.write(f"**Duplicate rows:** {df.duplicated().sum():,}")
        st.write(f"**Total missing values:** {df.isna().sum().sum():,}")

    st.markdown("---")
    st.markdown("#### Missing Values by Column")
    missing = df.isna().sum()
    missing = missing[missing > 0].sort_values(ascending=False)

    if missing.empty:
        st.success("No missing values were found in the selected columns.")
    else:
        missing_pct = (missing / len(df) * 100).round(1)
        fig_missing = px.bar(
            x=missing.values,
            y=missing.index,
            orientation="h",
            labels={"x": "Missing Values", "y": "Column"},
            text=[f"{v} ({p}%)" for v, p in zip(missing.values, missing_pct.values)],
            color=missing.values,
            color_continuous_scale="Blues",
        )
        fig_missing.update_layout(showlegend=False, coloraxis_showscale=False, height=max(300, len(missing) * 40))
        st.plotly_chart(fig_missing, use_container_width=True)

    if df.duplicated().sum() > 0:
        st.markdown("#### Duplicate Rows Preview")
        st.dataframe(df[df.duplicated(keep=False)].head(50), use_container_width=True)

# ---------------------------------------------------------------- STATISTICS TAB
with tab_stats:
    st.subheader("Descriptive Statistics")

    if numeric_cols:
        st.markdown("#### Numeric Columns")
        desc = df[numeric_cols].describe().T
        desc["skewness"] = df[numeric_cols].skew()
        desc["kurtosis"] = df[numeric_cols].kurt()
        desc["outliers (IQR)"] = [detect_outliers_iqr(df[c].dropna()) for c in numeric_cols]
        st.dataframe(desc.round(2), use_container_width=True)
    else:
        st.info("No numeric columns were found in the selected data.")

    if categorical_cols:
        st.markdown("#### Categorical Columns")
        cat_summary = pd.DataFrame(
            {
                "Column": categorical_cols,
                "Unique Values": [df[c].nunique() for c in categorical_cols],
                "Most Frequent": [
                    df[c].mode().iloc[0] if not df[c].mode().empty else "-" for c in categorical_cols
                ],
                "Frequency": [
                    int(df[c].value_counts().iloc[0]) if not df[c].value_counts().empty else 0
                    for c in categorical_cols
                ],
            }
        )
        st.dataframe(cat_summary, use_container_width=True, hide_index=True)

# ---------------------------------------------------------------- DISTRIBUTIONS TAB
with tab_dist:
    st.subheader("Distribution Analysis")

    if not numeric_cols:
        st.info("No numeric columns are available for distribution analysis.")
    else:
        selected_col = st.selectbox("Select a numeric column", numeric_cols)
        series = df[selected_col].dropna()

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Mean", f"{series.mean():.2f}")
        m2.metric("Median", f"{series.median():.2f}")
        m3.metric("Std. Deviation", f"{series.std():.2f}")
        m4.metric("Outliers (IQR)", detect_outliers_iqr(series))

        col_hist, col_box = st.columns(2)
        with col_hist:
            fig_hist = px.histogram(
                df, x=selected_col, nbins=30, marginal="rug",
                color_discrete_sequence=["#1E6091"],
                title=f"Distribution of {selected_col}",
            )
            st.plotly_chart(fig_hist, use_container_width=True)
        with col_box:
            fig_box = px.box(
                df, y=selected_col,
                color_discrete_sequence=["#2A9D8F"],
                title=f"Box Plot of {selected_col}",
                points="outliers",
            )
            st.plotly_chart(fig_box, use_container_width=True)

# ---------------------------------------------------------------- CORRELATIONS TAB
with tab_corr:
    st.subheader("Correlation Analysis")

    if len(numeric_cols) < 2:
        st.info("At least two numeric columns are required for correlation analysis.")
    else:
        corr_matrix = df[numeric_cols].corr()
        fig_corr = px.imshow(
            corr_matrix,
            text_auto=".2f",
            color_continuous_scale="RdBu_r",
            zmin=-1, zmax=1,
            aspect="auto",
            title="Correlation Heatmap",
        )
        fig_corr.update_layout(height=max(400, len(numeric_cols) * 45))
        st.plotly_chart(fig_corr, use_container_width=True)

        st.markdown("#### Strongest Relationships")
        corr_pairs = (
            corr_matrix.where(~np.tril(np.ones(corr_matrix.shape)).astype(bool))
            .stack()
            .reset_index()
        )
        corr_pairs.columns = ["Variable A", "Variable B", "Correlation"]
        corr_pairs["Absolute Correlation"] = corr_pairs["Correlation"].abs()
        top_pairs = corr_pairs.sort_values("Absolute Correlation", ascending=False).head(10)
        st.dataframe(
            top_pairs[["Variable A", "Variable B", "Correlation"]].round(3),
            use_container_width=True,
            hide_index=True,
        )

# ---------------------------------------------------------------- CATEGORICAL TAB
with tab_cat:
    st.subheader("Categorical Analysis")

    if not categorical_cols:
        st.info("No categorical columns are available in the selected data.")
    else:
        selected_cat = st.selectbox("Select a categorical column", categorical_cols)
        value_counts = df[selected_cat].value_counts().head(20)

        fig_cat = px.bar(
            x=value_counts.values,
            y=value_counts.index.astype(str),
            orientation="h",
            labels={"x": "Count", "y": selected_cat},
            color=value_counts.values,
            color_continuous_scale="Teal",
            title=f"Top Categories in {selected_cat}",
        )
        fig_cat.update_layout(showlegend=False, coloraxis_showscale=False, yaxis={"categoryorder": "total ascending"})
        st.plotly_chart(fig_cat, use_container_width=True)

        st.dataframe(
            value_counts.rename("Count").to_frame().assign(
                Percentage=lambda x: (x["Count"] / len(df) * 100).round(1)
            ),
            use_container_width=True,
        )

# ---------------------------------------------------------------- EXPORT TAB
with tab_export:
    st.subheader("Export Results")

    st.markdown("#### Download the filtered dataset")
    csv_data = df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download filtered data (CSV)",
        data=csv_data,
        file_name="filtered_dataset.csv",
        mime="text/csv",
    )

    st.markdown("#### Download the summary report")
    report_text = build_summary_report(df, quality_score, quality_breakdown)
    st.download_button(
        "⬇Download summary report (TXT)",
        data=report_text,
        file_name="data_analysis_summary.txt",
        mime="text/plain",
    )

    with st.expander("Preview report content"):
        st.text(report_text)

# --------------------------------------------------------------------------------
# FOOTER
# --------------------------------------------------------------------------------
st.markdown(
    """
    <div class="footer-note">
        Universal Data Analyser — a lightweight, self-contained tool for exploratory data analysis.
    </div>
    """,
    unsafe_allow_html=True,
)
