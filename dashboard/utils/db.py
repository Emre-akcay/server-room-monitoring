"""
db.py
------
Veritabani erisim katmani. Streamlit onbellekleme (st.cache_data) ile
SQLite sorgularini hizlandirir. Tum dashboard sayfalari verilere bu
modul uzerinden erisir.
"""
from __future__ import annotations
import sqlite3
import pandas as pd
import streamlit as st

from utils import config as C


@st.cache_resource
def _conn():
    # check_same_thread=False -> Streamlit'in thread modeliyle uyumlu
    return sqlite3.connect(str(C.DB_PATH), check_same_thread=False)


@st.cache_data(ttl=300)
def query(sql: str, params: tuple = ()) -> pd.DataFrame:
    df = pd.read_sql(sql, _conn(), params=params)
    if "timestamp" in df.columns:
        df["timestamp"] = pd.to_datetime(df["timestamp"])
    return df


@st.cache_data(ttl=300)
def load_table(name: str) -> pd.DataFrame:
    return query(f"SELECT * FROM {name}")


@st.cache_data(ttl=300)
def data_now() -> pd.Timestamp:
    """Verideki en son zaman damgasi -> dashboard icin 'simdi' referansi."""
    df = query("SELECT MAX(timestamp) AS t FROM power")
    return pd.to_datetime(df["t"].iloc[0])


def since(hours: int) -> str:
    """data_now()'dan geriye 'hours' saatlik ISO zaman damgasi (filtre icin)."""
    return (data_now() - pd.Timedelta(hours=hours)).strftime("%Y-%m-%d %H:%M:%S")


@st.cache_data(ttl=300)
def alarms(category: str | None = None, level: str | None = None,
           hours: int | None = None) -> pd.DataFrame:
    sql = "SELECT * FROM alarms WHERE 1=1"
    params = []
    if category:
        sql += " AND category = ?"; params.append(category)
    if level:
        sql += " AND level = ?"; params.append(level)
    if hours:
        sql += " AND timestamp >= ?"; params.append(since(hours))
    sql += " ORDER BY timestamp DESC"
    return query(sql, tuple(params))


def health_score() -> int:
    """
    Sistem saglik skoru (0-100). Son 24 saatteki aktif alarmlarin
    agirlikli toplamina gore 100'den dusulur.
    """
    a = alarms(hours=24)
    if a.empty:
        return 100
    penalty = sum(C.LEVEL_WEIGHTS.get(lv, 0) for lv in a["level"])
    return int(max(0, 100 - penalty))
