"""
app.py  -  Ana Dashboard (Genel Bakis)
=======================================
Sistem Odasi Izleme Platformu giris ekrani.

Calistirma (lokal):   streamlit run dashboard/app.py
Streamlit Cloud:      Main file path = dashboard/app.py
"""
import sys
from pathlib import Path

# utils paketini import edilebilir kil (Cloud + lokal uyumlu)
sys.path.insert(0, str(Path(__file__).resolve().parent))

import pandas as pd
import streamlit as st
import plotly.express as px

from utils import config as C
from utils import db

st.set_page_config(page_title="Sistem Odasi Izleme", page_icon="🖥️",
                   layout="wide", initial_sidebar_state="expanded")

# --- Veri yok ise kullaniciyi yonlendir ---
if not C.DB_PATH.exists():
    st.error("Veritabani bulunamadi. Once `python data/generate_data.py` "
             "calistirin.")
    st.stop()

st.title("🖥️ Sistem Odasi Izleme Platformu")
now = db.data_now()
st.caption(f"Veri referans zamani: **{now:%d.%m.%Y %H:%M}**  ·  "
           f"15 gunluk izleme penceresi")

# ==========================================================================
# KPI satiri
# ==========================================================================
all_alarms = db.load_table("alarms")
a24 = db.alarms(hours=24)
active = a24  # son 24 saat = "aktif" kabul edilir
crit24 = a24[a24["level"] == "CRITICAL"]
score = db.health_score()

k1, k2, k3, k4, k5 = st.columns(5)
k1.metric("Toplam Alarm (15 gun)", len(all_alarms))
k2.metric("Aktif Alarm (24s)", len(active))
k3.metric("Kritik Alarm (24s)", len(crit24))
k4.metric("Son 24s Olay", len(a24))
health_delta = "Saglikli" if score >= 80 else ("Dikkat" if score >= 50 else "Riskli")
k5.metric("Sistem Saglik Skoru", f"{score}/100", health_delta,
          delta_color="off")

st.divider()

# ==========================================================================
# Iki kolon: kategori dagilimi + son 24 saat zaman cizelgesi
# ==========================================================================
left, right = st.columns([1, 1.4])

with left:
    st.subheader("Alarm Kategori Dagilimi (15 gun)")
    cat = (all_alarms.groupby(["category", "level"]).size()
           .reset_index(name="adet"))
    cat_map = {"environmental": "Cevresel", "security": "Guvenlik",
               "system": "Sistem"}
    cat["category"] = cat["category"].map(cat_map)
    fig = px.bar(cat, x="category", y="adet", color="level",
                 template="plotly_dark", barmode="stack",
                 color_discrete_map={"WARNING": C.COLORS["warning"],
                                     "CRITICAL": C.COLORS["critical"]})
    fig.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10),
                      legend_title_text="", xaxis_title="")
    st.plotly_chart(fig, width='stretch')

with right:
    st.subheader("Son 24 Saat Olay Akisi")
    if a24.empty:
        st.info("Son 24 saatte alarm yok.")
    else:
        tl = a24.copy()
        tl["saat"] = tl["timestamp"].dt.floor("h")
        tl_g = tl.groupby(["saat", "level"]).size().reset_index(name="adet")
        fig2 = px.bar(tl_g, x="saat", y="adet", color="level",
                      template="plotly_dark",
                      color_discrete_map={"WARNING": C.COLORS["warning"],
                                          "CRITICAL": C.COLORS["critical"]})
        fig2.update_layout(height=340, margin=dict(l=10, r=10, t=10, b=10),
                           legend_title_text="", xaxis_title="")
        st.plotly_chart(fig2, width='stretch')

st.divider()

# ==========================================================================
# Son kritik alarmlar tablosu
# ==========================================================================
st.subheader("🚨 Son Kritik Alarmlar")
crit = db.alarms(level="CRITICAL").head(10)
if crit.empty:
    st.success("Aktif kritik alarm yok.")
else:
    show = crit[["timestamp", "category", "source", "metric", "description"]]
    show.columns = ["Zaman", "Kategori", "Kaynak", "Metrik", "Aciklama"]
    st.dataframe(show, width='stretch', hide_index=True)

with st.sidebar:
    st.markdown("### Hakkinda")
    st.caption("Galatasaray Universitesi - Bilisim Teknolojileri "
               "Tezsiz Yuksek Lisans donem projesi. Tum veriler sentetiktir.")
