"""
config.py
-----------
Sistem odası izleme platformunun merkezi yapılandırma dosyasi.

Hem sentetik veri ureticisi (data/generate_data.py) hem de Streamlit
dashboard (dashboard/) bu dosyadaki esik (threshold) ve envanter
tanimlarini kullanir. Boylece "tek dogruluk kaynagi" (single source of
truth) saglanir: bir esigi burada degistirmek hem uretilen alarmlari hem
de dashboard'daki gosterimi ayni anda gunceller.
"""

from pathlib import Path

# --------------------------------------------------------------------------
# Dosya yollari
# --------------------------------------------------------------------------
# Bu dosya dashboard/utils/ icinde. Proje koku iki seviye yukarida.
PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "server_room.db"

# Sentetik veri parametreleri
SIM_DAYS = 15          # Kac gunluk veri uretilecek
RANDOM_SEED = 42       # Tekrarlanabilirlik icin sabit tohum

# Mesai saatleri (guvenlik alarmlari icin)
WORK_START_HOUR = 8
WORK_END_HOUR = 19
WORKDAYS = {0, 1, 2, 3, 4}  # Pazartesi=0 ... Cuma=4

# --------------------------------------------------------------------------
# Envanter: sensorler, sunucular, PDU'lar, UPS
# --------------------------------------------------------------------------
TEMP_SENSORS = ["RACK-A-TOP", "RACK-A-BOT", "RACK-B-TOP", "AMBIENT"]
HUMIDITY_SENSORS = ["RACK-A", "RACK-B", "AMBIENT"]
DUST_SENSORS = ["INTAKE", "ROOM"]
PDUS = ["PDU-1", "PDU-2"]
UPS_UNITS = ["UPS-MAIN"]
SERVERS = ["SRV-WEB-01", "SRV-DB-01", "SRV-APP-01"]
DOORS = ["DOOR-MAIN", "DOOR-CAGE"]

# Yetkili kart sahipleri (giris-cikis loglari icin)
AUTHORIZED_USERS = {
    "C-1001": "Ahmet Yilmaz",
    "C-1002": "Elif Demir",
    "C-1003": "Mehmet Kaya",
    "C-1004": "Zeynep Sahin",
    "C-1005": "Can Ozturk",
}

# --------------------------------------------------------------------------
# Olcum frekanslari (saniye)
# --------------------------------------------------------------------------
FREQUENCIES = {
    "temperature": 5 * 60,      # 5 dakika
    "humidity": 10 * 60,        # 10 dakika
    "dust_pm25": 15 * 60,       # 15 dakika
    "power": 1 * 60,            # 1 dakika
    "system_metrics": 2 * 60,   # 2 dakika
    "ups_status": 5 * 60,       # 5 dakika
    # access_logs olay bazli -> sabit frekans yok
}

# --------------------------------------------------------------------------
# Esik (threshold) tablosu
# --------------------------------------------------------------------------
# Her metrik icin: birim, normal bant, warning/critical sinirlari.
# "low/high" -> alt ve ust yonlu esikler. Bir tarafi None ise o yon kontrol
# edilmez (orn. CPU yuku icin alt sinir anlamsizdir).
#
# Mantik:
#   value <= critical_low  veya  value >= critical_high  -> CRITICAL
#   value <= warning_low   veya  value >= warning_high   -> WARNING
#   aksi halde                                            -> NORMAL
THRESHOLDS = {
    "temperature": {
        "unit": "C", "metric_label": "Sicaklik",
        "warning_low": 18.0, "warning_high": 27.0,
        "critical_low": 15.0, "critical_high": 30.0,
        "category": "environmental",
    },
    "humidity": {
        "unit": "%", "metric_label": "Nem",
        "warning_low": 35.0, "warning_high": 60.0,
        "critical_low": 30.0, "critical_high": 70.0,
        "category": "environmental",
    },
    "dust_pm25": {
        "unit": "ug/m3", "metric_label": "Toz (PM2.5)",
        "warning_low": None, "warning_high": 35.0,
        "critical_low": None, "critical_high": 75.0,
        "category": "environmental",
    },
    "power": {
        "unit": "kW", "metric_label": "Guc Tuketimi",
        # Toplam oda gucu icin makul bantlar (2 PDU toplami)
        "warning_low": None, "warning_high": 9.0,
        "critical_low": None, "critical_high": 11.0,
        "category": "environmental",
    },
    "cpu_load": {
        "unit": "%", "metric_label": "CPU Yuku",
        "warning_low": None, "warning_high": 85.0,
        "critical_low": None, "critical_high": 95.0,
        "category": "system",
    },
    "cpu_temp": {
        "unit": "C", "metric_label": "CPU Sicakligi",
        "warning_low": None, "warning_high": 75.0,
        "critical_low": None, "critical_high": 85.0,
        "category": "system",
    },
    "ram_pct": {
        "unit": "%", "metric_label": "RAM Kullanimi",
        "warning_low": None, "warning_high": 85.0,
        "critical_low": None, "critical_high": 95.0,
        "category": "system",
    },
    "disk_pct": {
        "unit": "%", "metric_label": "Disk Kullanimi",
        "warning_low": None, "warning_high": 85.0,
        "critical_low": None, "critical_high": 92.0,
        "category": "system",
    },
}

# Alarm seviyeleri ve agirlik puanlari (saglik skoru hesabinda kullanilir)
ALARM_LEVELS = ["NORMAL", "WARNING", "CRITICAL"]
LEVEL_WEIGHTS = {"WARNING": 3, "CRITICAL": 10}

# Renk paleti (dashboard genelinde tutarli kullanim icin)
COLORS = {
    "normal": "#2dd4bf",
    "warning": "#f59e0b",
    "critical": "#ef4444",
    "accent": "#6366f1",
    "muted": "#64748b",
    "bg_card": "#1e293b",
}
