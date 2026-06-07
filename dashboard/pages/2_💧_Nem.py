"""Nem Analizi sayfasi."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st
from utils import db, charts, config as C

st.set_page_config(page_title="Nem", page_icon="💧", layout="wide")
st.title("💧 Nem Analizi")

df = db.load_table("humidity")
th = C.THRESHOLDS["humidity"]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Ortalama", f"{df['value'].mean():.1f} %")
c2.metric("Maksimum", f"{df['value'].max():.1f} %")
c3.metric("Minimum", f"{df['value'].min():.1f} %")
c4.metric("Hedef Bant", f"{th['warning_low']:.0f}-{th['warning_high']:.0f} %")

st.plotly_chart(
    charts.timeseries(df, "timestamp", "value", color="sensor_id",
                      metric="humidity", title="Nem Trend Grafigi"),
    width='stretch')
st.caption("Gun 2'de HVAC bozulmasi nemi yukseltir; Gun 8'de kuru hava "
           "olayi dusuk nem uyarisi olusturur.")

st.subheader("Gunluk Ortalama Nem")
g = df.copy()
g["gun"] = g["timestamp"].dt.date
daily = g.groupby("gun")["value"].mean().reset_index()
daily["value"] = daily["value"].round(1)
st.plotly_chart(charts.bar(daily, "gun", "value",
                title="Gunluk Ortalama Nem (%)"),
                width='stretch')
