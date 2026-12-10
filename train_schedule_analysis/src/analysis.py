from pathlib import Path
import pandas as pd
import numpy as np

TIME_FORMAT = "%H:%M:%S"
REQUIRED_COLUMNS = ["Train_No", "Station_Code", "Station_Name", "SN", "Arrival_time", "Departure_Time", "Distance"]

def load_data(source):
    if hasattr(source, "read"):
        return pd.read_csv(source)
    return pd.read_csv(Path(source))

def _parse_time(series):
    s = series.astype(str).str.strip()
    s = s.mask(s.isin(["", "nan", "NaN", "None", "00:00:00"]))
    return pd.to_datetime(s, format=TIME_FORMAT, errors="coerce")

def clean_data(df):
    data = df.copy()
    notes = []
    original_rows = len(data)
    duplicate_rows_removed = int(data.duplicated().sum())
    data = data.drop_duplicates().copy()
    notes.append(f"Removed {duplicate_rows_removed:,} fully duplicated row(s).")
    missing_before = int(data.isna().sum().sum())
    notes.append(f"Found {missing_before:,} missing cell(s) after duplicate removal; no station or train identifiers were imputed.")
    data["SN"] = pd.to_numeric(data["SN"], errors="coerce")
    data["Train_No"] = data["Train_No"].astype(str).str.strip()
    data["Station_Code"] = data["Station_Code"].astype(str).str.strip().str.upper()
    data["Station_Name"] = data["Station_Name"].astype(str).str.strip()
    data = data.sort_values(["Train_No", "SN"], kind="stable").reset_index(drop=True)
    arr = pd.to_datetime(data["Arrival_time"].astype(str).str.strip(), format=TIME_FORMAT, errors="coerce")
    dep = pd.to_datetime(data["Departure_Time"].astype(str).str.strip(), format=TIME_FORMAT, errors="coerce")
    invalid_time_values = int((arr.isna() & ~data["Arrival_time"].astype(str).isin(["00:00:00","nan","None",""])).sum() +
                              (dep.isna() & ~data["Departure_Time"].astype(str).isin(["00:00:00","nan","None",""])).sum())
    # Preserve source schedule fields; normalized helper columns are used for calculations.
    data["_arrival_parsed"] = arr
    data["_departure_parsed"] = dep
    valid = data.groupby("Train_No")["SN"].apply(lambda x: x.dropna().is_monotonic_increasing)
    order_valid_trains = int(valid.sum())
    order_invalid_trains = int((~valid).sum())
    notes.append("Sorted each train by SN (stop sequence) before route analysis.")
    notes.append("00:00:00 is treated as an endpoint placeholder when computing journey duration; original CSV values remain unchanged.")
    notes.append("Route_Number is retained. The supplied file contains one route-number value, so the enquiry uses Train_No and SN.")
    quality = {
        "duplicate_rows_removed": duplicate_rows_removed,
        "invalid_time_values": invalid_time_values,
        "order_valid_trains": order_valid_trains,
        "order_invalid_trains": order_invalid_trains,
        "notes": notes,
    }
    return data, quality

def _duration_for_group(g):
    g = g.sort_values("SN", kind="stable")
    first_dep = g["_departure_parsed"].iloc[0]
    last_arr = g["_arrival_parsed"].iloc[-1]
    if pd.isna(first_dep) or pd.isna(last_arr):
        return np.nan, None, None
    start = first_dep
    end = last_arr
    if end < start:
        end += pd.Timedelta(days=1)
    minutes = (end - start).total_seconds()/60
    return minutes, start.strftime("%H:%M:%S"), last_arr.strftime("%H:%M:%S")

