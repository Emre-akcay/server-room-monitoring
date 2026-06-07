# 🖥️ Sistem Odası İzleme Platformu

Kurumsal bir sunucu odasının **çevresel koşullarını, enerji tüketimini,
erişim hareketlerini ve sistem durumunu** izleyen; kritik durumlarda alarm
üreten; geçmiş veriyi analiz eden açık kaynaklı bir izleme dashboard'u.

> Galatasaray Üniversitesi · Bilişim Teknolojileri Tezsiz Yüksek Lisans · Dönem Projesi
> **Tüm veriler sentetiktir** (eğitim amaçlı). Teknolojiler: Python · Pandas · NumPy · SQLite · Streamlit · Plotly.

## Özellikler

- 7 veri kaynağı, farklı frekanslarda (sıcaklık, nem, toz/PM2.5, güç, sistem
  metrikleri, UPS, giriş-çıkış logları)
- 15 günlük gerçekçi sentetik veri + 11 anomali senaryosu (tekrarlanabilir)
- Eşik tabanlı + kural tabanlı alarm motoru (çevresel / güvenlik / sistem)
- 8 ekranlı dashboard: KPI kartları, zaman serileri, ısı haritası, göstergeler,
  filtrelenebilir alarm merkezi
- Streamlit Community Cloud'da ücretsiz yayınlanabilir

## Hızlı Başlangıç (lokal)

```bash
git clone https://github.com/KULLANICI_ADI/server-room-monitoring.git
cd server-room-monitoring
pip install -r requirements.txt

# 1) Sentetik veriyi üret (data/server_room.db + CSV'ler oluşur)
python data/generate_data.py

# 2) Dashboard'u başlat
streamlit run dashboard/app.py
```

Tarayıcıda `http://localhost:8501` açılır.

## Google Colab ile veri üretimi

`notebooks/01_veri_uretimi.ipynb` defterini Colab'de açın, hücreleri sırayla
çalıştırın. Defter repoyu klonlar, veriyi üretir, doğrular ve isterseniz
`server_room.db` + CSV'leri ZIP olarak indirir.

## Proje Yapısı

```
data/generate_data.py        Sentetik veri + alarm üretimi
dashboard/app.py             Ana Dashboard (giriş noktası)
dashboard/pages/             7 analiz sayfası
dashboard/utils/             config (eşikler), alarms (motor), db, charts
notebooks/                   Colab veri üretim defteri
docs/PROJE_TASARIMI.md       Ayrıntılı tasarım dokümanı (A–Q)
```

---

## 🚀 GitHub'a Yükleme

```bash
cd server-room-monitoring
git init
git add .
git commit -m "Sistem odası izleme platformu"
git branch -M main
git remote add origin https://github.com/KULLANICI_ADI/server-room-monitoring.git
git push -u origin main
```

> **Önemli:** `data/server_room.db` deponun içinde kalmalıdır — Streamlit Cloud
> veriyi repodan okur. `.gitignore` bunu zaten korur (yalnızca önbellekleri
> hariç tutar).

## ☁️ Streamlit Community Cloud'a Yayınlama

1. [share.streamlit.io](https://share.streamlit.io) adresine GitHub hesabınızla
   giriş yapın (ücretsiz).
2. Çalışma alanınızda sağ üstten **"Create app"** → **"Deploy a public app from
   GitHub"** seçin.
3. Alanları doldurun:
   - **Repository:** `KULLANICI_ADI/server-room-monitoring`
   - **Branch:** `main`
   - **Main file path:** `dashboard/app.py`
   - (Opsiyonel) **App URL:** hatırlanabilir bir alt alan adı (örn.
     `gsu-server-room`) → `https://gsu-server-room.streamlit.app`
   - (Opsiyonel, Advanced settings) **Python version:** 3.12
4. **"Deploy"** → uygulama birkaç dakikada `*.streamlit.app` adresinde yayında.

Kodda yaptığınız her `git push`, Cloud'da otomatik yeniden dağıtımı tetikler.

### Ücretsiz yayınlama kısıtları

- Uygulama başına **~1 GB RAM** (bu proje çalışırken ~150–250 MB kullanır → rahat).
- **Herkese açık (public) GitHub deposu** gerekir (özel repo da desteklenir ama
  ücretsiz katmanda public önerilir).
- Uzun süre erişilmeyen uygulama **uyku moduna** geçer; ilk açılışta birkaç
  saniye gecikir.
- Sınırlı CPU ve eşzamanlı kullanıcı sayısı.
- **Eğitim/akademik kullanım** için Streamlit'ten kaynak artışı talep edilebilir
  (docs.streamlit.io üzerindeki başvuru formu ile).

### Güvenlik önerileri

- Bu projede **gerçek/kişisel veri yoktur** (tüm veri sentetik) → public repo uygun.
- Gerçek dağıtımda: sırları `.streamlit/secrets.toml` ile yönetin (repoya
  **commit etmeyin**, `.gitignore`'da hariç tutulmuştur), kişisel verileri
  (kullanıcı adı, kart no) maskeleyin, dashboard'a kimlik doğrulama ekleyin.

## Lisans

Eğitim amaçlı, açık kaynak. Veriler tamamen sentetiktir.
