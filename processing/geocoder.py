"""Google Geocoding API ile koordinat dönüştürme"""
import requests
import config


GEOCODING_URL = "https://maps.googleapis.com/maps/api/geocode/json"

# Kocaeli sınırları (yaklaşık) - sonuçları doğrulamak için
KOCAELI_BOUNDS = {
    "lat_min": 40.4,
    "lat_max": 41.1,
    "lng_min": 29.2,
    "lng_max": 30.3
}


def geocode(konum_text, db_handler=None):
    """
    Konum textini koordinatlara dönüştür.
    Önce cache kontrol eder, yoksa API çağırır.
    
    Args:
        konum_text: Geocoding yapılacak adres stringi
        db_handler: MongoHandler instance (cache için)
    
    Returns:
        (lat, lng) tuple veya None
    """
    if not konum_text:
        return None

    # Cache kontrol
    if db_handler:
        cached = db_handler.get_cached_geocode(konum_text)
        if cached:
            return cached

    try:
        params = {
            "address": konum_text,
            "key": config.GOOGLE_GEOCODING_API_KEY,
            "language": "tr",
            "region": "tr",
            # Kocaeli bölgesine bias
            "bounds": f"{KOCAELI_BOUNDS['lat_min']},{KOCAELI_BOUNDS['lng_min']}|{KOCAELI_BOUNDS['lat_max']},{KOCAELI_BOUNDS['lng_max']}"
        }

        response = requests.get(GEOCODING_URL, params=params, timeout=10)
        data = response.json()

        if data["status"] == "OK" and data["results"]:
            location = data["results"][0]["geometry"]["location"]
            lat = location["lat"]
            lng = location["lng"]

            # Kocaeli sınırları içinde mi kontrol et
            if (KOCAELI_BOUNDS["lat_min"] <= lat <= KOCAELI_BOUNDS["lat_max"] and
                    KOCAELI_BOUNDS["lng_min"] <= lng <= KOCAELI_BOUNDS["lng_max"]):

                # Cache'e kaydet
                if db_handler:
                    db_handler.cache_geocode(konum_text, lat, lng)

                return (lat, lng)
            else:
                # Kocaeli dışında, sonuç geçersiz
                return None

        return None

    except Exception as e:
        print(f"Geocoding hatası ({konum_text}): {e}")
        return None
