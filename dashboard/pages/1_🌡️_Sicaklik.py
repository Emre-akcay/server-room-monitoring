"""Sicaklik Analizi sayfasi."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import streamlit as st
from utils import db, charts, config as C

st.set_page_config(page_title="Sicaklik", page_icon="🌡️", layout="wide")
st.title("🌡️ Sicaklik Analizi")

df = db.load_table("temperature")
th = C.THRESHOLDS["temperature"]

sensors = st.multiselect("Sensorler", C.TEMP_SENSORS, default=C.TEMP_SENSORS)
d = df[df["sensor_id"].isin(sensors)]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Ortalama", f"{d['value'].mean():.1f} C")
c2.metric("Maksimum", f"{d['value'].max():.1f} C")
c3.metric("Minimum", f"{d['value'].min():.1f} C")
c4.metric("Kritik Esik", f"{th['critical_high']:.0f} C")

st.plotly_chart(
    charts.timeseries(d, "timestamp", "value", color="sensor_id",
                      metric="temperature",
                      title="Sicaklik Zaman Serisi (esik bantlari ile)"),
    width='stretch')

st.caption("Kirmizi bant = kritik bolge, sari bant = uyari bolgesi. "
           "Gun 2'deki HVAC bozulmasi ve Gun 14'teki isi olayi rack "
           "sensorlerinde kritik seviyeyi tetikler.")

# Sensor bazli istatistik
st.subheader("Sensor Bazli Ozet")
agg = (d.groupby("sensor_id")["value"]
       .agg(Ortalama="mean", Maksimum="max", Minimum="min", StdSapma="std")
       .round(2).reset_index().rename(columns={"sensor_id": "Sensor"}))
st.dataframe(agg, width='stretch', hide_index=True)
