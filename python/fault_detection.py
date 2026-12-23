"""Apply threshold-based safety checks and save per-sample diagnostics."""

if __package__:
    from .bms_core import DATA_FILE, REPORT_DIR, classify_battery, load_battery_data
else:
    from bms_core import DATA_FILE, REPORT_DIR, classify_battery, load_battery_data


def run_fault_detection():
    data = classify_battery(load_battery_data(DATA_FILE))
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    output_path = REPORT_DIR / "fault_detection_results.csv"
    data.to_csv(output_path, index=False)
    summary = data["Fault"].value_counts().to_dict()
    status = "CRITICAL" if (data["Battery_Status"] == "CRITICAL").any() else (
        "WARNING" if (data["Battery_Status"] == "WARNING").any() else "SAFE"
    )
    return data, summary, status, output_path


def main() -> None:
    data, summary, status, output_path = run_fault_detection()
    print(f"Analyzed {len(data)} battery samples.")
    print("Fault summary:")
    for fault, count in summary.items():
        print(f"  {fault:<22}: {count}")
    print(f"Overall status: {status}")
    print(f"Detailed results: {output_path}")


if __name__ == "__main__":
    main()