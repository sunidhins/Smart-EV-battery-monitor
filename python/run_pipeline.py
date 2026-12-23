"""Run the complete simulation, analysis, ML, and database workflows."""

if __package__:
    from .analyze_battery import run_analysis
    from .battery_health import run_health_analysis
    from .database import initialize_database
    from .fault_detection import run_fault_detection
    from .generate_data import generate_battery_data
    from .ml_fault_prediction import run_ml_analysis
else:
    from analyze_battery import run_analysis
    from battery_health import run_health_analysis
    from database import initialize_database
    from fault_detection import run_fault_detection
    from generate_data import generate_battery_data
    from ml_fault_prediction import run_ml_analysis


def main() -> None:
    generated = generate_battery_data()
    analysis = run_analysis()
    health = run_health_analysis()
    _, fault_summary, overall_status, fault_report = run_fault_detection()
    ml_results = run_ml_analysis()
    database_records = initialize_database()

    print("\nSmart EV BMS pipeline completed successfully.")
    print(f"Telemetry samples: {len(generated)}")
    print(f"Overall safety status: {overall_status}")
    print(f"Fault counts: {fault_summary}")
    print(f"Estimated SOH: {health['soh_percent']:.1f}% ({health['health_status']})")
    print(f"ML demonstration accuracy: {ml_results['accuracy']:.2%}")
    print(f"SQLite records: {database_records}")
    print(f"Analysis report: {analysis['report_path']}")
    print(f"Fault report: {fault_report}")


if __name__ == "__main__":
    main()
