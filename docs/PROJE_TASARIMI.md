# Sistem Odası İzleme Platformu — Proje Tasarım Dokümanı

**Galatasaray Üniversitesi · Bilişim Teknolojileri Tezsiz Yüksek Lisans · Dönem Projesi**

Bu doküman, kurumsal bir sunucu odasının çevresel, enerji, güvenlik ve sistem
durumunu izleyen; eşik tabanlı alarm üreten; geçmiş veriyi analiz eden bir
karar-destek dashboard'unun uçtan uca tasarımını içerir. Tüm bileşenler
ücretsiz ve açık kaynaklıdır (Python, Pandas, NumPy, SQLite, Streamlit, Plotly).

---

## A. Genel Mimari

Sistem üç katmandan oluşur:

**1) Veri Katmanı (Data Layer).** Sentetik veri üreticisi
(`data/generate_data.py`) 15 günlük, çok kaynaklı zaman serisi verisini üretir
ve hem CSV hem de SQLite (`server_room.db`) olarak diske yazar. Gerçek bir
kurulumda bu katmanın yerini IoT sensörleri, BMS/SCADA, akıllı PDU'lar, kart
geçiş sistemi ve sunucu telemetri ajanları (örn. Telegraf, node_exporter) alır.

**2) İş Mantığı Katmanı (Logic Layer).** Alarm motoru
(`dashboard/utils/alarms.py`) ölçüm değerlerini merkezi eşik tablosuyla
(`config.py`) karşılaştırır ve durum-değişimi (state-change) mantığıyla alarm
kayıtları üretir; güvenlik kuralları giriş-çıkış loglarını değerlendirir.
Veri erişimi `db.py` üzerinden, Streamlit önbellekleme (`st.cache_data`) ile
hızlandırılır.

**3) Sunum Katmanı (Presentation Layer).** Streamlit çok-sayfalı uygulaması
(`dashboard/`) sekiz ekranda KPI kartları, zaman serileri, ısı haritaları,
göstergeler ve filtrelenebilir alarm tabloları sunar. Plotly etkileşimli
grafik kütüphanesi kullanılır.

Tasarımın merkezinde **tek doğruluk kaynağı (single source of truth)** ilkesi
vardır: tüm eşikler `config.py`'de tanımlıdır; bunları değiştirmek hem üretilen
alarmları hem de dashboard gösterimini aynı anda günceller.

## B. Sistem Tasarımı ve Veri Akışı

```
[Sensör/Telemetri Simülasyonu]                      gerçekte: IoT + BMS + PDU + kart sistemi
  ├─ Sıcaklık (5 dk)      ┐
  ├─ Nem (10 dk)          │
  ├─ Toz/PM2.5 (15 dk)    ├──► generate_data.py ──► Alarm Motoru (alarms.py)
  ├─ Güç (1 dk)           │         │                      │
  ├─ Sistem metr. (2 dk)  │         ▼                      ▼
  ├─ UPS (5 dk)           │   CSV dosyaları          alarms tablosu
  └─ Erişim (olay bazlı)  ┘         │                      │
                                    └──────► SQLite (server_room.db) ◄───┘
                                                   │
                                                   ▼
                                          db.py (cache + sorgu)
                                                   │
                                                   ▼
                                      Streamlit Dashboard (8 sayfa)
                                                   │
                                                   ▼
                                       Streamlit Community Cloud
```

Akış tek yönlüdür (batch ETL): üret → kalıcılaştır → sorgula → görselleştir.
Bu, ücretsiz barındırma kısıtlarına (1 GB RAM, salt-okunur dağıtım) uygundur:
ağır üretim Colab'de bir kez yapılır, dashboard yalnızca hazır veriyi okur.

## C. Veri Modeli

Yedi ölçüm akışı + bir türetilmiş alarm akışı + bir konfigürasyon tablosu:

| Akış | Tip | Frekans | Anahtar boyutlar |
|------|-----|---------|------------------|
| temperature | sürekli | 5 dk | sensor_id, location |
| humidity | sürekli | 10 dk | sensor_id, location |
| dust_pm25 | sürekli | 15 dk | sensor_id, location |
| power | sürekli | 1 dk | pdu_id |
| system_metrics | sürekli (çok-metrik) | 2 dk | server_id |
| ups_status | durum | 5 dk | ups_id |
| access_logs | olay bazlı | — | event_id, card_id, door_id |
| alarms | türetilmiş olay | — | alarm_id, category, level |
| thresholds | konfigürasyon | — | metric |

