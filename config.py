import os
from dotenv import load_dotenv

load_dotenv()

# MongoDB
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017/")
DB_NAME = os.getenv("DB_NAME", "KocaeliHaberDB")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "Haberler")

# Google APIs
GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "")
GOOGLE_GEOCODING_API_KEY = os.getenv("GOOGLE_GEOCODING_API_KEY", "")

# Kocaeli merkez koordinatları
KOCAELI_CENTER_LAT = 40.7654
KOCAELI_CENTER_LNG = 29.9408

# Kocaeli ilçeleri
KOCAELI_ILCELER = [
    "İzmit",
    "Gebze",
    "Darıca",
    "Çayırova",
    "Dilovası",
    "Gölcük",
    "Kandıra",
    "Karamürsel",
    "Kartepe",
    "Körfez",
    "Derince",
    "Başiskele",
]

# Haber türleri ve renkleri
HABER_TURLERI = {
    "Trafik Kazası": {"renk": "#E74C3C", "ikon": "car-crash"},
    "Yangın": {"renk": "#E67E22", "ikon": "fire"},
    "Elektrik Kesintisi": {"renk": "#F1C40F", "ikon": "bolt"},
    "Hırsızlık": {"renk": "#9B59B6", "ikon": "mask"},
    "Kültürel Etkinlikler": {"renk": "#2ECC71", "ikon": "calendar"},
}

# Scraping ayarları
REQUEST_TIMEOUT = 15
REQUEST_HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36",
    "Accept-Language": "tr-TR,tr;q=0.9,en-US;q=0.8,en;q=0.7",
}

# Benzerlik eşiği
SIMILARITY_THRESHOLD = 0.90
