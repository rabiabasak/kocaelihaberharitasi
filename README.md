# Kocaeli Haber Haritası 🗺️

Kocaeli ilindeki yerel haberleri otomatik olarak toplayan, sınıflandıran ve interaktif bir harita üzerinde görselleştiren web uygulaması.

![Python](https://img.shields.io/badge/Python-3.10+-blue?logo=python&logoColor=white)
![Flask](https://img.shields.io/badge/Flask-3.1-lightgrey?logo=flask)
![MongoDB](https://img.shields.io/badge/MongoDB-7.0-green?logo=mongodb&logoColor=white)
![Google Maps](https://img.shields.io/badge/Google%20Maps-API-red?logo=googlemaps&logoColor=white)

---

## 📸 Ekran Görüntüleri

| 🌙 Koyu Tema (Karanlık Mod) | ☀️ Açık Tema (Aydınlık Mod) |
|:---:|:---:|
| ![Dark Theme](docs/screenshots/dark_theme.png) | ![Light Theme](docs/screenshots/light_theme.png) |

---

## 🎯 Proje Hakkında

Bu proje, Kocaeli ilindeki 5 farklı yerel haber kaynağından son 3 günlük haberleri otomatik olarak çeken, doğal dil işleme teknikleriyle sınıflandıran ve Google Maps üzerinde konumlarına göre görselleştiren bir **haber haritası** uygulamasıdır.

### Temel Özellikler

- 🔄 **Otomatik Haber Çekme** — 5 farklı yerel haber sitesinden web scraping
- 🏷️ **Akıllı Sınıflandırma** — 5 katmanlı anahtar kelime tabanlı haber türü belirleme
- 📍 **Konum Çıkarımı** — Haber metninden mahalle/cadde/ilçe düzeyinde adres tespiti
- 🗺️ **Harita Görselleştirme** — Google Maps üzerinde kategori renkli markerlar
- 🔍 **Gelişmiş Filtreleme** — Kategori, ilçe ve tarih aralığına göre filtreleme
- 🔗 **Duplicate Kontrolü** — Aynı haberin farklı kaynaklardan tekrar kaydedilmemesi
- 📊 **Son Haberler Paneli** — Her kategorideki en güncel haber özeti

---

## 🏗️ Sistem Mimarisi

```
┌─────────────────────────────────────────────────────────┐
│                     KULLANICI ARAYÜZÜ                   │
│         (HTML/CSS/JS + Google Maps JavaScript API)      │
└─────────────────────────┬───────────────────────────────┘
                          │ REST API
┌─────────────────────────┴───────────────────────────────┐
│                    FLASK SUNUCU (app.py)                 │
│                                                         │
│  ┌──────────┐ ┌──────────────┐ ┌─────────────────────┐  │
│  │ Scraper  │ │  Processing  │ │     Database        │  │
│  │ Modülü   │→│  Pipeline    │→│   (MongoDB)         │  │
│  │ (5 site) │ │              │ │                     │  │
│  └──────────┘ │ • Temizleme  │ │ • Haberler          │  │
│               │ • Sınıfland. │ │ • GeocodingCache    │  │
│               │ • Konum      │ │                     │  │
│               │ • Geocoding  │ └─────────────────────┘  │
│               │ • Benzerlik  │                          │
│               └──────────────┘                          │
└─────────────────────────────────────────────────────────┘
```

---

## 📁 Proje Yapısı

```
kocaelihaberharitasi/
├── app.py                      # Flask ana uygulama ve API endpoint'leri
├── config.py                   # Yapılandırma ayarları ve sabitler
├── requirements.txt            # Python bağımlılıkları
├── .env.example                # Ortam değişkenleri şablonu
│
├── scraper/                    # Web Scraping Modülü
│   ├── base_scraper.py         # Temel scraper sınıfı (BaseClass)
│   ├── cagdas_scraper.py       # cagdaskocaeli.com.tr scraper
│   ├── ozgur_scraper.py        # ozgurkocaeli.com.tr scraper
│   ├── ses_scraper.py          # seskocaeli.com scraper
│   ├── yeni_scraper.py         # yenikocaeli.com scraper
│   └── bizimyaka_scraper.py    # bizimyaka.com scraper
│
├── processing/                 # Veri İşleme Modülü
│   ├── cleaner.py              # Metin temizleme (HTML, boşluk, özel karakter)
│   ├── classifier.py           # 5 katmanlı haber türü sınıflandırma
│   ├── location.py             # Konum çıkarımı ve çoklu-ilçe desteği
│   ├── geocoder.py             # Google Geocoding API entegrasyonu
│   └── similarity.py           # Metin benzerliği ve duplicate tespiti
│
├── database/                   # Veritabanı Modülü
│   └── mongo_handler.py        # MongoDB CRUD işlemleri
│
├── templates/                  # HTML Şablonları
│   └── index.html              # Ana sayfa
│
├── static/                     # Statik Dosyalar
│   ├── css/style.css           # Modern dark theme tasarım
│   └── js/app.js               # Harita ve UI etkileşim mantığı
│
└── docs/                       # Dokümantasyon
    └── screenshots/            # Ekran görüntüleri
```

---

## 🚀 Kurulum

### Gereksinimler

- **Python** 3.10+
- **MongoDB** 7.0+ (yerel veya Atlas)
- **Google Maps API Key** (Maps JavaScript API + Geocoding API etkin)

### 1. Repoyu Klonlayın

```bash
git clone https://github.com/rabiabasak/kocaelihaberharitasi.git
cd kocaelihaberharitasi
```

### 2. Sanal Ortam Oluşturun

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS/Linux
source venv/bin/activate
```

### 3. Bağımlılıkları Yükleyin

```bash
pip install -r requirements.txt
```

### 4. Ortam Değişkenlerini Ayarlayın

`.env.example` dosyasını `.env` olarak kopyalayın ve kendi API anahtarlarınızı girin:

```bash
copy .env.example .env
```

```env
GOOGLE_MAPS_API_KEY=your_google_maps_api_key
GOOGLE_GEOCODING_API_KEY=your_google_geocoding_api_key
MONGODB_URI=mongodb://localhost:27017/
DB_NAME=KocaeliHaberDB
COLLECTION_NAME=Haberler
```

### 5. MongoDB'yi Başlatın

MongoDB servisinin çalıştığından emin olun:
```bash
mongod
```

### 6. Uygulamayı Çalıştırın

```bash
python app.py
```

Tarayıcıda açın: **http://localhost:5000**

---

## 📰 Haber Kaynakları

| # | Kaynak | URL |
|---|--------|-----|
| 1 | Çağdaş Kocaeli | https://www.cagdaskocaeli.com.tr/ |
| 2 | Özgür Kocaeli | https://www.ozgurkocaeli.com.tr/ |
| 3 | Ses Kocaeli | https://www.seskocaeli.com/ |
| 4 | Yeni Kocaeli | https://yenikocaeli.com/ |
| 5 | Bizim Yaka | https://bizimyaka.com/ |

---

## 🏷️ Haber Türü Sınıflandırma

Sistem, her haberi 5 kategoriden birine sınıflandırır. Sınıflandırma, asılsız veya alakasız haberleri eleyen **5 katmanlı akıllı bir algoritma** ile yapılır:

| Katman | Açıklama |
|--------|----------|
| 1. Başlık Hızlı Eleme | Suç veya siyaset haberlerini dışarıda bırakmak için başlıkta `iddiası`, `aday`, `milletvekili`, `davası` gibi kelimeler aranır ve haber elenir. |
| 2. Dava/Mahkeme Filtresi | Metin içinde `sanık`, `iddianame`, `beraat`, `tahliye` gibi hukuki terimlerden 6+ tanesi geçiyorsa olay bitmiş bir dava kabul edilip elenir. |
| 3. Kelime Ağırlıkları | Güçlü anahtar kelimeler 5 puan, orta anahtar kelimeler 2 puan olarak hesaplanır. |
| 4. Skor Eşiği ve Öncelik | Toplam skor minimum 5 puan (1 güçlü veya 3 orta kelime) olmalıdır. Eşitlik durumunda tanımlı kategori öncelik sırası devreye girer. |

### Kategoriler ve Anahtar Kelime Örnekleri

| Kategori | Renk | Güçlü Anahtar Kelimeler (5 Puan) |
|----------|------|------------------------|
| 🔴 Trafik Kazası | `#E74C3C` | trafik kazası, zincirleme kaza, takla attı, feci kaza |
| 🟠 Yangın | `#E67E22` | yangın çıktı, ev yangını, fabrika yangını, alevlere teslim |
| 🟡 Elektrik Kesintisi | `#F1C40F` | elektrik kesintisi, planlı kesinti, elektrikler kesildi |
| 🟣 Hırsızlık | `#9B59B6` | hırsızlık şebekesi, ev soygunu, gasp etti, kapkaç |
| 🟢 Kültürel Etkinlikler | `#2ECC71` | festival başlıyor, konser verecek, sergi açıldı |

---

## 📍 Konum Çıkarımı

Haber metnindeki düzensiz yapıdan Kocaeli'ne ait konum verilerinin çıkarılması, salt kelime eşleşmesi yerine **bağlam odaklı (context-aware)** kural tabanlı bir algoritma ile gerçekleştirilir:

- **Düzenli İfadeler (Regex):** `Mahallesi`, `Caddesi`, `Sokak`, `Bulvarı` ve `Mevkii` yapıları özel regex kalıplarıyla haber metninden süzülür.
- **Unvan Bağlamı Filtresi:** İlçe adının bir makam veya unvanla geçmesi durumu tespit edilir. Örneğin, *"İzmit Belediye Başkanı"* ifadesindeki İzmit, olay konumu olarak algılanmaz ve elenir.
- **Olay Fiili Analizi:** İlçe isminin *"kaza yaptı"*, *"yangın çıktı"*, *"çarpıştı"* gibi olay bildiren fiillerle aynı cümlede geçmesi durumunda bu konuma yüksek öncelik puanı atanır.
- **Çoklu-İlçe Desteği:** *"Derince, İzmit ve Körfez'de elektrik kesintisi"* gibi listeleyici bağlaçlar tespit edilirse, her ilçe ayrı bir lokasyon nesnesi olarak işlenir ve haritada her biri için ayrı marker oluşturulur.
- **Gürültü (Noise) Temizleme:** Regex ile tespit edilen metinlerdeki tek başına anlam ifade etmeyen kelimeler temizlenerek doğrudan Google Geocoding API'ye uygun net açık adres formatı elde edilir.

## 🛠️ Teknolojiler

### Backend
| Teknoloji | Kullanım Alanı |
|-----------|----------------|
| Python 3.10+ | Ana programlama dili |
| Flask | Web framework ve REST API |
| MongoDB + PyMongo | NoSQL veritabanı |
| BeautifulSoup4 + lxml | HTML parsing (web scraping) |
| Requests | HTTP istekleri |
| Sentence-Transformers | Metin benzerliği (duplicate tespiti) |
| scikit-learn | Cosine similarity hesaplama |

### Frontend
| Teknoloji | Kullanım Alanı |
|-----------|----------------|
| HTML5 / CSS3 / JavaScript | Arayüz geliştirme |
| Google Maps JavaScript API | Harita görselleştirme |
| Google Geocoding API | Adres → koordinat dönüşümü |
| Material Icons | İkon seti |
| Inter Font (Google Fonts) | Tipografi |

### Tasarım
- 🌙 Modern light ve dark tema seçeneği
- 🔮 Glassmorphism efektleri (`backdrop-filter: blur`)
- ⚡ Gradient vurguları ve micro-animasyonlar
- 📱 Responsive tasarım (mobil uyumlu)

---

## ⚙️ API Endpoint'leri

| Method | Endpoint | Açıklama |
|--------|----------|----------|
| `GET` | `/` | Ana sayfa |
| `GET` | `/api/haberler` | Tüm haberleri getir |
| `GET` | `/api/haberler/filtre` | Filtrelenmiş haberleri getir |
| `POST` | `/api/scrape` | Scraping başlat |
| `GET` | `/api/scrape/status` | Scraping durumunu getir |
| `GET` | `/api/son_haberler` | Kategori bazlı son haberleri getir |
| `GET` | `/api/haber_turleri` | Haber türleri ve renk bilgilerini getir |

---

## 👩‍💻 Geliştiriciler

| | İsim | GitHub |
|:-:|---|---|
| 👩‍💻 | **Rabia Başak** | [@rabiabasak](https://github.com/rabiabasak) |
| 👩‍💻 | **Zeynep İrem Onur** | [@zeyneponur](https://github.com/zeyneponur) |

