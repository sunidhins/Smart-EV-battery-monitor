"""SQLite persistence helpers for battery telemetry."""

import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

if __package__:
    from .bms_core import DATA_FILE, REQUIRED_COLUMNS
else:
    from bms_core import DATA_FILE, REQUIRED_COLUMNS

BASE_DIR = Path(__file__).resolve().parent.parent
DATABASE_FILE = Path(__file__).resolve().parent / "battery.db"


def initialize_database(data_path=DATA_FILE, database_path=DATABASE_FILE) -> int:
    """Atomically replace stored telemetry with validated CSV records."""
    data = pd.read_csv(data_path)
    missing = [column for column in REQUIRED_COLUMNS if column not in data.columns]
    if missing:
        raise ValueError(f"Battery CSV is missing required columns: {', '.join(missing)}")
    database_path = Path(database_path)
    database_path.parent.mkdir(parents=True, exist_ok=True)
    rows = [
        tuple(float(row[column]) for column in REQUIRED_COLUMNS)
        for _, row in data.loc[:, REQUIRED_COLUMNS].iterrows()
    ]
    with closing(sqlite3.connect(database_path)) as connection:
        with connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS battery_data (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    time_s REAL NOT NULL UNIQUE,
                    voltage_v REAL NOT NULL,
                    current_a REAL NOT NULL,
                    temperature_c REAL NOT NULL,
                    soc_percent REAL NOT NULL
                )"""
            )
            connection.execute("DELETE FROM battery_data")
            connection.executemany(
                """INSERT INTO battery_data
                (time_s, voltage_v, current_a, temperature_c, soc_percent)
                VALUES (?, ?, ?, ?, ?)""",
                rows,
            )
    return len(rows)


def load_database_data(database_path=DATABASE_FILE) -> pd.DataFrame:
    """Return telemetry in canonical column order."""
    with closing(sqlite3.connect(database_path)) as connection:
        data = pd.read_sql_query(
            """SELECT time_s, voltage_v, current_a, temperature_c, soc_percent
            FROM battery_data ORDER BY time_s""",
            connection,
        )
    data.columns = list(REQUIRED_COLUMNS)
    return data


def main() -> None:
    count = initialize_database()
    data = load_database_data()
    print(f"Loaded {count} records into {DATABASE_FILE}")
    print("Sample records:")
    print(data.head().to_string(index=False))
    print("Average values:")
    print(data[list(REQUIRED_COLUMNS[1:])].mean().round(3).to_string())


if __name__ == "__main__":
    main()