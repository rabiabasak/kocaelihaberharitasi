"""Kocaeli Haber Haritası - Flask Ana Uygulama"""
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from flask import Flask, render_template, jsonify, request
from flask_cors import CORS
from datetime import datetime, timedelta
import threading
import config
from database.mongo_handler import MongoHandler
from processing.cleaner import full_clean
from processing.classifier import classify_haber
from processing.location import extract_all_locations_from_text
from processing.geocoder import geocode
from processing.similarity import find_similar_news

# Scraper imports
from scraper.cagdas_scraper import CagdasScraper
from scraper.ozgur_scraper import OzgurScraper
from scraper.ses_scraper import SesScraper
from scraper.yeni_scraper import YeniScraper
from scraper.bizimyaka_scraper import BizimyakaScraper

app = Flask(__name__)
CORS(app)

db = MongoHandler()

# Scraping durumu
scraping_status = {
    "is_running": False,
    "progress": "",
    "total": 0,
    "processed": 0
}


def get_all_scrapers():
    """Tüm scraper'ları döndür"""
    return [
        CagdasScraper(),
        OzgurScraper(),
        SesScraper(),
        YeniScraper(),
        BizimyakaScraper()
    ]


def process_and_save_articles(articles):
    """Haberleri işle ve veritabanına kaydet"""
    global scraping_status
    existing_links = db.get_all_links()
    existing_haberler = db.get_all_for_similarity()
    saved_count = 0
    merged_count = 0
    
    # Filtreleme istatistikleri
    stats = {
        "toplam": len(articles),
        "duplicate": 0,
        "bos_baslik": 0,
        "siniflandirilamadi": 0,
        "konum_yok": 0,
        "geocoding_basarisiz": 0,
        "benzer_birlestirildi": 0,
        "kaydedildi": 0
    }

    scraping_status["total"] = len(articles)

    for i, article in enumerate(articles):
        try:
            scraping_status["processed"] = i + 1
            scraping_status["progress"] = f"İşleniyor: {i+1}/{len(articles)} - {article.get('baslik', '')[:50]}"

            link = article.get("link", "")
            
            # Link bazlı duplicate kontrolü
            if link in existing_links:
                stats["duplicate"] += 1
                continue

            baslik = article.get("baslik", "")
            icerik = article.get("icerik", "")

            if not baslik:
                stats["bos_baslik"] += 1
                continue

            # Veri temizleme
            baslik_clean = full_clean(baslik)
            icerik_clean = full_clean(icerik)

            if not baslik_clean:
                stats["bos_baslik"] += 1
                continue

            # Haber türü sınıflandırma
            haber_turu, skor = classify_haber(baslik_clean, icerik_clean)
            if not haber_turu:
                stats["siniflandirilamadi"] += 1
                continue

            # Konum çıkarma - akıllı konum doğrulama ile
            locations = extract_all_locations_from_text(baslik_clean, icerik_clean)
            if not locations:
                stats["konum_yok"] += 1
                continue

            # Kaynak bilgisi
            kaynak = {
                "site_adi": article.get("site_adi", ""),
                "link": link
            }

            # Metin benzerliği kontrolü (sadece ilk kez)
            similar = find_similar_news(baslik_clean, icerik_clean, existing_haberler)
            if similar:
                # Mevcut habere kaynak ekle
                db.update_haber_kaynaklar(similar["_id"], kaynak)
                merged_count += 1
                stats["benzer_birlestirildi"] += 1
                continue

            # Tüm konumları geocode edip locations dizisi oluştur
            loc_array = []
            for konum_text, ilce in locations:
                if not konum_text:
                    continue

                # "Kocaeli (Genel)" için merkez koordinat kullan
                if konum_text == "Kocaeli (Genel)":
                    loc_array.append({
                        "lat": config.KOCAELI_CENTER_LAT,
                        "lng": config.KOCAELI_CENTER_LNG,
                        "ilce": None,
                        "konum_text": "Kocaeli (Genel)"
                    })
                    continue

                # Geocoding
                coords = geocode(konum_text, db)
                if not coords:
                    stats["geocoding_basarisiz"] += 1
                    continue

                lat, lng = coords
                loc_array.append({
                    "lat": lat,
                    "lng": lng,
                    "ilce": ilce,
                    "konum_text": konum_text
                })

            if not loc_array:
                stats["geocoding_basarisiz"] += 1
                continue

            # Tek DB kaydı oluştur (locations dizisiyle)
            haber = {
                "baslik": baslik_clean,
                "icerik": icerik_clean,
                "haber_turu": haber_turu,
                "locations": loc_array,
                "tarih": article.get("tarih", datetime.now().strftime("%Y-%m-%d")),
                "kaynaklar": [kaynak]
            }

            haber_id = db.insert_haber(haber)
            if haber_id:
                saved_count += 1
                stats["kaydedildi"] += 1
                existing_links.add(link)
                existing_haberler.append({
                    "_id": haber_id,
                    "baslik": baslik_clean,
                    "icerik": icerik_clean,
                    "kaynaklar": [kaynak]
                })

        except Exception as e:
            print(f"Haber işleme hatası: {e}")
            continue

    # Pipeline istatistiklerini yazdır
    print("\n" + "=" * 60)
    print("  HABER İŞLEME İSTATİSTİKLERİ")
    print("=" * 60)
    print(f"  Toplam scrape edilen    : {stats['toplam']}")
    print(f"  Duplicate (atlandı)     : {stats['duplicate']}")
    print(f"  Boş başlık (atlandı)    : {stats['bos_baslik']}")
    print(f"  Sınıflandırılamadı      : {stats['siniflandirilamadi']}")
    print(f"  Konum bulunamadı        : {stats['konum_yok']}")
    print(f"  Geocoding başarısız     : {stats['geocoding_basarisiz']}")
    print(f"  Benzer (birleştirildi)  : {stats['benzer_birlestirildi']}")
    print(f"  Kaydedilen haber        : {stats['kaydedildi']}")
    print("=" * 60 + "\n")

    return saved_count, merged_count


