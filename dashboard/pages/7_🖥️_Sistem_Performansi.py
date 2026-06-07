"""Sistem Performansi sayfasi - CPU/RAM/Disk/Ag + UPS."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st
from utils import db, charts, config as C

st.set_page_config(page_title="Sistem Performansi", page_icon="🖥️",
                   layout="wide")
st.title("🖥️ Sistem Performansi")

df = db.load_table("system_metrics")
server = st.selectbox("Sunucu", C.SERVERS)
d = df[df["server_id"] == server].sort_values("timestamp")
last = d.iloc[-1]

# --- Anlik gostergeler ---
g1, g2, g3, g4 = st.columns(4)
with g1:
    st.plotly_chart(charts.gauge(last["cpu_load"], "CPU Yuku",
                    metric="cpu_load"), width='stretch')
with g2:
    st.plotly_chart(charts.gauge(last["ram_pct"], "RAM",
                    metric="ram_pct"), width='stretch')
with g3:
    st.plotly_chart(charts.gauge(last["disk_pct"], "Disk",
                    metric="disk_pct"), width='stretch')
with g4:
    st.plotly_chart(charts.gauge(last["cpu_temp"], "CPU Sicakligi", vmax=100,
                    metric="cpu_temp", suffix="C"),
                    width='stretch')

# --- Zaman serileri ---
metric = st.radio("Metrik", ["cpu_load", "ram_pct", "disk_pct", "cpu_temp",
                             "net_mbps", "net_latency_ms"], horizontal=True)
metric_label = {"cpu_load": "CPU Yuku (%)", "ram_pct": "RAM (%)",
                "disk_pct": "Disk (%)", "cpu_temp": "CPU Sicakligi (C)",
                "net_mbps": "Ag (Mbps)", "net_latency_ms": "Gecikme (ms)"}
st.plotly_chart(
    charts.timeseries(d, "timestamp", metric,
                      metric=metric if metric in C.THRESHOLDS else None,
                      title=f"{server} - {metric_label[metric]}"),
    width='stretch')
st.caption("Gun 9: SRV-APP-01 CPU kacak proces; Gun 11: SRV-DB-01 disk "
           "kritik; Gun 13: SRV-WEB-01 bellek sizintisi.")

# --- UPS durumu ---
st.subheader("UPS Durumu")
ups = db.load_table("ups_status")
u1, u2 = st.columns(2)
with u1:
    st.plotly_chart(charts.timeseries(ups, "timestamp", "battery_pct",
                    title="UPS Aku Seviyesi (%)"), width='stretch')
with u2:
    onbat = ups[ups["status"] == "ON_BATTERY"]
    st.metric("Aku Devrede Olaylari", len(onbat))
    st.metric("Min. Aku Seviyesi", f"{ups['battery_pct'].min():.0f} %")
    st.caption("Gun 12, 03:00-03:30 sebeke kesintisinde UPS aku devreye girer.")
