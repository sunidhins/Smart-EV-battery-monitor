"""Summarize battery telemetry and save plots plus a human-readable report."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

if __package__:
    from .bms_core import DATA_FILE, REPORT_DIR, classify_battery, load_battery_data
else:
    from bms_core import DATA_FILE, REPORT_DIR, classify_battery, load_battery_data


def run_analysis() -> dict[str, object]:
    data = load_battery_data(DATA_FILE)
    annotated = classify_battery(data)
    REPORT_DIR.mkdir(parents=True, exist_ok=True)

    metrics = {
        "samples": len(data),
        "average_voltage_v": data["Voltage_V"].mean(),
        "average_current_a": data["Current_A"].mean(),
        "average_soc_percent": data["SOC_percent"].mean(),
        "average_temperature_c": data["Temperature_C"].mean(),
        "overall_status": "CRITICAL" if (annotated["Battery_Status"] == "CRITICAL").any()
        else "WARNING" if (annotated["Battery_Status"] == "WARNING").any()
        else "SAFE",
    }
    event_counts = {
        "overheating": int((data["Temperature_C"] > 45).sum()),
        "low_voltage": int((data["Voltage_V"] < 3.0).sum()),
        "over_voltage": int((data["Voltage_V"] > 4.2).sum()),
        "low_soc": int((data["SOC_percent"] < 20).sum()),
    }

    chart_specs = (
        ("Voltage_V", "voltage_monitoring.png", "EV battery voltage monitoring", "Voltage (V)", None),
        ("SOC_percent", "soc_monitoring.png", "EV battery state of charge", "SOC (%)", None),
        ("Temperature_C", "temperature_monitoring.png", "EV battery temperature monitoring", "Temperature (°C)", 45),
        ("Current_A", "current_monitoring.png", "EV battery current monitoring", "Current (A)", None),
    )
    chart_paths = []
    for column, filename, title, ylabel, safety_limit in chart_specs:
        figure, axis = plt.subplots(figsize=(10, 4.5))
        axis.plot(data["Time_s"], data[column], linewidth=1.8)
        if safety_limit is not None:
            axis.axhline(safety_limit, color="red", linestyle="--", label="Safety limit")
            axis.legend()
        axis.set(title=title, xlabel="Time (seconds)", ylabel=ylabel)
        axis.grid(True, alpha=0.3)
        figure.tight_layout()
        path = REPORT_DIR / filename
        figure.savefig(path, dpi=160)
        plt.close(figure)
        chart_paths.append(path)

    report_lines = [
        "SMART EV BATTERY MANAGEMENT SYSTEM",
        "Battery telemetry analysis",
        "=" * 42,
        f"Samples analyzed: {metrics['samples']}",
        f"Time range: {data['Time_s'].iloc[0]}–{data['Time_s'].iloc[-1]} seconds",
        f"Average voltage: {metrics['average_voltage_v']:.2f} V",
        f"Average current: {metrics['average_current_a']:.2f} A",
        f"Average state of charge: {metrics['average_soc_percent']:.2f}%",
        f"Average temperature: {metrics['average_temperature_c']:.2f} °C",
        f"Overall battery status: {metrics['overall_status']}",
        "",
        "Detected sample counts:",
        *(f"  {name.replace('_', ' ').title()}: {count}" for name, count in event_counts.items()),
        "",
        "Generated charts:",
        *(f"  {path.name}" for path in chart_paths),
        "",
        "Note: results are based on simulated telemetry and educational thresholds.",
    ]
    report_path = REPORT_DIR / "battery_report.txt"
    report_path.write_text("\n".join(report_lines), encoding="utf-8")
    metrics["event_counts"] = event_counts
    metrics["chart_paths"] = chart_paths
    metrics["report_path"] = report_path
    return metrics


def main() -> None:
    metrics = run_analysis()
    print("\n========== BATTERY ANALYSIS ==========")
    for key, value in metrics.items():
        if key not in {"chart_paths", "report_path", "event_counts"}:
            print(f"{key.replace('_', ' ').title():<28}: {value}")
    print(f"Event counts: {metrics['event_counts']}")
    print(f"Report: {metrics['report_path']}")
    print("Charts:")
    for path in metrics["chart_paths"]:
        print(f"  {path}")


if __name__ == "__main__":
    main()