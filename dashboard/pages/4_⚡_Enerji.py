"""Enerji Analizi sayfasi."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st
from utils import db, charts, config as C

st.set_page_config(page_title="Enerji", page_icon="⚡", layout="wide")
st.title("⚡ Enerji Analizi")

df = db.load_table("power")
# Oda toplam gucu (PDU'lari topla)
total = df.groupby("timestamp")["value"].sum().reset_index()

# Saatlik / gunluk enerji (kWh ~= ortalama kW * saat)
total["saat"] = total["timestamp"].dt.floor("h")
total["gun"] = total["timestamp"].dt.date
hourly = total.groupby("saat")["value"].mean().reset_index()
daily_kwh = total.groupby("gun")["value"].mean().mul(24).round(1).reset_index()

c1, c2, c3 = st.columns(3)
c1.metric("Anlik Pik Guc", f"{total['value'].max():.1f} kW")
c2.metric("Ortalama Guc", f"{total['value'].mean():.1f} kW")
c3.metric("Gunluk Ort. Enerji", f"{daily_kwh['value'].mean():.0f} kWh")

st.plotly_chart(
    charts.timeseries(hourly, "saat", "value", metric="power", area=True,
                      title="Saatlik Ortalama Guc Tuketimi (kW)"),
    width='stretch')
st.caption("Gun 6'daki ani guc artisi (yeni cihaz/yuk testi) kritik esigi "
           "asar. Gun 12'de kisa sebeke kesintisi gorulur.")

st.subheader("Gunluk Enerji Tuketimi (kWh)")
st.plotly_chart(charts.bar(daily_kwh, "gun", "value",
                title="Gunluk Enerji (kWh)"), width='stretch')

# Pik kullanim saatleri
st.subheader("Pik Kullanim Saatleri")
peak = total.copy()
peak["h"] = peak["timestamp"].dt.hour
prof = peak.groupby("h")["value"].mean().round(2).reset_index()
prof.columns = ["Saat", "Ortalama kW"]
st.plotly_chart(charts.bar(prof, "Saat", "Ortalama kW",
                title="Saat Bazli Ortalama Guc Profili"),
                width='stretch')
