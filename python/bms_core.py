"""Shared, testable logic for the Smart EV Battery Management System."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_FILE = BASE_DIR / "matlab" / "battery_data.csv"
REPORT_DIR = BASE_DIR / "reports"
REQUIRED_COLUMNS = (
    "Time_s",
    "Voltage_V",
    "Current_A",
    "Temperature_C",
    "SOC_percent",
)
NOMINAL_CAPACITY_AH = 2.5
MIN_VOLTAGE_V = 3.0
MAX_VOLTAGE_V = 4.2
MIN_SOC_PERCENT = 20.0
MAX_TEMPERATURE_C = 45.0


def load_battery_data(path: Path | str = DATA_FILE) -> pd.DataFrame:
    """Load and validate the canonical battery data CSV."""
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"Battery data file not found: {path}")

    data = pd.read_csv(path)
    missing = [column for column in REQUIRED_COLUMNS if column not in data.columns]
    if missing:
        raise ValueError(f"Battery data is missing required columns: {', '.join(missing)}")
    if data.empty:
        raise ValueError("Battery data contains no samples.")

    data = data.loc[:, REQUIRED_COLUMNS].copy()
    for column in REQUIRED_COLUMNS:
        data[column] = pd.to_numeric(data[column], errors="coerce")
    if data.isna().any().any() or not np.isfinite(data.to_numpy(dtype=float)).all():
        raise ValueError("Battery data contains missing or non-numeric values.")
    if (data["SOC_percent"] < 0).any() or (data["SOC_percent"] > 100).any():
        raise ValueError("SOC_percent values must be between 0 and 100.")
    if len(data) > 1 and (data["Time_s"].diff().dropna() <= 0).any():
        raise ValueError("Time_s values must be strictly increasing.")
    return data.reset_index(drop=True)


def classify_battery(data: pd.DataFrame) -> pd.DataFrame:
    """Return samples annotated with the highest-priority detected fault."""
    annotated = data.copy()
    annotated["Fault"] = "NORMAL"
    annotated["Severity"] = "LOW"

    warning = annotated["SOC_percent"] < MIN_SOC_PERCENT
    annotated.loc[warning, ["Fault", "Severity"]] = ["LOW_SOC", "MEDIUM"]

    overheating = annotated["Temperature_C"] > MAX_TEMPERATURE_C
    low_voltage = annotated["Voltage_V"] < MIN_VOLTAGE_V
    over_voltage = annotated["Voltage_V"] > MAX_VOLTAGE_V
    annotated.loc[overheating, ["Fault", "Severity"]] = ["OVERHEATING", "HIGH"]
    annotated.loc[low_voltage, ["Fault", "Severity"]] = ["LOW_VOLTAGE", "HIGH"]
    annotated.loc[over_voltage, ["Fault", "Severity"]] = ["OVER_VOLTAGE", "HIGH"]
    annotated["Battery_Status"] = annotated["Severity"].map(
        {"LOW": "SAFE", "MEDIUM": "WARNING", "HIGH": "CRITICAL"}
    )
    return annotated


def estimate_battery_health(
    data: pd.DataFrame,
    nominal_capacity_ah: float = NOMINAL_CAPACITY_AH,
) -> dict[str, float | str | None]:
    """Estimate capacity from current throughput and SOC change.

    This is a simulation-based estimate, not a substitute for a calibrated
    battery capacity test or a production BMS health estimator.
    """
    if nominal_capacity_ah <= 0:
        raise ValueError("nominal_capacity_ah must be positive.")
    if len(data) < 2:
        raise ValueError("At least two samples are required to estimate health.")

    time_s = data["Time_s"].to_numpy(dtype=float)
    current_a = np.abs(data["Current_A"].to_numpy(dtype=float))
    throughput_ah = float(np.trapezoid(current_a, time_s) / 3600.0)
    soc_drop_percent = float(data["SOC_percent"].iloc[0] - data["SOC_percent"].iloc[-1])

    if soc_drop_percent <= 0:
        estimated_capacity_ah = None
        soh_percent = None
        health_status = "INSUFFICIENT DISCHARGE DATA"
    else:
        estimated_capacity_ah = throughput_ah / (soc_drop_percent / 100.0)
        soh_percent = float(np.clip(estimated_capacity_ah / nominal_capacity_ah * 100.0, 0, 100))
        if soh_percent >= 90:
            health_status = "EXCELLENT"
        elif soh_percent >= 80:
            health_status = "GOOD"
        elif soh_percent >= 70:
            health_status = "FAIR"
        else:
            health_status = "DEGRADED"

    return {
        "nominal_capacity_ah": float(nominal_capacity_ah),
        "throughput_ah": throughput_ah,
        "estimated_capacity_ah": estimated_capacity_ah,
        "average_current_a": float(data["Current_A"].mean()),
        "soc_drop_percent": soc_drop_percent,
        "soh_percent": soh_percent,
        "health_status": health_status,
    }
