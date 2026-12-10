import pandas as pd
from src.analysis import clean_data, build_train_summary, direct_trains

def test_summary_and_direct_lookup():
    df = pd.DataFrame([
        {"SN":1,"Train_No":1,"Station_Code":"AAA","Station_Name":"Alpha","Route_Number":1,"Arrival_time":"00:00:00","Departure_Time":"08:00:00","Distance":0},
        {"SN":2,"Train_No":1,"Station_Code":"BBB","Station_Name":"Beta","Route_Number":1,"Arrival_time":"09:00:00","Departure_Time":"09:02:00","Distance":50},
        {"SN":3,"Train_No":1,"Station_Code":"CCC","Station_Name":"Gamma","Route_Number":1,"Arrival_time":"10:00:00","Departure_Time":"00:00:00","Distance":100},
    ])
    clean, _ = clean_data(df)
    summary = build_train_summary(clean)
    assert summary.iloc[0]["Stops"] == 1
    assert summary.iloc[0]["Duration_Minutes"] == 120
    result = direct_trains(clean, "Alpha", "Gamma")
    assert len(result) == 1
    assert result.iloc[0]["Estimated_Duration"] == "2h 0m"
