import hashlib
import io
import json
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from function_tools.analyst_tools import generate_dashboard_layout, suggest_kpi_metrics
from function_tools.scientist_tools import recommend_ml_problem_type, suggest_feature_engineering


def read_dataset(content: bytes) -> pd.DataFrame:
    df = pd.read_csv(io.BytesIO(content))
    if df.empty:
        raise ValueError("The CSV needs at least one data row.")
    return df


def summarize_dataset(df: pd.DataFrame) -> dict:
    numeric = df.select_dtypes("number")
    return {
        "rows": len(df),
        "columns": len(df.columns),
        "duplicate_rows": int(df.duplicated().sum()),
        "missing_cells": int(df.isna().sum().sum()),
        "schema": {column: str(dtype) for column, dtype in df.dtypes.items()},
        "missing_by_column": {column: int(count) for column, count in df.isna().sum().items()},
        "numeric_summary": json.loads(numeric.describe().to_json()) if len(numeric.columns) else {},
    }


def render_dataset_workspace(base_dir: Path) -> tuple[str | None, str]:
    uploaded = st.file_uploader("Upload a CSV dataset", type="csv")
    use_sample = st.checkbox("Use the sample sales dataset", disabled=uploaded is not None)
    if uploaded is None and not use_sample:
        st.session_state.pop("parsed_dataset_key", None)
        st.session_state.pop("parsed_dataset", None)
        return None, ""

    try:
        content = uploaded.getvalue() if uploaded else (base_dir / "sample_data/sales.csv").read_bytes()
        key = hashlib.sha256(content).hexdigest()
        if st.session_state.get("parsed_dataset_key") != key:
            df = read_dataset(content)
            st.session_state.parsed_dataset = (df, summarize_dataset(df))
            st.session_state.parsed_dataset_key = key
        df, profile = st.session_state.parsed_dataset
    except (OSError, ValueError) as error:
        st.session_state.pop("parsed_dataset_key", None)
        st.session_state.pop("parsed_dataset", None)
        st.error(f"Could not read the dataset. {error}")
        return None, ""

    columns = list(df.columns)
    overview, recommendations, report_tab = st.tabs(["Dataset", "Recommendations", "Report"])
    issues = []
    if profile["missing_cells"]:
        issues.append(f"{profile['missing_cells']:,} missing cells")
    if profile["duplicate_rows"]:
        issues.append(f"{profile['duplicate_rows']:,} duplicate rows")
    if len(df) < 50:
        issues.append("Fewer than 50 rows")
    if not issues:
        issues.append("The basic quality checks found no issues.")

    with overview:
        cards = st.columns(4)
        for card, label, field in zip(
            cards, ["Rows", "Columns", "Missing cells", "Duplicate rows"],
            ["rows", "columns", "missing_cells", "duplicate_rows"],
        ):
            card.metric(label, f"{profile[field]:,}")
        st.dataframe(df.head(100), width="stretch")
        with st.expander("Column types and missing values"):
            st.dataframe(pd.DataFrame({
                "Type": profile["schema"], "Missing": profile["missing_by_column"],
            }), width="stretch")
        st.subheader("Data quality")
        for issue in issues:
            st.write(issue)
        numeric_columns = list(profile["numeric_summary"])
        if numeric_columns:
            selected = st.selectbox("Distribution column", numeric_columns)
            st.plotly_chart(px.histogram(df[[selected]].dropna().head(20_000), x=selected))
            if len(df) > 20_000:
                st.caption("The chart uses up to the first 20,000 non-missing values.")

    with recommendations:
        domain = st.selectbox("Business domain", ["General", "Ecommerce", "Banking", "Healthcare", "Education"])
        kpis = suggest_kpi_metrics.func(domain, columns)["recommended_kpis"]
        layout = generate_dashboard_layout.func("Dataset dashboard")["sections"]
        objective = st.text_input("Machine learning objective", placeholder="For example, predict churn")
        ml = recommend_ml_problem_type.func(objective) if objective.strip() else None
        features = suggest_feature_engineering.func(columns)["suggested_features"]
        st.subheader("Suggested KPIs")
        st.write(", ".join(kpis))
        st.subheader("Dashboard layout")
        st.table([{"Page": section["page"], "Chart": section["chart"]} for section in layout])
        st.subheader("Machine learning")
        ml_text = ml["problem_type"].replace("_", " ").title() if ml else "Enter an objective for a recommendation."
        st.write(ml_text)
        st.subheader("Feature engineering")
        st.write(", ".join(features))

    sections = [
        ("Dataset summary", [f"{len(df):,} rows", f"{len(columns):,} columns"]),
        ("Data quality", issues),
        ("Suggested KPIs", kpis),
        ("Dashboard layout", [f"{section['page']} ({section['chart']})" for section in layout]),
        ("Machine learning", [ml_text]),
        ("Feature engineering", features),
    ]
    report = "# Analytics report\n\n" + "\n\n".join(
        f"## {heading}\n\n" + "\n".join(f"- {item}" for item in items)
        for heading, items in sections
    )
    with report_tab:
        st.markdown(report)
        st.download_button("Download Markdown report", report, "analytics_report.md", "text/markdown")
        st.caption(f"{len(report.split()):,} words · {len(report):,} characters · ~{len(report) // 4:,} tokens")

    fields = {
        column[:120]: {
            "type": profile["schema"][column],
            "missing": profile["missing_by_column"][column],
            "statistics": profile["numeric_summary"].get(column),
        }
        for column in columns[:30]
    }
    context = {name: profile[name] for name in ("rows", "columns", "duplicate_rows", "missing_cells")}
    context.update(fields=fields, omitted_columns=max(0, len(columns) - len(fields)))
    return key, json.dumps(context, ensure_ascii=False)
