"""MongoDB veritabanı işlemleri"""
from pymongo import MongoClient, ASCENDING
from datetime import datetime
import config


class MongoHandler:
    def __init__(self):
        self.client = MongoClient(config.MONGODB_URI)
        self.db = self.client[config.DB_NAME]
        self.collection = self.db[config.COLLECTION_NAME]
        self.geocode_cache = self.db["GeocodingCache"]
        self._create_indexes()

    def _create_indexes(self):
        """Gerekli indeksleri oluştur"""
        self.collection.create_index("kaynaklar.link", unique=False)
        self.collection.create_index([("tarih", ASCENDING)])
        self.collection.create_index("haber_turu")
        self.collection.create_index("locations.ilce")
        self.geocode_cache.create_index("konum_text", unique=True)

    def link_exists(self, link):
        """Bir linkin zaten veritabanında olup olmadığını kontrol et"""
        return self.collection.find_one({"kaynaklar.link": link}) is not None

    def insert_haber(self, haber):
        """Yeni haber ekle"""
        haber["created_at"] = datetime.now()
        result = self.collection.insert_one(haber)
        return result.inserted_id

    def update_haber_kaynaklar(self, haber_id, yeni_kaynak):
        """Mevcut habere yeni kaynak ekle (farklı siteden aynı haber)"""
        self.collection.update_one(
            {"_id": haber_id},
            {"$addToSet": {"kaynaklar": yeni_kaynak}}
        )

    def get_all_haberler(self):
        """Tüm haberleri getir (locations dizisi olan kayıtlar)"""
        haberler = list(self.collection.find(
            {"locations.0": {"$exists": True}},
            {"_id": 0}
        ).sort("tarih", -1))
        return haberler

    def filter_haberler(self, haber_turu=None, ilce=None, baslangic=None, bitis=None):
        """Filtrelere göre haber getir"""
        query = {"locations.0": {"$exists": True}}

        if haber_turu and haber_turu != "Tümü":
            query["haber_turu"] = haber_turu

        if ilce and ilce != "Tümü":
            query["locations.ilce"] = ilce

        if baslangic or bitis:
            date_query = {}
            if baslangic:
                date_query["$gte"] = baslangic
            if bitis:
                date_query["$lte"] = bitis
            query["tarih"] = date_query

        haberler = list(self.collection.find(query, {"_id": 0}).sort("tarih", -1))
        return haberler

    def get_istatistikler(self):
        """Kategori ve ilçe bazlı istatistikler"""
        pipeline_tur = [
            {"$match": {"locations.0": {"$exists": True}}},
            {"$group": {"_id": "$haber_turu", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}
        ]
        pipeline_ilce = [
            {"$match": {"locations.0": {"$exists": True}}},
            {"$unwind": "$locations"},
            {"$group": {"_id": "$locations.ilce", "count": {"$sum": 1}}},
            {"$sort": {"count": -1}}
        ]

        tur_stats = list(self.collection.aggregate(pipeline_tur))
        ilce_stats = list(self.collection.aggregate(pipeline_ilce))

        return {
            "tur_dagilimi": {s["_id"]: s["count"] for s in tur_stats if s["_id"]},
            "ilce_dagilimi": {s["_id"]: s["count"] for s in ilce_stats if s["_id"]},
            "toplam": self.collection.count_documents({"locations.0": {"$exists": True}})
        }

    def get_all_links(self):
        """Veritabanındaki tüm haber linklerini getir"""
        results = self.collection.find({}, {"kaynaklar.link": 1, "_id": 0})
        links = set()
        for r in results:
            for kaynak in r.get("kaynaklar", []):
                links.add(kaynak.get("link", ""))
        return links

    def get_all_for_similarity(self):
        """Benzerlik kontrolü için tüm haberleri getir"""
        return list(self.collection.find(
            {},
            {"_id": 1, "baslik": 1, "icerik": 1, "kaynaklar": 1}
        ))

    # Geocoding cache
    def get_cached_geocode(self, konum_text):
        """Cache'den geocode sonucu getir"""
        result = self.geocode_cache.find_one({"konum_text": konum_text})
        if result:
            return result.get("lat"), result.get("lng")
        return None

    def cache_geocode(self, konum_text, lat, lng):
        """Geocode sonucunu cache'e kaydet"""
        try:
            self.geocode_cache.insert_one({
                "konum_text": konum_text,
                "lat": lat,
                "lng": lng,
                "created_at": datetime.now()
            })
        except Exception:
            pass  # Duplicate key hatası olabilir

    def clear_all(self):
        """Tüm haberleri sil (test amaçlı)"""
        self.collection.delete_many({})

    def get_son_haberler(self):
        """Her kategori için en son haberi getir"""
        kategoriler = ["Trafik Kazası", "Yangın", "Elektrik Kesintisi", "Hırsızlık", "Kültürel Etkinlikler"]
        son_haberler = []
        for kat in kategoriler:
            haber = self.collection.find_one(
                {"haber_turu": kat, "locations.0": {"$exists": True}},
                {"_id": 0, "baslik": 1, "haber_turu": 1, "locations": 1, "tarih": 1},
                sort=[("tarih", -1)]
            )
            if haber:
                son_haberler.append(haber)
        return son_haberler

    def get_ilceler(self):
        """Veritabanındaki benzersiz ilçe listesini getir"""
        return self.collection.distinct("locations.ilce", {"locations.ilce": {"$ne": None}})
