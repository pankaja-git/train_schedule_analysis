# Train Schedule Analysis & Interactive Route Enquiry

A Python + Streamlit application implementing the six levels in the supplied Sysslan IT Solutions Data Analysis Task List, using `data/Dataset1.csv`.

## Requirements
- Python 3.10 or newer
- Internet access for the first dependency installation

## Setup and run (Windows PowerShell / Command Prompt)

```powershell
cd train_schedule_analysis
py -m venv .venv
.venv\Scripts\activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

If `py` is not available, use `python` to create the virtual environment:

```powershell
python -m venv .venv
```

## Run (macOS / Linux)

```bash
cd train_schedule_analysis
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```

Streamlit prints a local URL (normally http://localhost:8501). Open it in your browser.

## Which file do I run?
Run **`app.py`** through Streamlit. Do not run `src/analysis.py` directly; it contains reusable data-processing functions imported by the app.

## How to use
1. Open the app in your browser.
2. The bundled `data/Dataset1.csv` loads automatically. Use the sidebar uploader to select a different CSV with the same required columns.
3. Navigate through the six tabs:
   - Level 1: dataset dimensions, columns, train endpoints, stop counts, max/min stops.
   - Level 2: standardized schedule fields, estimated journey durations, route categories, station frequency.
   - Level 3: missing/duplicate/time/order checks and verified dataset export.
   - Level 4: duration distribution, route-type comparison, high-frequency stations and observations.
   - Level 5: station pivot table and route endpoint cross-tabulation.
   - Level 6: choose source and destination stations and search for direct trains.
4. Use the Download buttons to export summaries and processed tables as CSV.

## Data interpretation notes
- The supplied CSV has 186,074 rows and 12 columns; the included file has 11,113 distinct train numbers and 8,099 distinct station names.
- The file's `Route_Number` column contains only the value `1`; the analysis therefore groups train services by `Train_No` and orders stops by `SN`.
- `00:00:00` appears at endpoint schedule fields and is treated as a placeholder when estimating whole-train journey duration. The original schedule fields are preserved.
- The brief does not specify thresholds for short/medium/long routes. The app exposes editable thresholds (default: up to 5 hours = short, up to 12 hours = medium, otherwise long).
- The supplied file is a static schedule dataset. The enquiry searches the local CSV; it is not connected to a live railway API and does not show real-time running status.

## Project structure

```text
train_schedule_analysis/
├── app.py
├── requirements.txt
├── README.md
├── data/
│   └── Dataset1.csv
├── src/
│   ├── __init__.py
│   └── analysis.py
└── outputs/
    └── (CSV exports can be saved here if you choose)
```
