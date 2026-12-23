"""Train a demonstration model on threshold-labeled simulated telemetry."""

from pathlib import Path

import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, classification_report

if __package__:
    from .bms_core import DATA_FILE, REPORT_DIR, classify_battery, load_battery_data
else:
    from bms_core import DATA_FILE, REPORT_DIR, classify_battery, load_battery_data

FEATURES = ["Voltage_V", "Current_A", "Temperature_C", "SOC_percent"]


def run_ml_analysis(data_path=DATA_FILE, report_dir=REPORT_DIR) -> dict[str, object]:
    report_dir = Path(report_dir)
    data = classify_battery(load_battery_data(data_path))
    X = data[FEATURES]
    y = data["Battery_Status"]
    class_counts = y.value_counts()
    if len(class_counts) < 2 or (class_counts < 2).any():
        raise ValueError(
            "The dataset must contain at least two samples for each of at least two status classes. "
            "Run generate_data.py to create the demonstration dataset."
        )

    test_indices = []
    for _, class_samples in y.groupby(y):
        test_count = min(len(class_samples) - 1, max(1, round(len(class_samples) * 0.25)))
        test_indices.extend(class_samples.sample(n=test_count, random_state=42).index)
    train_indices = y.index.difference(test_indices)
    X_train, X_test = X.loc[train_indices], X.loc[test_indices]
    y_train, y_test = y.loc[train_indices], y.loc[test_indices]
    model = RandomForestClassifier(n_estimators=200, random_state=42, class_weight="balanced")
    model.fit(X_train, y_train)
    predictions = model.predict(X_test)
    accuracy = float(accuracy_score(y_test, predictions))

    report_dir.mkdir(parents=True, exist_ok=True)
    result_path = report_dir / "ml_prediction_results.csv"
    pd.DataFrame(
        {
            "Time_s": data.loc[X_test.index, "Time_s"].to_numpy(),
            "Actual": y_test.to_numpy(),
            "Predicted": predictions,
        }
    ).to_csv(result_path, index=False)

    importance = pd.DataFrame({"Feature": FEATURES, "Importance": model.feature_importances_})
    importance = importance.sort_values("Importance", ascending=False)
    importance.to_csv(report_dir / "ml_feature_importance.csv", index=False)

    report = classification_report(
        y_test,
        predictions,
        labels=["SAFE", "WARNING", "CRITICAL"],
        zero_division=0,
    )
    (report_dir / "ml_model_report.txt").write_text(
        "SIMULATED BATTERY STATUS CLASSIFIER\n"
        f"Accuracy: {accuracy:.4f}\n\n{report}\n"
        "Educational result only: target statuses are generated from the same safety thresholds.\n",
        encoding="utf-8",
    )
    return {
        "accuracy": accuracy,
        "training_samples": len(X_train),
        "testing_samples": len(X_test),
        "class_counts": class_counts.to_dict(),
        "feature_importance": importance,
        "report": report,
        "result_path": result_path,
        "model": model,
    }


def main() -> None:
    results = run_ml_analysis()
    print("\n========== ML MODEL RESULTS ==========")
    print(f"Accuracy: {results['accuracy']:.2%}")
    print(f"Class counts: {results['class_counts']}")
    print(results["report"])
    print("Feature importance:")
    print(results["feature_importance"].to_string(index=False))
    print(f"Predictions saved to {results['result_path']}")
    print(f"Report saved to {REPORT_DIR / 'ml_model_report.txt'}")


if __name__ == "__main__":
    main()