Modelleme yaklaşımı **uzun format (long/tidy)**'tır: çevresel ölçümler
`(timestamp, sensor_id, value)` üçlüsüyle saklanır. Bu, yeni sensör eklemeyi
şema değişikliği gerektirmeden mümkün kılar ve Pandas/Plotly ile gruplamayı
kolaylaştırır.

## D. Veritabanı Şeması (SQLite)

```sql
CREATE TABLE temperature   (timestamp TEXT, sensor_id TEXT, location TEXT,
                            value REAL, unit TEXT);
CREATE TABLE humidity      (timestamp TEXT, sensor_id TEXT, location TEXT,
                            value REAL, unit TEXT);
CREATE TABLE dust_pm25     (timestamp TEXT, sensor_id TEXT, location TEXT,
                            value REAL, unit TEXT);
CREATE TABLE power         (timestamp TEXT, pdu_id TEXT, value REAL,
                            voltage REAL, current REAL, unit TEXT);
CREATE TABLE system_metrics(timestamp TEXT, server_id TEXT, cpu_load REAL,
                            cpu_temp REAL, ram_pct REAL, disk_pct REAL,
                            fan_rpm INTEGER, net_mbps REAL, net_latency_ms REAL);
CREATE TABLE ups_status    (timestamp TEXT, ups_id TEXT, status TEXT,
                            battery_pct REAL, load_pct REAL);
CREATE TABLE access_logs   (event_id INTEGER, timestamp TEXT, card_id TEXT,
                            user_name TEXT, door_id TEXT, direction TEXT,
                            result TEXT, is_authorized INTEGER,
                            is_after_hours INTEGER);
CREATE TABLE alarms        (alarm_id INTEGER, timestamp TEXT, category TEXT,
                            level TEXT, source TEXT, metric TEXT, value REAL,
                            threshold REAL, description TEXT);
CREATE TABLE thresholds    (metric TEXT, unit TEXT, metric_label TEXT,
                            warning_low REAL, warning_high REAL,
                            critical_low REAL, critical_high REAL,
                            category TEXT);

-- Sorgu performansı için zaman damgası indeksleri
CREATE INDEX idx_<tablo>_ts ON <tablo>(timestamp);
```

Zaman damgaları ISO-8601 metin olarak saklanır (SQLite'ta yerel `DATETIME`
yoktur); Pandas okuma sırasında `to_datetime` ile dönüştürür.

## E. Tablolar ve Kolon Yapıları

Kritik kolonların anlamları: `value` (ölçülen sayısal değer), `unit` (birim),
`source/sensor_id/server_id` (kaynak kimliği), `level` (NORMAL/WARNING/
CRITICAL), `category` (environmental/security/system), `result`
(GRANTED/DENIED), `is_after_hours` (mesai dışı bayrağı). `system_metrics` tek
satırda altı metrik taşıyan **geniş (wide)** tablodur çünkü hepsi aynı ajandan
aynı anda gelir; çevresel tablolar ise uzun formattadır.

## F. Alarm Yönetim Sistemi Tasarımı

İki üretim mekanizması:

**Eşik tabanlı (threshold-based).** Her ölçüm değeri `config.THRESHOLDS` ile
karşılaştırılır. Seviye kuralı: `value ≥ critical_high` **veya**
`value ≤ critical_low` → CRITICAL; `warning` sınırları → WARNING; aksi halde
NORMAL. Spam'i önlemek için **durum-değişimi** mantığı kullanılır: alarm yalnız
seviye yükseldiğinde (NORMAL→WARNING, WARNING→CRITICAL) açılır. Bu, gerçek
NOC/SIEM sistemlerindeki "state-based alerting" davranışını taklit eder.

**Kural tabanlı güvenlik.** Giriş-çıkış loglarından dört durum tespit edilir:
mesai dışı başarılı giriş (WARNING), başarısız kart okutma (WARNING), yetkisiz
kart denemesi (CRITICAL) ve kayan pencerede çok sayıda başarısız deneme —
brute-force (CRITICAL). Brute-force tespiti 5 dakikalık kayan pencerede ≥4
başarısız deneme eşiğiyle çalışır.

