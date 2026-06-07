"""
alarms.py
-----------
Alarm yonetim motoru.

Iki tur alarm uretir:

1) Esik tabanli (threshold-based) alarmlar
   Sicaklik, nem, toz, guc ve sistem metriklerinin olcum degerlerini
   config.THRESHOLDS ile karsilastirir. Surekli alarm spam'ini onlemek
   icin "durum degisimi" (state-change) mantigi kullanir: alarm yalnizca
   seviye degistiginde (orn. NORMAL -> WARNING) bir kayit acar.

2) Kural tabanli (rule-based) guvenlik alarmlari
   Giris-cikis loglarindan; mesai disi erisim, basarisiz kart okutma,
   yetkisiz deneme ve kisa surede cok sayida deneme (brute-force)
   durumlarini tespit eder.

Cikti tek tip bir "alarm sozlugu" listesidir; bu liste dogrudan SQLite
'alarms' tablosuna yazilabilir.
"""

from __future__ import annotations
from datetime import timedelta

try:
    from .config import THRESHOLDS, WORK_START_HOUR, WORK_END_HOUR, WORKDAYS
except ImportError:  # Colab / dogrudan calistirma icin
    from config import THRESHOLDS, WORK_START_HOUR, WORK_END_HOUR, WORKDAYS


# --------------------------------------------------------------------------
# 1) Esik degerlendirmesi
# --------------------------------------------------------------------------
def evaluate_level(metric: str, value: float) -> str:
    """Bir metrik degerini esikleriyle karsilastirip seviye dondurur."""
    th = THRESHOLDS.get(metric)
    if th is None:
        return "NORMAL"

    cl, ch = th["critical_low"], th["critical_high"]
    wl, wh = th["warning_low"], th["warning_high"]

    if (ch is not None and value >= ch) or (cl is not None and value <= cl):
        return "CRITICAL"
    if (wh is not None and value >= wh) or (wl is not None and value <= wl):
        return "WARNING"
    return "NORMAL"


def _describe(metric: str, value: float, level: str, source: str) -> str:
    th = THRESHOLDS[metric]
    label, unit = th["metric_label"], th["unit"]
    direction = ""
    # Hangi yonu astigini aciklamaya ekle
    if level != "NORMAL":
        if th["warning_high"] is not None and value >= th["warning_high"]:
            direction = "yuksek"
        elif th["warning_low"] is not None and value <= th["warning_low"]:
            direction = "dusuk"
    tr_level = {"WARNING": "Uyari", "CRITICAL": "Kritik"}[level]
    return f"{tr_level}: {source} {label} {direction} ({value:.1f} {unit})".strip()


def threshold_alarms(records, metric: str, time_col="timestamp",
                     value_col="value", source_col=None):
    """
    Olcum kayitlarindan esik tabanli alarmlar uretir (state-change mantigi).

    records : iterable[dict]  -> en az {time_col, value_col} iceren kayitlar
    source_col : kaynak (sensor/sunucu) adini iceren alan; None ise "GENEL"
    """
    alarms = []
    last_level = {}  # kaynak -> son seviye
    for r in records:
        src = r.get(source_col, "GENEL") if source_col else "GENEL"
        value = r[value_col]
        level = evaluate_level(metric, value)
        prev = last_level.get(src, "NORMAL")
        # Yalnizca seviye yukseldiginde (NORMAL->W, W->C, NORMAL->C) alarm ac
        if level != "NORMAL" and level != prev:
            alarms.append({
                "timestamp": r[time_col],
                "category": THRESHOLDS[metric]["category"],
                "level": level,
                "source": src,
                "metric": metric,
                "value": round(float(value), 2),
                "threshold": THRESHOLDS[metric].get(
                    "critical_high" if level == "CRITICAL" else "warning_high"),
                "description": _describe(metric, value, level, src),
            })
        last_level[src] = level
    return alarms


# --------------------------------------------------------------------------
# 2) Guvenlik (giris-cikis) alarmlari
# --------------------------------------------------------------------------
def _is_after_hours(ts) -> bool:
    return (ts.weekday() not in WORKDAYS) or not (
        WORK_START_HOUR <= ts.hour < WORK_END_HOUR)


def access_alarms(events, brute_window_min=5, brute_count=4):
    """
    Giris-cikis olaylarindan guvenlik alarmlari uretir.

    events : kronolojik sirali iterable[dict] -> en az
             {timestamp, result, direction, user_name, door_id, is_authorized}

    Tespit edilen durumlar:
      * Mesai disi erisim (basarili ama is saatleri disinda)
      * Basarisiz kart okutma (result == 'DENIED')
      * Yetkisiz erisim denemesi (is_authorized == False)
      * Brute-force: brute_window_min dakika icinde brute_count'tan fazla
        basarisiz deneme
    """
    alarms = []
    recent_fail = []  # (timestamp) son basarisiz denemeler

    for e in events:
        ts = e["timestamp"]
        failed = e["result"] == "DENIED"
        unauth = not e.get("is_authorized", True)
        user = e.get("user_name", "BILINMEYEN")
        door = e.get("door_id", "?")

        if failed:
            level = "WARNING"
            desc = f"Uyari: Basarisiz kart okutma ({user} @ {door})"
            if unauth:
                level = "CRITICAL"
                desc = f"Kritik: Yetkisiz erisim denemesi ({user} @ {door})"
            alarms.append(_sec_alarm(ts, level, door, "access_failed",
                                     desc, user))
            # brute-force penceresi
            recent_fail = [t for t in recent_fail
                           if ts - t <= timedelta(minutes=brute_window_min)]
            recent_fail.append(ts)
            if len(recent_fail) >= brute_count:
                alarms.append(_sec_alarm(
                    ts, "CRITICAL", door, "brute_force",
                    f"Kritik: Kisa surede {len(recent_fail)} basarisiz deneme "
                    f"({door})", user))
                recent_fail = []  # tetiklendikten sonra sifirla
        else:
            # Basarili ama mesai disi giris
            if _is_after_hours(ts) and e.get("direction") == "IN":
                alarms.append(_sec_alarm(
                    ts, "WARNING", door, "after_hours",
                    f"Uyari: Mesai disi giris ({user} @ {door})", user))

    return alarms


def _sec_alarm(ts, level, source, metric, desc, user):
    return {
        "timestamp": ts, "category": "security", "level": level,
        "source": source, "metric": metric, "value": None,
        "threshold": None, "description": desc, "extra": user,
    }
