"""Alarm Merkezi sayfasi - filtreleme, istatistik, tum alarmlar."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st
import plotly.express as px
from utils import db, config as C

st.set_page_config(page_title="Alarm Merkezi", page_icon="🚨", layout="wide")
st.title("🚨 Alarm Merkezi")

df = db.load_table("alarms")

# --- Filtreler ---
f1, f2, f3 = st.columns(3)
cat_map = {"environmental": "Cevresel", "security": "Guvenlik",
           "system": "Sistem"}
with f1:
    cats = st.multiselect("Kategori", list(cat_map.keys()),
                          default=list(cat_map.keys()),
                          format_func=lambda x: cat_map[x])
with f2:
    levels = st.multiselect("Seviye", ["WARNING", "CRITICAL"],
                            default=["WARNING", "CRITICAL"])
with f3:
    window = st.selectbox("Zaman Penceresi",
                          ["Tum 15 gun", "Son 24 saat", "Son 72 saat"])

d = df[df["category"].isin(cats) & df["level"].isin(levels)]
if window == "Son 24 saat":
    d = d[d["timestamp"] >= db.since(24)]
elif window == "Son 72 saat":
    d = d[d["timestamp"] >= db.since(72)]

# --- Istatistik kartlari ---
c1, c2, c3 = st.columns(3)
c1.metric("Filtrelenmis Alarm", len(d))
c2.metric("Kritik", int((d["level"] == "CRITICAL").sum()))
c3.metric("Uyari", int((d["level"] == "WARNING").sum()))

# --- Istatistik grafikleri ---
g1, g2 = st.columns(2)
with g1:
    by_cat = d.copy()
    by_cat["category"] = by_cat["category"].map(cat_map)
    cc = by_cat.groupby(["category", "level"]).size().reset_index(name="adet")
    fig = px.bar(cc, x="category", y="adet", color="level", barmode="group",
                 template="plotly_dark",
                 color_discrete_map={"WARNING": C.COLORS["warning"],
                                     "CRITICAL": C.COLORS["critical"]})
    fig.update_layout(height=320, title="Kategori x Seviye",
                      margin=dict(l=10, r=10, t=40, b=10), xaxis_title="")
    st.plotly_chart(fig, width='stretch')
with g2:
    top = d.groupby("metric").size().reset_index(name="adet") \
           .sort_values("adet", ascending=True)
    fig2 = px.bar(top, x="adet", y="metric", orientation="h",
                  template="plotly_dark")
    fig2.update_layout(height=320, title="Metrik Bazli Alarm Sayisi",
                       margin=dict(l=10, r=10, t=40, b=10), yaxis_title="")
    st.plotly_chart(fig2, width='stretch')

# --- Tam liste ---
st.subheader("Alarm Listesi")
show = d.sort_values("timestamp", ascending=False)[
    ["timestamp", "category", "level", "source", "metric", "value",
     "threshold", "description"]].copy()
show["category"] = show["category"].map(cat_map)
show.columns = ["Zaman", "Kategori", "Seviye", "Kaynak", "Metrik",
                "Deger", "Esik", "Aciklama"]
st.dataframe(show, width='stretch', hide_index=True, height=420)

st.download_button("Filtrelenmis alarmlari CSV indir",
                   show.to_csv(index=False).encode("utf-8"),
                   "alarmlar.csv", "text/csv")
