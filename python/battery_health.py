"""Estimate battery state of health from the simulated discharge cycle."""

import pandas as pd

if __package__:
    from .bms_core import DATA_FILE, NOMINAL_CAPACITY_AH, REPORT_DIR, estimate_battery_health, load_battery_data
else:
    from bms_core import DATA_FILE, NOMINAL_CAPACITY_AH, REPORT_DIR, estimate_battery_health, load_battery_data


def run_health_analysis() -> dict[str, float | str | None]:
    data = load_battery_data(DATA_FILE)
    health = estimate_battery_health(data, NOMINAL_CAPACITY_AH)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    report = pd.DataFrame(
        {
            "Parameter": [
                "Nominal Capacity (Ah)",
                "Discharged Throughput (Ah)",
                "Estimated Capacity (Ah)",
                "Average Current (A)",
                "SOC Change (%)",
                "Battery SOH (%)",
                "Health Status",
            ],
            "Value": [
                health["nominal_capacity_ah"],
                health["throughput_ah"],
                health["estimated_capacity_ah"],
                health["average_current_a"],
                health["soc_drop_percent"],
                health["soh_percent"],
                health["health_status"],
            ],
        }
    )
    report.to_csv(REPORT_DIR / "battery_health_report.csv", index=False)
    return health


def main() -> None:
    health = run_health_analysis()
    print("\n========== BATTERY HEALTH ==========")
    for key, value in health.items():
        print(f"{key.replace('_', ' ').title():<28}: {value}")
    print(f"Report saved to {REPORT_DIR / 'battery_health_report.csv'}")


if __name__ == "__main__":
    main()