def build_train_summary(data):
    rows=[]
    for train, g in data.groupby("Train_No", sort=False):
        g=g.sort_values("SN", kind="stable")
        minutes, start, end = _duration_for_group(g)
        rows.append({
            "Train_No": train,
            "Starting_Station": str(g.iloc[0]["Station_Name"]),
            "Ending_Station": str(g.iloc[-1]["Station_Name"]),
            "Stops": max(len(g)-2, 0),
            "Station_Count": len(g),
            "Start_Departure": start or "Unavailable",
            "End_Arrival": end or "Unavailable",
            "Duration_Minutes": minutes,
            "Journey_Duration": (f"{int(minutes//60)}h {int(minutes%60)}m" if pd.notna(minutes) else "Unavailable"),
            "Route_Type": ("Short" if pd.notna(minutes) and minutes <= 300 else "Medium" if pd.notna(minutes) and minutes <= 720 else "Long" if pd.notna(minutes) else "Unavailable"),
        })
    return pd.DataFrame(rows)

def station_frequency(data):
    return (data.groupby(["Station_Code","Station_Name"], dropna=False)
            .agg(Train_Frequency=("Train_No","nunique"), Stop_Records=("Train_No","size"))
            .reset_index().sort_values(["Train_Frequency","Station_Name"], ascending=[False,True]))

def route_metrics(summary):
    return summary.copy()

def advanced_tables(data):
    # Cross-tab each station against the train's estimated duration category.
    train_summary = build_train_summary(data)[["Train_No", "Route_Type"]]
    tagged = data.merge(train_summary, on="Train_No", how="left")
    pivot = pd.crosstab(tagged["Station_Name"], tagged["Route_Type"], values=tagged["Train_No"],
                        aggfunc=lambda values: values.nunique()).fillna(0).astype(int)
    pivot["All trains"] = pivot.sum(axis=1)
    pivot = pivot.reset_index().sort_values("All trains", ascending=False)

    # Also expose the most common origin-destination pairs as a route-level cross-tab summary.
    endpoints = data.sort_values(["Train_No","SN"]).groupby("Train_No").agg(
        Source=("Station_Name","first"), Destination=("Station_Name","last")).reset_index()
    endpoints["Route"] = endpoints["Source"].astype(str) + " → " + endpoints["Destination"].astype(str)
    route_counts = endpoints.groupby("Route").agg(Train_Count=("Train_No","nunique")).reset_index()
    cross = route_counts.sort_values("Train_Count", ascending=False)
    return pivot, cross

def direct_trains(data, source, destination):
    matches=[]
    for train, g in data.groupby("Train_No", sort=False):
        g=g.sort_values("SN", kind="stable").reset_index(drop=True)
        names=g["Station_Name"].astype(str).tolist()
        src_indices=[i for i,n in enumerate(names) if n.casefold()==source.casefold()]
        dst_indices=[i for i,n in enumerate(names) if n.casefold()==destination.casefold()]
        pairs=[(i,j) for i in src_indices for j in dst_indices if i<j]
        if not pairs:
            continue
        i,j=pairs[0]
        sub=g.iloc[i:j+1]
        dep=pd.to_datetime(str(sub.iloc[0]["Departure_Time"]), format=TIME_FORMAT, errors="coerce")
        arr=pd.to_datetime(str(sub.iloc[-1]["Arrival_time"]), format=TIME_FORMAT, errors="coerce")
        duration="Unavailable"
        if pd.notna(dep) and pd.notna(arr):
            if arr < dep: arr += pd.Timedelta(days=1)
            mins=int((arr-dep).total_seconds()/60)
            duration=f"{mins//60}h {mins%60}m"
        matches.append({
            "Train_No": train,
            "Source": source,
            "Destination": destination,
            "Departure": str(sub.iloc[0]["Departure_Time"]),
            "Arrival": str(sub.iloc[-1]["Arrival_time"]),
            "Estimated_Duration": duration,
            "Stops_Between": max(len(sub)-2,0),
            "Station_Sequence": " → ".join(sub["Station_Name"].astype(str).tolist())
        })
    return pd.DataFrame(matches).sort_values("Train_No") if matches else pd.DataFrame(
        columns=["Train_No","Source","Destination","Departure","Arrival","Estimated_Duration","Stops_Between","Station_Sequence"])

def dataset_profile(df):
    return {"rows": len(df), "columns": len(df.columns), "trains": df["Train_No"].nunique(),
            "stations": df["Station_Name"].nunique()}
