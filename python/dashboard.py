"""Interactive Streamlit dashboard for the Smart EV BMS simulation."""

import streamlit as st

from bms_core import DATA_FILE, MAX_TEMPERATURE_C, MIN_SOC_PERCENT, MIN_VOLTAGE_V, REPORT_DIR, estimate_battery_health
from database import DATABASE_FILE, initialize_database, load_database_data

st.set_page_config(page_title="Smart EV Battery Monitor", page_icon="🔋", layout="wide")


@st.cache_data(ttl=30)
def load_telemetry(database_path: str):
    return load_database_data(database_path)


st.title("🔋 Smart EV battery monitor")
st.caption("Simulation dashboard · Python · SQLite · Streamlit")

if not DATA_FILE.exists():
    st.error("Battery telemetry was not found. Run the data-generation step described in README.md.")
    st.stop()

with st.sidebar:
    st.header("Data controls")
    st.caption(f"Source: {DATA_FILE.name}")
    if st.button("Refresh database from CSV", icon=":material/refresh:"):
        initialize_database()
        load_telemetry.clear()
        st.success("Database refreshed.")

if not DATABASE_FILE.exists():
    initialize_database()

try:
    data = load_telemetry(str(DATABASE_FILE))
except Exception as error:
    st.warning(f"Could not read the telemetry database ({error}). Rebuilding it from the CSV.")
    initialize_database()
    load_telemetry.clear()
    data = load_telemetry(str(DATABASE_FILE))

if data.empty:
    st.error("The battery database contains no telemetry. Refresh it from the CSV.")
    st.stop()

with st.sidebar:
    selected_range = st.slider(
        "Time range (seconds)",
        min_value=int(data["Time_s"].min()),
        max_value=int(data["Time_s"].max()),
        value=(int(data["Time_s"].min()), int(data["Time_s"].max())),
    )

view = data[data["Time_s"].between(*selected_range)].copy()
latest = view.iloc[-1]
if latest["Temperature_C"] > MAX_TEMPERATURE_C or latest["Voltage_V"] < MIN_VOLTAGE_V or latest["Voltage_V"] > 4.2:
    status = "CRITICAL"
elif latest["SOC_percent"] < MIN_SOC_PERCENT:
    status = "WARNING"
else:
    status = "SAFE"

st.subheader("Latest sample in selected range")
with st.container(horizontal=True):
    st.metric("Voltage", f"{latest['Voltage_V']:.2f} V", border=True)
    st.metric("Current", f"{latest['Current_A']:.2f} A", border=True)
    st.metric("Temperature", f"{latest['Temperature_C']:.1f} °C", border=True)
    st.metric("State of charge", f"{latest['SOC_percent']:.1f}%", border=True)
    st.metric("Battery status", status, border=True)

st.progress(int(max(0, min(100, latest["SOC_percent"]))), text="State of charge")

st.subheader("Telemetry trends")
voltage_col, soc_col = st.columns(2)
with voltage_col:
    with st.container(border=True):
        st.markdown("**Voltage**")
        st.line_chart(view, x="Time_s", y="Voltage_V", y_label="Voltage (V)")
with soc_col:
    with st.container(border=True):
        st.markdown("**State of charge**")
        st.line_chart(view, x="Time_s", y="SOC_percent", y_label="SOC (%)")

temperature_col, current_col = st.columns(2)
with temperature_col:
    with st.container(border=True):
        st.markdown("**Temperature**")
        st.line_chart(view, x="Time_s", y="Temperature_C", y_label="Temperature (°C)")
with current_col:
    with st.container(border=True):
        st.markdown("**Current**")
        st.line_chart(view, x="Time_s", y="Current_A", y_label="Current (A)")

st.subheader("Safety diagnostics")
overheating = int((view["Temperature_C"] > MAX_TEMPERATURE_C).sum())
low_voltage = int((view["Voltage_V"] < MIN_VOLTAGE_V).sum())
over_voltage = int((view["Voltage_V"] > 4.2).sum())
low_soc = int((view["SOC_percent"] < MIN_SOC_PERCENT).sum())
with st.container(horizontal=True):
    st.metric("Over-temperature samples", overheating, border=True)
    st.metric("Low-voltage samples", low_voltage, border=True)
    st.metric("Over-voltage samples", over_voltage, border=True)
    st.metric("Low-SOC samples", low_soc, border=True)

health = estimate_battery_health(data)
st.subheader("Battery health estimate")
if health["soh_percent"] is None:
    st.info("Not enough discharge to estimate capacity.")
else:
    st.metric("Estimated state of health", f"{health['soh_percent']:.1f}%", health["health_status"])
    st.progress(int(health["soh_percent"]), text=f"Estimated capacity: {health['estimated_capacity_ah']:.2f} Ah")
st.caption("Educational simulation estimate only; not suitable for real vehicle safety decisions.")

fault_rows = view[
    (view["Temperature_C"] > MAX_TEMPERATURE_C)
    | (view["Voltage_V"] < MIN_VOLTAGE_V)
    | (view["Voltage_V"] > 4.2)
    | (view["SOC_percent"] < MIN_SOC_PERCENT)
]
with st.expander("Detected samples and raw telemetry"):
    if fault_rows.empty:
        st.success("No threshold violations in this time range.")
    else:
        st.dataframe(fault_rows, hide_index=True)
    st.download_button(
        "Download selected telemetry as CSV",
        data=view.to_csv(index=False).encode("utf-8"),
        file_name="battery_telemetry.csv",
        mime="text/csv",
        icon=":material/download:",
    )

if (REPORT_DIR / "ml_model_report.txt").exists():
    with st.expander("Machine-learning demonstration results"):
        st.caption("The model learns labels generated from the same safety thresholds; this is not predictive validation for real batteries.")
        st.code((REPORT_DIR / "ml_model_report.txt").read_text(encoding="utf-8"))

st.divider()
st.caption("Demo project using simulated telemetry and illustrative safety thresholds.")