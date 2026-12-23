"""Unit tests for the Smart EV BMS core and persistence workflow."""

import tempfile
import unittest
from pathlib import Path

import pandas as pd

from python.bms_core import classify_battery, estimate_battery_health, load_battery_data
from python.database import initialize_database, load_database_data
from python.generate_data import generate_battery_data
from python.ml_fault_prediction import run_ml_analysis


class BatteryManagementTests(unittest.TestCase):
    def test_generator_produces_valid_data_with_expected_safety_classes(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            csv_path = Path(temporary_directory) / "battery_data.csv"
            generated = generate_battery_data(csv_path)
            loaded = load_battery_data(csv_path)

        self.assertEqual(len(generated), 360)
        self.assertEqual(list(loaded.columns), [
            "Time_s", "Voltage_V", "Current_A", "Temperature_C", "SOC_percent"
        ])
        statuses = set(classify_battery(loaded)["Battery_Status"])
        self.assertEqual(statuses, {"SAFE", "WARNING", "CRITICAL"})

    def test_critical_fault_takes_priority_over_low_soc(self):
        sample = pd.DataFrame(
            {
                "Time_s": [0],
                "Voltage_V": [2.8],
                "Current_A": [2.0],
                "Temperature_C": [47.0],
                "SOC_percent": [10.0],
            }
        )
        result = classify_battery(sample).iloc[0]
        self.assertEqual(result["Severity"], "HIGH")
        self.assertEqual(result["Battery_Status"], "CRITICAL")

    def test_capacity_estimate_recovers_nominal_simulated_capacity(self):
        sample_count = 11
        data = pd.DataFrame(
            {
                "Time_s": range(0, 3601, 360),
                "Voltage_V": [3.7] * sample_count,
                "Current_A": [2.5] * sample_count,
                "Temperature_C": [25.0] * sample_count,
                "SOC_percent": [100 - index * 10 for index in range(sample_count)],
            }
        )
        result = estimate_battery_health(data, nominal_capacity_ah=2.5)
        self.assertAlmostEqual(result["estimated_capacity_ah"], 2.5, places=6)
        self.assertAlmostEqual(result["soh_percent"], 100.0, places=6)
        self.assertEqual(result["health_status"], "EXCELLENT")

    def test_database_round_trip(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_directory = Path(temporary_directory)
            csv_path = temporary_directory / "input.csv"
            db_path = temporary_directory / "battery.db"
            expected = generate_battery_data(csv_path, duration_s=60)

            inserted_count = initialize_database(csv_path, db_path)
            loaded = load_database_data(db_path)

        self.assertEqual(inserted_count, len(expected))
        pd.testing.assert_frame_equal(
            loaded,
            expected,
            check_dtype=False,
            check_exact=False,
            rtol=1e-10,
            atol=1e-10,
        )

    def test_loader_rejects_missing_columns(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            csv_path = Path(temporary_directory) / "bad.csv"
            pd.DataFrame({"Time_s": [0]}).to_csv(csv_path, index=False)
            with self.assertRaisesRegex(ValueError, "missing required columns"):
                load_battery_data(csv_path)

    def test_ml_workflow_evaluates_all_generated_classes(self):
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_directory = Path(temporary_directory)
            csv_path = temporary_directory / "battery_data.csv"
            report_dir = temporary_directory / "reports"
            generate_battery_data(csv_path)
            results = run_ml_analysis(csv_path, report_dir)
            report_text = (report_dir / "ml_model_report.txt").read_text(encoding="utf-8")
            predictions = pd.read_csv(results["result_path"])
            feature_importance_exists = (report_dir / "ml_feature_importance.csv").is_file()

        self.assertEqual(set(results["class_counts"]), {"SAFE", "WARNING", "CRITICAL"})
        self.assertEqual(len(predictions), results["testing_samples"])
        self.assertIn("WARNING", report_text)
        self.assertTrue(feature_importance_exists)


if __name__ == "__main__":
    unittest.main()
