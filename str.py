import os
import pandas as pd
import streamlit as st
import plotly.express as px
import seaborn as sns
import matplotlib.pyplot as plt

# -------------------------------
# CONFIG
# -------------------------------
st.set_page_config(page_title="Solar Data Dashboard", layout="wide")

DATA_FOLDER = "data"

# -------------------------------
# LOAD DATA
# -------------------------------
@st.cache_data
def load_data(folder=DATA_FOLDER):
    csv_files = [f for f in os.listdir(folder) if f.endswith(".csv")]
    data_dict = {}
    for file in csv_files:
        country_name = file.split("_")[0]  # e.g., benin_clean.csv -> 'benin'
        df = pd.read_csv(os.path.join(folder, file))

        # Convert Timestamp safely
        if "Timestamp" in df.columns:
            df["Timestamp"] = pd.to_datetime(df["Timestamp"], errors="coerce").dt.floor("ms")

        data_dict[country_name] = df
    return data_dict

data_dict = load_data()

# -------------------------------
# SIDEBAR
# -------------------------------
st.sidebar.title("Solar Data Dashboard")
selected_countries = st.sidebar.multiselect(
    "Select Countries", options=list(data_dict.keys()), default=list(data_dict.keys())
)

st.sidebar.markdown("---")
st.sidebar.write("📊 Choose plots and analysis")

plot_option = st.sidebar.selectbox(
    "Choose Plot Type",
    ["Summary Statistics", "Time Series Plot", "Boxplot", "Correlation Heatmap", "Cleaning Impact"]
)

# -------------------------------
# HELPER FUNCTIONS
# -------------------------------
def show_summary(df, key=None):
    st.write("### Summary Statistics")
    st.dataframe(df.describe(), use_container_width=True, key=f"summary_{key}")

    st.write("### Missing Values")
    st.dataframe(df.isna().sum(), use_container_width=True, key=f"missing_{key}")

def plot_timeseries(df, y_col, key=None):
    fig = px.line(df, x="Timestamp", y=y_col, title=f"{y_col} Over Time")
    st.plotly_chart(fig, use_container_width=True, key=f"ts_{key}")

def plot_boxplot(df, y_col, key=None):
    fig = px.box(df, y=y_col, points="all", title=f"{y_col} Distribution")
    st.plotly_chart(fig, use_container_width=True, key=f"box_{key}")

def plot_correlation(df, key=None):
    corr = df.select_dtypes(include="number").corr()
    fig, ax = plt.subplots()
    sns.heatmap(corr, annot=True, fmt=".2f", cmap="coolwarm", ax=ax)
    st.pyplot(fig, clear_figure=True)

def cleaning_impact(df, key=None):
    if "Cleaning" in df.columns and "ModA" in df.columns and "ModB" in df.columns:
        df_grouped = df.groupby("Cleaning")[["ModA", "ModB"]].mean().reset_index()
        fig = px.bar(df_grouped, x="Cleaning", y=["ModA", "ModB"], barmode="group",
                     title="Impact of Cleaning on Module Measurements")
        st.plotly_chart(fig, use_container_width=True, key=f"clean_{key}")
    else:
        st.write("No cleaning data available")

# -------------------------------
# MAIN DASHBOARD
# -------------------------------
for idx, country in enumerate(selected_countries):
    st.header(f"Country: {country.capitalize()}")
    df = data_dict[country]

    if plot_option == "Summary Statistics":
        show_summary(df, key=idx)

    elif plot_option == "Time Series Plot":
        col_to_plot = st.selectbox(
            f"Select Column for Time Series ({country})",
            df.select_dtypes(include="number").columns,
            key=f"ts_col_{idx}"
        )
        plot_timeseries(df, col_to_plot, key=idx)

    elif plot_option == "Boxplot":
        col_to_plot = st.selectbox(
            f"Select Column for Boxplot ({country})",
            df.select_dtypes(include="number").columns,
            key=f"box_col_{idx}"
        )
        plot_boxplot(df, col_to_plot, key=idx)

    elif plot_option == "Correlation Heatmap":
        plot_correlation(df, key=idx)

    elif plot_option == "Cleaning Impact":
        cleaning_impact(df, key=idx)