def run_scraping(days=3, start_date=None, end_date=None):
    """Scraping işlemini çalıştır"""
    global scraping_status
    scraping_status["is_running"] = True
    scraping_status["progress"] = "Scraping başlatılıyor..."

    try:
        all_articles = []
        scrapers = get_all_scrapers()

        for scraper in scrapers:
            scraping_status["progress"] = f"{scraper.site_name} taranıyor..."
            try:
                articles = scraper.scrape(days=days, start_date=start_date, end_date=end_date)
                all_articles.extend(articles)
            except Exception as e:
                print(f"Scraper hatası ({scraper.site_name}): {e}")

        scraping_status["progress"] = f"Toplam {len(all_articles)} haber bulundu. İşleniyor..."
        
        saved, merged = process_and_save_articles(all_articles)
        
        scraping_status["progress"] = f"Tamamlandı! {saved} yeni haber kaydedildi, {merged} haber birleştirildi."
        print(f"\nScraping tamamlandı: {saved} yeni, {merged} birleştirildi")

    except Exception as e:
        scraping_status["progress"] = f"Hata oluştu: {str(e)}"
        print(f"Scraping hatası: {e}")
    finally:
        scraping_status["is_running"] = False


# ==================== ROUTES ====================

@app.route("/")
def index():
    """Ana sayfa"""
    return render_template("index.html", 
                         api_key=config.GOOGLE_MAPS_API_KEY,
                         center_lat=config.KOCAELI_CENTER_LAT,
                         center_lng=config.KOCAELI_CENTER_LNG,
                         haber_turleri=config.HABER_TURLERI,
                         ilceler=config.KOCAELI_ILCELER)


@app.route("/api/haberler")
def get_haberler():
    """Tüm haberleri getir"""
    haberler = db.get_all_haberler()
    return jsonify(haberler)


@app.route("/api/haberler/filtrele")
def filtrele_haberler():
    """Filtrelenmiş haberleri getir"""
    haber_turu = request.args.get("tur")
    ilce = request.args.get("ilce")
    baslangic = request.args.get("baslangic")
    bitis = request.args.get("bitis")

    haberler = db.filter_haberler(
        haber_turu=haber_turu,
        ilce=ilce,
        baslangic=baslangic,
        bitis=bitis
    )
    return jsonify(haberler)


@app.route("/api/istatistikler")
def get_istatistikler():
    """İstatistikleri getir"""
    stats = db.get_istatistikler()
    return jsonify(stats)


@app.route("/api/ilceler")
def get_ilceler():
    """Veritabanındaki ilçe listesini getir"""
    ilceler = db.get_ilceler()
    return jsonify(ilceler)


@app.route("/api/scrape", methods=["POST"])
def trigger_scrape():
    """Scraping tetikle"""
    global scraping_status

    if scraping_status["is_running"]:
        return jsonify({"status": "error", "message": "Scraping zaten çalışıyor"}), 400

    data = request.get_json() or {}
    days = data.get("days", 3)
    start_date = data.get("start_date")
    end_date = data.get("end_date")

    # Arka planda çalıştır
    thread = threading.Thread(target=run_scraping, kwargs={
        "days": days,
        "start_date": start_date,
        "end_date": end_date
    })
    thread.daemon = True
    thread.start()

    return jsonify({"status": "ok", "message": "Scraping başlatıldı"})


@app.route("/api/scrape/status")
def scrape_status():
    """Scraping durumunu getir"""
    return jsonify(scraping_status)


@app.route("/api/son_haberler")
def get_son_haberler():
    """Her kategori için en son haberi getir"""
    son = db.get_son_haberler()
    return jsonify(son)


@app.route("/api/haber_turleri")
def get_haber_turleri():
    """Haber türleri ve renk bilgilerini getir"""
    return jsonify(config.HABER_TURLERI)


if __name__ == "__main__":
    print("=" * 60)
    print("  Kocaeli Haber Haritası")
    print("  http://localhost:5000")
    print("=" * 60)
    app.run(debug=True, host="0.0.0.0", port=5000)
