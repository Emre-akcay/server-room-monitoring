"""Giris-Cikis Analizi sayfasi."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pandas as pd
import streamlit as st
from utils import db, charts, config as C

st.set_page_config(page_title="Erisim", page_icon="🚪", layout="wide")
st.title("🚪 Giris-Cikis Analizi")

df = db.load_table("access_logs")
df["is_after_hours"] = df["is_after_hours"].astype(bool)
df["is_authorized"] = df["is_authorized"].astype(bool)

failed = df[df["result"] == "DENIED"]
after = df[df["is_after_hours"]]

c1, c2, c3, c4 = st.columns(4)
c1.metric("Toplam Olay", len(df))
c2.metric("Basarisiz Okuma", len(failed))
c3.metric("Mesai Disi Erisim", len(after))
c4.metric("Yetkisiz Deneme", int((~df["is_authorized"]).sum()))

# Gunluk giris sayisi
st.subheader("Gunluk Giris Sayisi")
g = df.copy()
g["gun"] = g["timestamp"].dt.date
daily = g[g["direction"] == "IN"].groupby("gun").size().reset_index(name="giris")
st.plotly_chart(charts.bar(daily, "gun", "giris",
                title="Gunluk Giris Adedi"), width='stretch')

# Saat bazli yogunluk
st.subheader("Saat Bazli Yogunluk")
g["saat"] = g["timestamp"].dt.hour
byhour = g.groupby("saat").size().reset_index(name="olay")
st.plotly_chart(charts.bar(byhour, "saat", "olay",
                title="Saat Bazli Erisim Yogunlugu"),
                width='stretch')

# Basarisiz / mesai disi tablo
st.subheader("Basarisiz ve Mesai Disi Olaylar")
flag = df[(df["result"] == "DENIED") | (df["is_after_hours"])].copy()
flag = flag.sort_values("timestamp", ascending=False)
show = flag[["timestamp", "user_name", "card_id", "door_id", "direction",
             "result", "is_after_hours", "is_authorized"]]
show.columns = ["Zaman", "Kullanici", "Kart", "Kapi", "Yon", "Sonuc",
                "MesaiDisi", "Yetkili"]
st.dataframe(show, width='stretch', hide_index=True)
st.caption("Gun 7 gece ~02:30'da yetkisiz kart (C-9999) ile brute-force "
           "denemesi; Gun 10 aksami mesai disi basarisiz erisim kumesi.")
