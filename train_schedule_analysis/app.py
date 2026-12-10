from pathlib import Path
import sys
import pandas as pd
import streamlit as st
import matplotlib.pyplot as plt
import seaborn as sns

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from src.analysis import load_data, build_train_summary, clean_data, station_frequency, route_metrics, advanced_tables, direct_trains, dataset_profile

st.set_page_config(page_title="Train Schedule Analytics", page_icon="🚆", layout="wide")
st.title("🚆 Train Schedule Analysis & Route Enquiry")
st.caption("Sysslan IT Solutions internship task | Levels 1–6")
st.markdown("Explore the supplied train schedule dataset, review data quality, compare routes and stations, and search for direct trains.")

uploaded = st.sidebar.file_uploader("Optional: upload another CSV", type=["csv"])
data_path = ROOT / "data" / "Dataset1.csv"
try:
    raw = load_data(uploaded if uploaded is not None else data_path)
except Exception as exc:
    st.error(f"Could not load the dataset: {exc}")
    st.stop()

required = {"Train_No", "Station_Code", "Station_Name", "SN", "Arrival_time", "Departure_Time", "Distance"}
missing = required - set(raw.columns)
if missing:
    st.error("The CSV is missing required columns: " + ", ".join(sorted(missing)))
    st.stop()

cleaned, quality = clean_data(raw)
summary = build_train_summary(cleaned)
freq = station_frequency(cleaned)
metrics = route_metrics(summary)

with st.sidebar:
    st.header("Dataset")
    st.metric("Rows", f"{len(raw):,}")
    st.metric("Train numbers", f"{raw['Train_No'].nunique():,}")
    st.caption("The app uses the uploaded CSV or the included data/Dataset1.csv file.")
    st.divider()
    st.caption("Journey duration is estimated from the first scheduled departure to the final scheduled arrival, rolling over midnight when needed. A displayed 00:00:00 endpoint is treated as a missing endpoint time.")

tabs = st.tabs(["Level 1 · Overview", "Level 2 · Processing", "Level 3 · Data quality", "Level 4 · Basic analysis", "Level 5 · Advanced analysis", "Level 6 · Train enquiry"])

with tabs[0]:
    st.subheader("1. Dataset overview")
    prof = dataset_profile(raw)
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Records", f"{prof['rows']:,}")
    c2.metric("Attributes", prof["columns"])
    c3.metric("Unique trains", f"{prof['trains']:,}")
    c4.metric("Stations", f"{prof['stations']:,}")
    st.write("**Columns and data types**")
    dtype_df = pd.DataFrame({"Column": raw.columns, "Data type": raw.dtypes.astype(str).values, "Non-null": raw.notna().sum().values})
    st.dataframe(dtype_df, use_container_width=True, hide_index=True)
    st.write("**Train start and end stations, with stop counts**")
    st.dataframe(summary[["Train_No","Starting_Station","Ending_Station","Stops","Journey_Duration","Route_Type"]].sort_values("Train_No").head(500), use_container_width=True, hide_index=True)
    st.caption("Showing the first 500 train summaries; download the complete table below.")
    st.download_button("Download all train summaries (CSV)", summary.to_csv(index=False).encode("utf-8"), "train_summary.csv", "text/csv")
    if not summary.empty:
        max_stops = summary["Stops"].max()
        min_stops = summary["Stops"].min()
        a,b = st.columns(2)
        a.write(f"**Maximum stops:** {max_stops:,}")
        a.dataframe(summary.loc[summary.Stops.eq(max_stops), ["Train_No","Starting_Station","Ending_Station","Stops"]], hide_index=True, use_container_width=True)
        b.write(f"**Minimum stops:** {min_stops:,}")
        b.dataframe(summary.loc[summary.Stops.eq(min_stops), ["Train_No","Starting_Station","Ending_Station","Stops"]], hide_index=True, use_container_width=True)

with tabs[1]:
    st.subheader("2. Schedule standardization and journey duration")
    st.write("Arrival/departure values are parsed as 24-hour times. The journey duration is calculated using the first departure and final arrival; overnight journeys are supported.")
    st.dataframe(summary[["Train_No","Starting_Station","Ending_Station","Start_Departure","End_Arrival","Journey_Duration","Duration_Minutes","Route_Type"]].head(500), use_container_width=True, hide_index=True)
    st.download_button("Download processed train summary", summary.to_csv(index=False).encode(), "processed_train_summary.csv", "text/csv")
    st.write("**Route classification**")
    st.info("Classification thresholds are configurable below because the task brief does not prescribe numeric boundaries.")
    short_h = st.number_input("Short route: maximum hours", min_value=0.5, max_value=24.0, value=5.0, step=0.5)
    medium_h = st.number_input("Medium route: maximum hours", min_value=short_h, max_value=72.0, value=12.0, step=0.5)
    def classify(m):
        if pd.isna(m): return "Unavailable"
        if m <= short_h*60: return "Short"
        if m <= medium_h*60: return "Medium"
        return "Long"
    summary2 = summary.copy()
    summary2["Route_Type"] = summary2.Duration_Minutes.map(classify)
    st.dataframe(summary2.Route_Type.value_counts().rename_axis("Route type").reset_index(name="Train count"), hide_index=True, use_container_width=True)
    st.write("**Station-wise train frequency**")
    st.dataframe(freq.head(100), use_container_width=True, hide_index=True)
    st.download_button("Download station frequency", freq.to_csv(index=False).encode(), "station_frequency.csv", "text/csv")

