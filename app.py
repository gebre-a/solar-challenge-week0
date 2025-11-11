# # solar_dashboard.py
import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
from pathlib import Path

# ----------------------------------------------------------------
# 1. Page Setup
# ----------------------------------------------------------------
st.set_page_config(
    page_title="Solar Dataset Comparison Dashboard",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.title("Solar Energy Data: Cross-Country Comparison")
st.markdown(
    """
Explore solar irradiance data (**GHI**, **DNI**, **DHI**) across Benin, Sierra Leone, and Togo.  
Use the sidebar filters to explore interactive charts and summary statistics.
"""
)

# ----------------------------------------------------------------
# 2. Data Loader (cached)
# ----------------------------------------------------------------
DATA_DIR = Path("data")

@st.cache_data(ttl=3600)          # refresh cache every hour
def load_data() -> pd.DataFrame:
    """Load, clean and combine the three country CSVs."""
    files = {
        "Benin": DATA_DIR / "benin_clean.csv",
        "Sierra Leone": DATA_DIR / "sierraleone_clean.csv",
        "Togo": DATA_DIR / "togo_clean.csv",
    }

    dfs = []
    for country, path in files.items():
        if not path.is_file():
            st.error(f"Missing file: `{path}`")
            st.stop()

        df = pd.read_csv(path)
        # ----------------------------------------------------
        # Find a datetime column (case-insensitive)
        # ----------------------------------------------------
        date_col = next(
            (c for c in df.columns if "date" in c.lower()), None
        )
        if date_col:
            df[date_col] = pd.to_datetime(df[date_col], errors="coerce")

        df["Country"] = country
        dfs.append(df)

    combined = pd.concat(dfs, ignore_index=True)
    return combined


df = load_data()

# ----------------------------------------------------------------
# 3. Sidebar Filters
# ----------------------------------------------------------------
st.sidebar.header("Filter Options")

# Countries
selected_countries = st.sidebar.multiselect(
    "Select Countries",
    options=sorted(df["Country"].unique()),
    default=sorted(df["Country"].unique()),
)

# Metric
metric_options = ["GHI", "DNI", "DHI"]
metric = st.sidebar.selectbox("Select Metric", metric_options)

# Date column (only real datetime columns)
date_columns = [
    col for col in df.columns
    if pd.api.types.is_datetime64_any_dtype(df[col])
]
date_col = st.sidebar.selectbox(
    "Select Date Column",
    options=date_columns,
    index=0 if date_columns else None,
)

# ----------------------------------------------------------------
# 4. Apply filters
# ----------------------------------------------------------------
mask = df["Country"].isin(selected_countries)
df_filtered = df.loc[mask].dropna(subset=[metric]).copy()

if df_filtered.empty:
    st.warning("No data matches the selected filters.")
    st.stop()

# ----------------------------------------------------------------
# 5. Boxplot: Distribution by Country
# ----------------------------------------------------------------
st.subheader(f"{metric} Distribution by Country")
fig, ax = plt.subplots(figsize=(8, 4))
sns.boxplot(data=df_filtered, x="Country", y=metric, palette="Set2", ax=ax)
ax.set_ylabel(f"{metric} (W/m²)")
ax.set_xlabel("")
st.pyplot(fig)
plt.close(fig)   # free memory

# ----------------------------------------------------------------
# 6. Summary Statistics Table
# ----------------------------------------------------------------
st.subheader("Summary Statistics Table")
stats = (
    df_filtered.groupby("Country")[metric]
    .agg(["mean", "median", "std"])
    .round(2)
)
st.dataframe(stats, use_container_width=True)

# ----------------------------------------------------------------
# 7. Bar Chart: Country Ranking by Average Metric
# ----------------------------------------------------------------
st.subheader(f"Country Ranking by Average {metric}")
bar_data = stats["mean"].sort_values(ascending=False)

fig2, ax2 = plt.subplots(figsize=(7, 4))
sns.barplot(x=bar_data.index, y=bar_data.values, palette="viridis", ax=ax2)
ax2.set_ylabel(f"Average {metric} (W/m²)")
ax2.set_xlabel("")
for i, val in enumerate(bar_data.values):
    ax2.text(i, val + val * 0.01, f"{val:.2f}", ha="center", va="bottom", fontsize=9)
st.pyplot(fig2)
plt.close(fig2)

# ----------------------------------------------------------------
# 8. Time-Series Line Chart (if a date column exists)
# ----------------------------------------------------------------
if date_col and pd.api.types.is_datetime64_any_dtype(df_filtered[date_col]):
    st.subheader(f"{metric} Trend Over Time")

    # Optional: resample to daily mean to avoid overcrowded line plots
    df_ts = (
        df_filtered
        .set_index(date_col)
        .groupby("Country")[metric]
        .resample("D")
        .mean()
        .reset_index()
    )

    fig3, ax3 = plt.subplots(figsize=(11, 5))
    sns.lineplot(
        data=df_ts,
        x=date_col,
        y=metric,
        hue="Country",
        marker="o",
        ax=ax3,
    )
    ax3.set_ylabel(f"{metric} (W/m²)")
    ax3.set_xlabel("Date")
    ax3.legend(title="Country")
    st.pyplot(fig3)
    plt.close(fig3)

# ----------------------------------------------------------------
# 9. Data Download Option
# ----------------------------------------------------------------
st.subheader("Download Filtered Data")
csv = df_filtered.to_csv(index=False).encode("utf-8")
st.download_button(
    label="Download CSV",
    data=csv,
    file_name=f"solar_{metric.lower()}_filtered.csv",
    mime="text/csv",
)

# ----------------------------------------------------------------
# Footer
# ----------------------------------------------------------------
st.markdown("---")
st.caption("**Developed by Gebrekidan A. | Solar Data Discovery Project | 2025**")