"""Generate a reproducible one-hour EV battery simulation dataset."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd

if __package__:
    from .bms_core import DATA_FILE, NOMINAL_CAPACITY_AH
else:
    from bms_core import DATA_FILE, NOMINAL_CAPACITY_AH


def generate_battery_data(
    output_path=DATA_FILE,
    duration_s: int = 3600,
    sample_interval_s: int = 10,
) -> pd.DataFrame:
    """Generate telemetry with normal operation and a few injected fault events."""
    if duration_s <= 0 or sample_interval_s <= 0:
        raise ValueError("duration_s and sample_interval_s must be positive.")

    time_s = np.arange(0, duration_s, sample_interval_s, dtype=float)
    current_a = 2.0 + 0.35 * np.sin(time_s / 180) + 0.15 * np.cos(time_s / 75)
    discharged_ah = np.cumsum(current_a) * sample_interval_s / 3600.0
    soc_percent = np.clip(100 - discharged_ah / NOMINAL_CAPACITY_AH * 100, 0, 100)
    voltage_v = 3.0 + 1.2 * soc_percent / 100 - current_a * 0.025 + 0.015 * np.sin(time_s / 35)
    temperature_c = 25 + 2.5 * (1 - np.exp(-time_s / 900)) + 0.4 * np.sin(time_s / 120)

    # Inject a few events so the detection and dashboard flows have positive cases.
    temperature_c[(time_s >= 1200) & (time_s < 1260)] = 47.0
    voltage_v[(time_s >= 2400) & (time_s < 2460)] = 2.85
    voltage_v[(time_s >= 600) & (time_s < 630)] = 4.25

    data = pd.DataFrame(
        {
            "Time_s": time_s.astype(int),
            "Voltage_V": voltage_v,
            "Current_A": current_a,
            "Temperature_C": temperature_c,
            "SOC_percent": soc_percent,
        }
    )
    output_path = Path(output_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    data.to_csv(output_path, index=False)
    return data


def main() -> None:
    data = generate_battery_data()
    print(f"Generated {len(data)} samples at {DATA_FILE}")
    print(data.head().to_string(index=False))


if __name__ == "__main__":
    main()