with tabs[2]:
    st.subheader("3. Data quality checks")
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Original missing cells", f"{int(raw.isna().sum().sum()):,}")
    c2.metric("Duplicate rows removed", f"{quality['duplicate_rows_removed']:,}")
    c3.metric("Rows after cleaning", f"{len(cleaned):,}")
    c4.metric("Invalid time values", f"{quality['invalid_time_values']:,}")
    st.write("**Missing values by column (original dataset)**")
    st.dataframe(raw.isna().sum().rename("Missing values").reset_index(names="Column"), use_container_width=True, hide_index=True)
    st.write("**Cleaning and validation notes**")
    for note in quality["notes"]:
        st.markdown(f"- {note}")
    st.write("**Station-order validation**")
    st.write(f"{quality['order_valid_trains']:,} trains have non-decreasing stop sequence numbers; {quality['order_invalid_trains']:,} have a sequence-order issue.")
    st.download_button("Download verified dataset", cleaned.to_csv(index=False).encode(), "verified_train_dataset.csv", "text/csv")

with tabs[3]:
    st.subheader("4. Basic analysis and visualization")
    if summary.Duration_Minutes.notna().any():
        fig, ax = plt.subplots(figsize=(9,4))
        sns.histplot(summary.Duration_Minutes.dropna()/60, bins=35, kde=True, ax=ax)
        ax.set_xlabel("Estimated journey duration (hours)")
        ax.set_ylabel("Number of trains")
        ax.set_title("Distribution of train journey durations")
        st.pyplot(fig)
        plt.close(fig)
    st.write("**Average journey duration by route type**")
    dur = summary.dropna(subset=["Duration_Minutes"]).groupby("Route_Type")["Duration_Minutes"].mean().div(60).rename("Average hours").reset_index()
    st.dataframe(dur, use_container_width=True, hide_index=True)
    fig, ax = plt.subplots(figsize=(9,4))
    sns.barplot(data=freq.head(15), x="Train_Frequency", y="Station_Name", ax=ax)
    ax.set_title("15 highest-frequency stations")
    ax.set_xlabel("Number of train records")
    ax.set_ylabel("Station")
    st.pyplot(fig)
    plt.close(fig)
    st.write("**Key observations (calculated from this dataset)**")
    if not summary.empty:
        st.markdown(f"- Train numbers represented: **{summary.Train_No.nunique():,}**.")
        st.markdown(f"- Median recorded stops per train: **{summary.Stops.median():.0f}**.")
        st.markdown(f"- Highest-frequency station in the file: **{freq.iloc[0].Station_Name}** ({int(freq.iloc[0].Train_Frequency):,} records).")
        valid_d = summary.Duration_Minutes.dropna()
        if len(valid_d):
            st.markdown(f"- Median estimated journey duration: **{valid_d.median()/60:.1f} hours**.")

with tabs[4]:
    st.subheader("5. Advanced analysis: pivot tables and cross-tabulations")
    pivot, cross = advanced_tables(cleaned)
    st.write("**Station × route-type train-frequency pivot table**")
    st.dataframe(pivot.head(100), use_container_width=True)
    st.download_button("Download station pivot table", pivot.to_csv().encode(), "station_train_pivot.csv", "text/csv")
    st.write("**Origin–destination route frequency summary**")
    st.dataframe(cross.head(100), use_container_width=True)
    st.download_button("Download cross-tabulation", cross.to_csv().encode(), "route_station_crosstab.csv", "text/csv")

with tabs[5]:
    st.subheader("6. Interactive direct-train enquiry")
    stations = sorted(cleaned["Station_Name"].dropna().astype(str).unique())
    left,right = st.columns(2)
    source = left.selectbox("Source station", stations, index=0 if stations else None)
    destination = right.selectbox("Destination station", stations, index=min(1, len(stations)-1) if len(stations)>1 else 0)
    if source == destination:
        st.warning("Choose two different stations.")
    elif st.button("Find direct trains", type="primary"):
        results = direct_trains(cleaned, source, destination)
        if results.empty:
            st.warning("No direct train was found for this source and destination in the supplied dataset.")
        else:
            st.success(f"Found {len(results):,} direct train(s).")
            st.dataframe(results, use_container_width=True, hide_index=True)
            st.download_button("Download enquiry results", results.to_csv(index=False).encode(), "direct_train_results.csv", "text/csv")
    st.caption("This is a schedule lookup against the supplied static CSV, not a live railway feed. Results show direct services only when both stations occur in the same train's ordered stop list.")

st.divider()
st.caption("Built for the Sysslan IT Solutions Data Analysis Task List. All calculations are based on the supplied CSV; no live railway API is connected.")
