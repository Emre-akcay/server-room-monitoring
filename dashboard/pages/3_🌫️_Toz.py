"""Toz (PM2.5) Analizi sayfasi - heatmap dahil."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import numpy as np
import pandas as pd
import streamlit as st
from utils import db, charts, config as C

st.set_page_config(page_title="Toz", page_icon="🌫️", layout="wide")
st.title("🌫️ Toz (PM2.5) Analizi")

df = db.load_table("dust_pm25")
th = C.THRESHOLDS["dust_pm25"]

c1, c2, c3 = st.columns(3)
c1.metric("Ortalama PM2.5", f"{df['value'].mean():.1f} ug/m3")
c2.metric("Maksimum", f"{df['value'].max():.1f} ug/m3")
c3.metric("Kritik Esik", f"{th['critical_high']:.0f} ug/m3")

# Gunluk ortalama
st.subheader("Gunluk PM2.5 Ortalamalari")
g = df.copy()
g["gun"] = g["timestamp"].dt.date
daily = g.groupby(["gun", "sensor_id"])["value"].mean().round(1).reset_index()
st.plotly_chart(charts.bar(daily, "gun", "value", color="sensor_id",
                title="Gunluk Ortalama (sensore gore)"),
                width='stretch')

# Heatmap: gun x saat
st.subheader("Yogunluk Haritasi (Gun x Saat)")
h = df.copy()
h["gun"] = h["timestamp"].dt.strftime("%d.%m")
h["saat"] = h["timestamp"].dt.hour
pivot = h.pivot_table(index="gun", columns="saat", values="value",
                      aggfunc="mean")
st.plotly_chart(
    charts.heatmap(pivot.values, [str(c) for c in pivot.columns],
                   list(pivot.index),
                   title="PM2.5 Yogunlugu (koyu = yuksek toz)"),
    width='stretch')
st.caption("Gun 4'teki bakim/filtre olayinda toz seviyesi kritik banda "
           "(>75 ug/m3) ulasir; heatmap'te koyu bolge olarak gorunur.")
