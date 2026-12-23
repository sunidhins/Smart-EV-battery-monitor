# Smart EV Battery Management System

A small educational battery-management project combining simulated EV telemetry, threshold-based diagnostics, a state-of-health estimate, a scikit-learn demonstration classifier, SQLite storage, and a Streamlit dashboard.

> **Safety note:** This project uses synthetic data and illustrative thresholds. Its results are not validated for real battery packs, vehicle control, charging decisions, or safety-critical use.

## Project layout

- `python/generate_data.py` — generates a one-hour, 10-second-interval simulation and writes the shared CSV schema.
- `python/analyze_battery.py` — summary statistics, event counts, four charts, and `reports/battery_report.txt`.
- `python/battery_health.py` — estimates capacity/SOH from discharge throughput and writes a CSV report.
- `python/fault_detection.py` — classifies each sample and writes detailed fault results.
- `python/ml_fault_prediction.py` — trains/evaluates a Random Forest on threshold-generated demo labels.
- `python/database.py` — replaces SQLite telemetry from the canonical CSV.
- `python/dashboard.py` — interactive Streamlit monitoring dashboard.
- `matlab/battery_simulation.m` — optional MATLAB simulation that exports the same column names.
- `reports/` — generated CSV, text, and chart artifacts.

## Setup

Use Python 3.11 or newer. From the project root, create and activate a virtual environment, then install dependencies:

```powershell
py -3 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r python\requirements.txt
```

If PowerShell blocks activation for the current terminal, use `Set-ExecutionPolicy -Scope Process -ExecutionPolicy RemoteSigned` and activate again. Alternatively, call `.venv\Scripts\python.exe` directly.

## Run the complete workflow

Run the complete workflow from the project root. The scripts resolve files relative to their own location, so they also work if launched from another working directory.

```powershell
python python\run_pipeline.py
streamlit run python\dashboard.py
```

To run one stage by itself, invoke its script directly, for example `python python\fault_detection.py` or `python python\database.py`.

The dashboard creates the database from the CSV on first run. Use **Refresh database from CSV** in the sidebar after regenerating or replacing telemetry. Stop the local dashboard with Ctrl+C in its terminal.

## Tests

Run the standard-library test suite from the project root:

```powershell
python -m unittest discover -s . -p "test.py" -v
```

## Telemetry format

The Python and MATLAB generators both produce `matlab/battery_data.csv` with these required columns:

| Column | Unit |
| --- | --- |
| `Time_s` | seconds |
| `Voltage_V` | volts |
| `Current_A` | amperes |
| `Temperature_C` | degrees Celsius |
| `SOC_percent` | percent (0–100) |

The generator injects short over-temperature, low-voltage, and over-voltage events to make diagnostic and dashboard paths visible. The final part of the one-hour discharge also exercises low-SOC warning logic.

## What the estimates mean

- Threshold diagnostics are simple rules for demonstration and use a priority of critical voltage/temperature faults over low-SOC warnings.
- SOH is estimated using integrated discharge current divided by the observed SOC fraction. It requires a measurable discharge window and does not model aging, cell imbalance, temperature correction, or measurement uncertainty.
- ML target labels are created by the same threshold rules used by the detector. A high score only shows the model can reproduce those synthetic labels; it is **not** evidence of future-fault prediction or real-world accuracy.

## MATLAB / Simulink

Open and run `matlab/battery_simulation.m` in MATLAB to regenerate the compatible CSV and plots. The included Simulink model is retained as a project artifact; running it requires MATLAB/Simulink and any model-specific blocks available on that machine.