Her alarm kaydı **seviye, zaman, açıklama ve kategori** alanlarını içerir
(gereksinim 4'teki dört zorunlu alan). Sistem **sağlık skoru** son 24 saatteki
aktif alarmların ağırlıklı toplamından hesaplanır: 100 − Σ(ağırlık), WARNING=3,
CRITICAL=10 puan.

## G. Sentetik Veri Üretim Stratejisi

Her metrik üç bileşenin toplamıdır: **taban seviye** (sensör/role özgü) +
**günlük ritim** (diurnal, öğleden sonra tepe yapan sinüzoidal) + **Gauss
gürültüsü**. Güç ve sistem yükü ayrıca mesai saatlerinde (hafta içi 08–19)
artar. Üstüne **önceden tanımlı anomali senaryoları** üçgen profilli rampalarla
(0→tepe→0, yumuşak geçiş) eklenir. Tüm rastgelelik sabit tohumla
(`RANDOM_SEED=42`) üretilir; bu sayede veri **tekrarlanabilir** olur — akademik
değerlendirme için kritik bir özellik.

## H. 15 Günlük Örnek Veri Senaryosu

| Gün | Olay | Etkilenen metrik | Beklenen alarm |
|-----|------|------------------|----------------|
| 2 | HVAC kısmi arızası (13:00–18:00) | sıcaklık ↑, nem ↑ | Sıcaklık CRITICAL, Nem WARNING |
| 4 | Bakım / filtre tıkanması (10:00–15:00) | PM2.5 ↑ | Toz CRITICAL |
| 6 | Ani güç artışı / yük testi (11:00–13:00) | güç ↑ | Enerji CRITICAL |
| 7 | Gece ~02:30 yetkisiz brute-force | erişim | Güvenlik CRITICAL (brute-force) |
| 8 | Kuru hava olayı (09:00–15:00) | nem ↓ | Nem CRITICAL (düşük) |
| 9 | SRV-APP-01 CPU kaçak proses (14:00–17:00) | cpu_load ↑ | Sistem CRITICAL |
| 10 | Mesai dışı başarısız erişim kümesi | erişim | Güvenlik WARNING |
| 11 | SRV-DB-01 disk dolması (kalıcı) | disk_pct ↑ | Sistem CRITICAL |
| 12 | Şebeke kesintisi (03:00–03:30) | UPS, güç | UPS aku devrede |
| 13 | SRV-WEB-01 bellek sızıntısı (09:00–14:00) | ram_pct ↑ | Sistem CRITICAL |
| 14 | Kombine ısı olayı (10:00–16:00) | sıcaklık ↑ | Sıcaklık CRITICAL |

Diğer günlerde normal çalışma + küçük dalgalanmalar; eşik yakınındaki gürültü
gerçekçi "flapping" (kısa süreli WARNING) alarmları da üretir.

## I. Dashboard Ekran Tasarımları

| Ekran | İçerik | Grafik türleri |
|-------|--------|----------------|
| Ana Dashboard | Toplam/aktif/kritik alarm, sağlık skoru, 24s özet | KPI Cards, Stacked/Bar, Tablo |
| Sıcaklık | Zaman serisi (eşik bantlı), ort/maks/min, sensör özeti | Line Chart, KPI, Tablo |
| Nem | Trend, günlük ortalama, alarm bölgeleri | Line, Bar |
| Toz (PM2.5) | Günlük ortalama, Gün×Saat ısı haritası | Bar, Heatmap |
| Enerji | Saatlik/günlük tüketim, pik saat profili | Area, Bar |
| Giriş-Çıkış | Günlük giriş, saat yoğunluğu, başarısız/mesai dışı | Bar, Tablo |
| Alarm Merkezi | Filtreleme, kategori×seviye, metrik dağılımı, CSV dışa aktarım | Grouped Bar, Tablo |
| Sistem Performansı | CPU/RAM/Disk/sıcaklık göstergeleri, metrik zaman serisi, UPS | Gauge, Line |

Tüm grafiklerde eşik bölgeleri renkli arka plan bantlarıyla (sarı=uyarı,
kırmızı=kritik) gösterilir; bu, operatörün değeri bağlamla birlikte okumasını
sağlar.

## J. Klasör Yapısı

```
server-room-monitoring/
├── data/
│   ├── generate_data.py        # sentetik veri + alarm üretimi (L, M, O)
│   ├── server_room.db          # SQLite (üretilir)
│   └── *.csv                   # tablo dışa aktarımları (üretilir)
├── dashboard/
│   ├── app.py                  # Ana Dashboard (giriş noktası)
│   ├── pages/                  # 7 analiz sayfası (N)
│   │   ├── 1_Sicaklik.py ... 7_Sistem_Performansi.py
│   └── utils/
│       ├── config.py           # eşikler + envanter (tek doğruluk kaynağı)
│       ├── alarms.py           # alarm motoru (O)
│       ├── db.py               # veri erişim + cache
│       └── charts.py           # Plotly yardımcıları
├── notebooks/
│   └── 01_veri_uretimi.ipynb   # Colab veri üretim defteri
├── docs/
│   └── PROJE_TASARIMI.md       # bu doküman
├── requirements.txt
├── .gitignore
└── README.md
```

## K. Geliştirme Yol Haritası (Roadmap)

1. **Hafta 1 — Tasarım.** Veri modeli, şema, eşik tablosu ve mimarinin
   netleştirilmesi (bu doküman).
2. **Hafta 2 — Veri üretimi.** `generate_data.py` ve anomali senaryolarının
   yazılması; Colab'de SQLite/CSV üretiminin doğrulanması.
3. **Hafta 3 — Alarm motoru.** Eşik + kural tabanlı alarm üretimi, sağlık skoru.
4. **Hafta 4 — Dashboard.** Streamlit sayfaları, grafikler, filtreler.
5. **Hafta 5 — Yayınlama.** GitHub + Streamlit Community Cloud dağıtımı.
6. **Hafta 6 — Rapor.** Akademik raporun yazımı, ekran görüntüleri, değerlendirme.

İleri geliştirme (gelecek çalışma): gerçek MQTT/IoT entegrasyonu, e-posta/Slack
bildirimleri, makine öğrenmesi ile anomali tespiti (Isolation Forest), kimlik
doğrulamalı çok kullanıcılı erişim.

## P. Streamlit Community Cloud'da Ücretsiz Yayınlama

Detaylı adımlar README.md'dedir. Özet: kod + `server_room.db` herkese açık bir
GitHub deposuna gönderilir; `share.streamlit.io` üzerinden depo seçilip ana
dosya `dashboard/app.py` olarak belirtilir; uygulama `*.streamlit.app`
adresinde yayınlanır.

**Ücretsiz kısıtlar:** uygulama başına ~1 GB RAM; uzun süre erişilmeyen
uygulamalar "uyku" moduna geçer (ilk açılışta birkaç saniye gecikme); herkese
açık (public) GitHub deposu gerekir; sınırlı CPU ve eşzamanlı kullanıcı.
Eğitim/akademik kullanım için Streamlit'ten kaynak artışı talep edilebilir.

**Güvenlik önerileri:** Bu projede gerçek/kişisel veri yoktur (tüm veri
sentetiktir), bu nedenle public repo uygundur. Gerçek dağıtımda: gizli
bilgileri `.streamlit/secrets.toml` ile yönetin (asla repoya commit etmeyin),
veritabanını dış servise taşıyın, dashboard'a kimlik doğrulama ekleyin, kişisel
verileri (kullanıcı adları, kart no) anonimleştirin/maskeleyin.

## Q. Akademik Açıdan Güçlü Yönler ve Raporda Sunum

**Güçlü yönler:**
- **Çok kaynaklı, çok frekanslı zaman serisi modellemesi** — gerçek sistem
  odası davranışının (diurnal ritim, mesai etkisi, gürültü) gerçekçi taklidi.
- **Tekrarlanabilirlik** — sabit tohumla üretilen veri, bilimsel
  doğrulanabilirlik sağlar.
- **Tasarım deseni disiplini** — tek doğruluk kaynağı, katmanlı mimari,
  yeniden kullanılabilir alarm motoru.
- **Gerçekçi alarm semantiği** — durum-değişimi tabanlı uyarı, kayan pencere
  brute-force tespiti (SIEM/NOC pratiklerine paralel).
- **Sıfır maliyetli, tam açık kaynak, yeniden üretilebilir dağıtım.**

**Raporda sunum sırası önerisi:** (1) Problem tanımı ve literatür (DCIM,
veri merkezi izleme standartları — ASHRAE sıcaklık/nem önerileri). (2) Sistem
mimarisi ve veri akış diyagramı. (3) Veri modeli ve şema. (4) Sentetik veri
üretim metodolojisi ve senaryolar. (5) Alarm yönetim mantığı. (6) Dashboard
ekranları (ekran görüntüleriyle). (7) Bulgular: hangi senaryoların hangi
alarmları doğru tetiklediğinin tablosu (bkz. H bölümü doğrulaması). (8)
Kısıtlar ve gelecek çalışma. ASHRAE TC 9.9 önerilen aralıklarına (sıcaklık
18–27 °C, nem %... ) atıf yapılması eşik seçimini akademik olarak temellendirir.

> Not: Tüm veriler sentetiktir ve eğitim amaçlıdır; gerçek bir kurumun verisini
> temsil etmez.
