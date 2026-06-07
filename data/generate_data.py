"""
generate_data.py
------------------
Sistem odasi icin gercekci sentetik zaman serisi veri ureticisi.

Uretilen veriler:
  - temperature      (5 dk)   - 4 sensor
  - humidity         (10 dk)  - 3 sensor
  - dust_pm25        (15 dk)  - 2 sensor
  - power            (1 dk)   - 2 PDU
  - system_metrics   (2 dk)   - 3 sunucu (cpu/ram/disk/fan/net)
  - ups_status       (5 dk)   - 1 UPS
  - access_logs      (olay bazli) - giris/cikis

Her veri tipi gunluk (diurnal) ritim + gurultu + onceden tanimli
ANOMALI SENARYOLARI icerir (bkz. SCENARIOS sozlugu). Tum rastgelelik
sabit tohumla (seed) uretildigi icin sonuc tekrarlanabilirdir.

Cikti: /data/*.csv  +  /data/server_room.db (SQLite)

Kullanim:
    python data/generate_data.py
"""

from __future__ import annotations
import sys
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta

import numpy as np
import pandas as pd

# utils paketini bulabilmek icin yol ekle (Colab ve lokal uyumlu)
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard"))
from utils import config as C          # noqa: E402
from utils import alarms as A          # noqa: E402

rng = np.random.default_rng(C.RANDOM_SEED)

# Simulasyon zaman penceresi: son SIM_DAYS gun (dakikaya yuvarlanmis "simdi")
END = datetime.now().replace(second=0, microsecond=0)
START = END - timedelta(days=C.SIM_DAYS)


# ==========================================================================
# Yardimcilar
# ==========================================================================
def time_grid(freq_sec: int):
    """START..END arasinda freq_sec araliklı zaman damgalari."""
    n = int((END - START).total_seconds() // freq_sec)
    return [START + timedelta(seconds=i * freq_sec) for i in range(n + 1)]


def diurnal(ts: datetime, peak_hour=15.0, amp=1.0):
    """Gun icinde peak_hour'da tepe yapan sinuzoidal bilesen [-amp, amp]."""
    h = ts.hour + ts.minute / 60.0
    return amp * np.sin((h - (peak_hour - 6)) / 24.0 * 2 * np.pi)


def in_window(ts, day_offset, h0, h1):
    """Anomali penceresi: START + day_offset gununde [h0, h1) saatleri."""
    day_start = (START + timedelta(days=day_offset)).replace(
        hour=0, minute=0, second=0, microsecond=0)
    return day_start + timedelta(hours=h0) <= ts < day_start + timedelta(hours=h1)


def ramp(ts, day_offset, h0, h1, peak):
    """h0..h1 araliginda 0->peak->0 ucgen profili (yumusak gecis)."""
    if not in_window(ts, day_offset, h0, h1):
        return 0.0
    day_start = (START + timedelta(days=day_offset)).replace(
        hour=0, minute=0, second=0, microsecond=0)
    t = (ts - (day_start + timedelta(hours=h0))).total_seconds()
    span = (h1 - h0) * 3600
    frac = t / span
    return peak * (1 - abs(2 * frac - 1))  # ucgen


# ==========================================================================
# 1) Sicaklik
# ==========================================================================
def gen_temperature():
    rows = []
    base = {"RACK-A-TOP": 24.5, "RACK-A-BOT": 21.0,
            "RACK-B-TOP": 24.0, "AMBIENT": 22.0}
    for ts in time_grid(C.FREQUENCIES["temperature"]):
        for s in C.TEMP_SENSORS:
            v = base[s] + diurnal(ts, peak_hour=15, amp=1.2)
            v += rng.normal(0, 0.3)
            # SENARYO 1: Gun 2, 13-18 arasi HVAC bozulmasi (rack sensorleri isinir)
            if s != "AMBIENT":
                v += ramp(ts, 2, 13, 18, peak=8.5)
            # SENARYO 8: Gun 14, kombine isi olayi (tum sensorler)
            v += ramp(ts, 14, 10, 16, peak=6.0)
            rows.append({"timestamp": ts, "sensor_id": s, "location": s,
                         "value": round(v, 2), "unit": "C"})
    return pd.DataFrame(rows)


# ==========================================================================
# 2) Nem
# ==========================================================================
def gen_humidity():
    rows = []
    base = {"RACK-A": 46.0, "RACK-B": 45.0, "AMBIENT": 48.0}
    for ts in time_grid(C.FREQUENCIES["humidity"]):
        for s in C.HUMIDITY_SENSORS:
            v = base[s] - diurnal(ts, peak_hour=15, amp=2.0)
            v += rng.normal(0, 0.8)
            # SENARYO 1 ile birlikte: HVAC bozulmasinda nem yukselir
            v += ramp(ts, 2, 13, 18, peak=22.0)
            # SENARYO: Gun 8, kuru hava olayi (dusuk nem uyarisi)
            v -= ramp(ts, 8, 9, 15, peak=16.0)
            v = float(np.clip(v, 10, 95))
            rows.append({"timestamp": ts, "sensor_id": s, "location": s,
                         "value": round(v, 2), "unit": "%"})
    return pd.DataFrame(rows)


# ==========================================================================
# 3) Toz (PM2.5)
# ==========================================================================
def gen_dust():
    rows = []
    base = {"INTAKE": 14.0, "ROOM": 9.0}
    for ts in time_grid(C.FREQUENCIES["dust_pm25"]):
        for s in C.DUST_SENSORS:
            v = base[s] + abs(rng.normal(0, 2.0))
            # SENARYO 2: Gun 4, bakim/filtre tikanmasi -> toz patlamasi (kritik)
            v += ramp(ts, 4, 10, 15, peak=72.0)
            # Kucuk gunluk dalgalanma (mesai trafigi)
            if 8 <= ts.hour < 19 and ts.weekday() < 5:
                v += 3.0
            rows.append({"timestamp": ts, "sensor_id": s, "location": s,
                         "value": round(max(v, 1), 2), "unit": "ug/m3"})
    return pd.DataFrame(rows)


# ==========================================================================
# 4) Guc (PDU)
# ==========================================================================
def gen_power():
    rows = []
    for ts in time_grid(C.FREQUENCIES["power"]):
        work = (8 <= ts.hour < 19) and ts.weekday() < 5
        total = 6.0 + (1.6 if work else 0.0) + diurnal(ts, 14, 0.4)
        total += rng.normal(0, 0.15)
        # SENARYO 3: Gun 6, ani guc artisi (yeni cihaz / yuk testi) - kritik
        total += ramp(ts, 6, 11, 13, peak=5.2)
        # SENARYO 6: Gun 12 sebeke kesintisi sirasinda olcum dususu
        if in_window(ts, 12, 3.0, 3.5):
            total *= 0.15  # sebeke yok, sadece sizinti olcumu
        for i, pdu in enumerate(C.PDUS):
            share = 0.52 if i == 0 else 0.48
            kw = max(total * share, 0.1)
            voltage = 230 + rng.normal(0, 1.5)
            current = kw * 1000 / voltage
            rows.append({"timestamp": ts, "pdu_id": pdu,
                         "value": round(kw, 3),
                         "voltage": round(voltage, 1),
                         "current": round(current, 2), "unit": "kW"})
    return pd.DataFrame(rows)


# ==========================================================================
# 5) Sistem metrikleri (sunucular)
# ==========================================================================
def gen_system():
    rows = []
    profile = {  # role gore taban yuk / disk baslangici
        "SRV-WEB-01": dict(cpu=35, ram=55, disk0=58),
        "SRV-DB-01":  dict(cpu=50, ram=68, disk0=62),
        "SRV-APP-01": dict(cpu=40, ram=60, disk0=55),
    }
    grid = time_grid(C.FREQUENCIES["system_metrics"])
    n = len(grid)
    for s in C.SERVERS:
        p = profile[s]
        for idx, ts in enumerate(grid):
            work = (8 <= ts.hour < 19) and ts.weekday() < 5
            cpu = p["cpu"] + (15 if work else -5) + diurnal(ts, 14, 8)
            cpu += rng.normal(0, 4)
            ram = p["ram"] + diurnal(ts, 14, 4) + rng.normal(0, 2)
            # Disk: 15 gun boyunca yavasca dolar (~+8%)
            disk = p["disk0"] + (idx / n) * 8 + rng.normal(0, 0.3)

            # SENARYO 4: Gun 9, SRV-APP-01 CPU kacak proces (kritik)
            if s == "SRV-APP-01":
                cpu += ramp(ts, 9, 14, 17, peak=60)
            # SENARYO 5: Gun 11, SRV-DB-01 disk kritik seviyeye tirmanir ve kalir
            if s == "SRV-DB-01" and ts >= (START + timedelta(days=11, hours=8)):
                disk += 32  # ~94% ve uzeri
            # SENARYO 7: Gun 13, SRV-WEB-01 bellek sizintisi (kritik)
            if s == "SRV-WEB-01":
                ram += ramp(ts, 13, 9, 14, peak=40)

            cpu = float(np.clip(cpu, 1, 100))
            ram = float(np.clip(ram, 1, 100))
            disk = float(np.clip(disk, 1, 100))
            cpu_temp = 38 + cpu * 0.45 + rng.normal(0, 1.5)
            fan = 2000 + (cpu_temp - 40) * 90 + rng.normal(0, 80)
            net = max(0, 120 + (300 if work else 0) + rng.normal(0, 40))
            lat = max(0.2, 1.2 + (cpu - 50) * 0.02 + rng.normal(0, 0.3))
            rows.append({
                "timestamp": ts, "server_id": s,
                "cpu_load": round(cpu, 1), "cpu_temp": round(cpu_temp, 1),
                "ram_pct": round(ram, 1), "disk_pct": round(disk, 1),
                "fan_rpm": int(max(fan, 800)), "net_mbps": round(net, 1),
                "net_latency_ms": round(lat, 2),
            })
    return pd.DataFrame(rows)


# ==========================================================================
# 6) UPS
# ==========================================================================
def gen_ups():
    rows = []
    for ts in time_grid(C.FREQUENCIES["ups_status"]):
        status, battery = "ONLINE", 100.0
        load = 45 + diurnal(ts, 14, 5) + rng.normal(0, 1.5)
        # SENARYO 6: Gun 12, 03:00-03:30 sebeke kesintisi -> aku devrede
        if in_window(ts, 12, 3.0, 3.5):
            status = "ON_BATTERY"
            mins = (ts - (START + timedelta(days=12, hours=3))).total_seconds() / 60
            battery = max(80, 100 - mins * 0.6)
        elif in_window(ts, 12, 3.5, 6.0):
            status = "CHARGING"
            mins = (ts - (START + timedelta(days=12, hours=3.5))).total_seconds() / 60
            battery = min(100, 82 + mins * 0.12)
        rows.append({"timestamp": ts, "ups_id": C.UPS_UNITS[0],
                     "status": status, "battery_pct": round(battery, 1),
                     "load_pct": round(float(np.clip(load, 0, 100)), 1)})
    return pd.DataFrame(rows)


# ==========================================================================
# 7) Giris-Cikis loglari (olay bazli)
# ==========================================================================
def gen_access():
    rows = []
    eid = 0
    users = list(C.AUTHORIZED_USERS.items())
    for d in range(C.SIM_DAYS):
        day = (START + timedelta(days=d)).replace(hour=0, minute=0,
                                                  second=0, microsecond=0)
        weekday = day.weekday() < 5
        # Normal mesai trafigi: hafta ici daha yogun
        n_users = rng.integers(3, 6) if weekday else rng.integers(0, 2)
        chosen = rng.choice(len(users), size=min(n_users, len(users)),
                            replace=False)
        for ui in chosen:
            cid, name = users[ui]
            t_in = day + timedelta(hours=int(rng.integers(7, 10)),
                                   minutes=int(rng.integers(0, 60)))
            t_out = t_in + timedelta(hours=int(rng.integers(7, 10)))
            for ts, direction in [(t_in, "IN"), (t_out, "OUT")]:
                denied = rng.random() < 0.05  # nadiren basarisiz okuma
                eid += 1
                rows.append(_acc(eid, ts, cid, name,
                                 "DENIED" if denied else "GRANTED",
                                 direction, True))

        # SENARYO 9: Gun 7, ~02:30 yetkisiz brute-force girisimi
        if d == 7:
            base = day + timedelta(hours=2, minutes=28)
            for k in range(6):
                eid += 1
                rows.append(_acc(eid, base + timedelta(minutes=k), "C-9999",
                                 "BILINMEYEN KART", "DENIED", "IN", False))
        # SENARYO: Gun 10, mesai disi basarisiz erisim kumesi
        if d == 10:
            base = day + timedelta(hours=21, minutes=10)
            for k in range(3):
                eid += 1
                rows.append(_acc(eid, base + timedelta(minutes=2 * k), "C-1003",
                                 "Mehmet Kaya", "DENIED", "IN", True))

    df = pd.DataFrame(rows).sort_values("timestamp").reset_index(drop=True)
    return df


def _acc(eid, ts, cid, name, result, direction, authorized):
    aft = (ts.weekday() not in C.WORKDAYS) or not (
        C.WORK_START_HOUR <= ts.hour < C.WORK_END_HOUR)
    return {"event_id": eid, "timestamp": ts, "card_id": cid,
            "user_name": name, "door_id": rng.choice(C.DOORS),
            "direction": direction, "result": result,
            "is_authorized": bool(authorized), "is_after_hours": bool(aft)}


# ==========================================================================
# Alarm uretimi (tum kaynaklar birlestirilir)
# ==========================================================================
def build_alarms(temp, hum, dust, power, system, access):
    al = []
    al += A.threshold_alarms(temp.to_dict("records"), "temperature",
                             source_col="sensor_id")
    al += A.threshold_alarms(hum.to_dict("records"), "humidity",
                             source_col="sensor_id")
    al += A.threshold_alarms(dust.to_dict("records"), "dust_pm25",
                             source_col="sensor_id")
    # Guc: PDU'lari toplayip tek oda gucu olarak degerlendir
    ptot = (power.groupby("timestamp")["value"].sum().reset_index())
    al += A.threshold_alarms(ptot.to_dict("records"), "power")
    # Sistem metrikleri: her metrik ayri degerlendirilir
    for metric in ["cpu_load", "cpu_temp", "ram_pct", "disk_pct"]:
        recs = system[["timestamp", "server_id", metric]].rename(
            columns={metric: "value"}).to_dict("records")
        al += A.threshold_alarms(recs, metric, source_col="server_id")
    # Guvenlik
    al += A.access_alarms(access.to_dict("records"))

    df = pd.DataFrame(al).sort_values("timestamp").reset_index(drop=True)
    df.insert(0, "alarm_id", range(1, len(df) + 1))
    return df


# ==========================================================================
# Kalici hale getirme (CSV + SQLite)
# ==========================================================================
def to_sqlite(tables: dict):
    C.DATA_DIR.mkdir(parents=True, exist_ok=True)
    if C.DB_PATH.exists():
        C.DB_PATH.unlink()
    conn = sqlite3.connect(C.DB_PATH)
    cur = conn.cursor()
    # Esik konfigurasyonunu da tabloya yaz (denetlenebilirlik icin)
    th = [{"metric": k, **{kk: v for kk, v in val.items()}}
          for k, val in C.THRESHOLDS.items()]
    pd.DataFrame(th).to_sql("thresholds", conn, index=False,
                            if_exists="replace")
    for name, df in tables.items():
        d = df.copy()
        if "timestamp" in d.columns:
            d["timestamp"] = pd.to_datetime(d["timestamp"]).astype(str)
        d.to_sql(name, conn, index=False, if_exists="replace")
        d.to_csv(C.DATA_DIR / f"{name}.csv", index=False)
    # Performans icin zaman damgasi indexleri
    for name in tables:
        try:
            cur.execute(f"CREATE INDEX IF NOT EXISTS idx_{name}_ts "
                        f"ON {name}(timestamp)")
        except sqlite3.OperationalError:
            pass
    conn.commit()
    conn.close()


def main():
    print(f"Veri penceresi: {START} -> {END} ({C.SIM_DAYS} gun)")
    temp = gen_temperature();    print(f"  temperature   : {len(temp):>7} satir")
    hum = gen_humidity();        print(f"  humidity      : {len(hum):>7} satir")
    dust = gen_dust();           print(f"  dust_pm25     : {len(dust):>7} satir")
    power = gen_power();         print(f"  power         : {len(power):>7} satir")
    system = gen_system();       print(f"  system_metrics: {len(system):>7} satir")
    ups = gen_ups();             print(f"  ups_status    : {len(ups):>7} satir")
    access = gen_access();       print(f"  access_logs   : {len(access):>7} satir")
    alarms = build_alarms(temp, hum, dust, power, system, access)
    print(f"  alarms        : {len(alarms):>7} satir")
    print("  Alarm dagilimi:",
          alarms.groupby(["category", "level"]).size().to_dict())

    to_sqlite({
        "temperature": temp, "humidity": hum, "dust_pm25": dust,
        "power": power, "system_metrics": system, "ups_status": ups,
        "access_logs": access, "alarms": alarms,
    })
    print(f"\nTamamlandi -> {C.DB_PATH}")
    print(f"CSV dosyalari -> {C.DATA_DIR}")


if __name__ == "__main__":
    main()
