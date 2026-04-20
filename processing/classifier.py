"""Haber türü sınıflandırma modülü - Bağlam duyarlı (v5 - Kesin çözüm)"""


# ==============================================================================
# 1) DAVA / MAHKEME FİLTRESİ
#    Bu kelimelerden 6+ FARKLI tanesi geçiyorsa → haber dava haberidir, sınıflandırılmaz
# ==============================================================================
DAVA_KELIMELERI = [
    "dava", "davası", "davasında", "davasının", "davasını",
    "duruşma", "duruşmada", "duruşması", "duruşmasında",
    "mahkeme", "mahkemesi", "mahkemede", "mahkemesinde",
    "sanık", "sanıklar", "sanıkların", "sanıklardan", "sanığın",
    "tutuklu", "tutuklama", "tutuklandı", "tutuklanarak",
    "iddianame", "iddianamede", "iddianameyi", "iddianamesi",
    "müebbet", "hapis", "beraat", "tahliye",
    "savcı", "savcılık", "savcılığı",
    "savunma", "savunmasını", "savunmasında", "savunması",
    "müşteki", "müdafii", "avukat", "avukatı", "avukatları",
    "ceza infaz", "cezaevi", "cezaevinde",
    "yargılama", "yargılandı", "yargılanma",
    "hüküm", "temyiz", "istinaf", "kovuşturma",
    "bilirkişi", "çapraz sorgu", "sorgu", "ifade verdi",
]
DAVA_THRESHOLD = 6  # 6 farklı terim = dava haberi


# ==============================================================================
# 2) KATEGORİ-ÖZEL NEGATİF KALIPLAR
#    Kategorinin anahtar kelimesi geçse bile, bu kalıplar varsa → O KATEGORİ İPTAL
# ==============================================================================
NEGATIF_KALIPLAR = {
    "Yangın": [
        "yangın mağduru", "yangın mağdurları", "yangın mağdurlarına",
        "yangından etkilenen", "yangın sonrası", "yangın sonrasında",
        "yangın davası", "yangın davasında", "yangın faciası davası",
        "yangında hayatını kaybedenlerin anısına",
        "yangın bölgesinde yardım", "yangın bölgesine destek",
        "ayağa kaldırdı", "ayağa kaldırıyor",
        "mağdur aile", "mağdur ailelere",
        "anma töreni", "anıldı", "anma programı",
    ],
    "Trafik Kazası": [
        "temel atıldı", "temel atma", "temel atılıyor", "temel attı",
        "temeli atıldı", "temeli atılan","nin temeli",
        "açılış töreni", "açıldı", "hizmete girdi", "hizmete açıldı",
        "törenle açıldı", "açılışı yapıldı",
        "inşaat başladı", "inşaatı", "inşası",
    ],
    "Hırsızlık": [
        "hırsızlık iddiası", "hırsızlıktan beraat",
    ],
    "Elektrik Kesintisi": [
        "mesai düzeni", "mesai", "personel", "açıkladı", "açıklama", 
        "ziyaret", "ziyarette", "düzenle", "düzenlemesi", "ödül", "plaket",
        "toplantı", "istihdam", "yatırım", "ihale",
    ],
    "Kültürel Etkinlikler": [],
}


# ==============================================================================
# 3) BAŞLIK-BAZLI HIZLI ELEME
#    Başlıkta bu ifadeler varsa → DOĞRUDAN ELEME (hiçbir kategoriye girmez)
# ==============================================================================
BASLIK_ELEME_KALIPLARI = [
    # Dava/mahkeme başlıkları
    "davası", "davasında", "davasının",
    "duruşma", "duruşmada",
    "sanığın", "sanık", "sanıkların",
    "mahkemesi", "mahkemede",
    "iddianame",
    # Siyaset/kurumsal
    "başkan adayı", "adaylığını",
    "mecliste", "meclis toplantısı",
    "milletvekili", "basın açıklaması",
    # suç haberleri (olay türümüz değil)
    "nezarethane", "gözaltı", "gözaltına",
    "iddiası", "iddiaları",
    "tutuklandı", "tutuklama kararı",
]


# ==============================================================================
# 4) KATEGORİ ANAHTAR KELİMELERİ ve AĞIRLIKLARI
# ==============================================================================
KATEGORI_ANAHTAR_KELIMELER = {
    "Trafik Kazası": {
        "guclu": [
            "trafik kazası", "trafik kazasında", "zincirleme kaza",
            "feci kaza", "kaza yapan", "kazada öldü", "kazada yaralandı",
            "kafa kafaya çarpıştı", "takla attı", "takla atan",
            "trafik kazasında hayatını kaybetti", "ölümlü kaza",
            "maddi hasarlı kaza", "kazanın bilançosu",
            "kaza anı kamerada",
        ],
        "orta": [
            "kazada", "kazaya", "kazasında", "kazanın",
            "çarpışma", "çarpıştı", "çarptı",
            "devrildi", "devrilme", "takla",
            "ağır yaralı",
        ],
        "zayif": [],
        "oncelik": 1
    },
    "Yangın": {
        "guclu": [
            "yangın çıktı", "yangın söndürme", "yangın ihbarı",
            "ev yangını", "fabrika yangını", "orman yangını",
            "ot yangını", "araç yangını", "yangında hayatını kaybetti",
            "alevlere teslim", "küle döndü", "kül oldu",
            "itfaiye ekipleri söndürdü", "yangın kontrol altına alındı",
        ],
        "orta": [
            "yangında", "yangınında",
            "alev alev", "alevlere",
            "itfaiye", "söndürüldü",
            "yanarak", "tutuştu",
        ],
        "zayif": [],
        "oncelik": 2
    },
    "Hırsızlık": {
        "guclu": [
            "hırsızlık yapan", "hırsızlıktan yakalandı",
            "ev soygunu", "iş yeri soygunu", "oto hırsızlığı",
            "hırsızlık şebekesi", "çalıntı araç",
            "gasp etti", "gaspçı yakalandı", "kapkaç yapan",
            "kapkaççı yakalandı", "dolandırıcılık şebekesi",
            "hırsızlık anı kamerada", "hırsızlık çetesi",
        ],
        "orta": [
            "hırsızlık", "hırsızlıktan", "hırsız",
            "soygun", "soyan", "soyuldu",
            "gasp", "gaspa",
            "kapkaç", "kapkaççı",
            "dolandırıcılık", "dolandırıcı", "dolandırıldı",
            "çalındı", "çalınan", "çalıntı",
        ],
        "zayif": [],
        "oncelik": 3
    },
    "Elektrik Kesintisi": {
        "guclu": [
            "elektrik kesintisi", "enerji kesintisi", "elektrik kesilecek",
            "planlı kesinti", "elektrikler kesildi", "elektrikler gitti",
            "elektrik kesintileri", "elektriksiz kaldı",
            "kesintiden etkilenecek", "kesinti yapılacak",
            "saatlerce elektriksiz", "elektrik verilecek",
        ],
        "orta": [
            "trafo arızası", "elektrik arızası",
            "trafo patladı", "enerji dağıtım",
            "SEDAŞ", "sedaş",
            "karanlıkta kaldı", "jeneratör",
        ],
        "zayif": [],
        "oncelik": 4
    },
    "Kültürel Etkinlikler": {
        "guclu": [
            "festival başlıyor", "konser verecek", "sergi açıldı",
            "etkinlik düzenlendi", "tiyatro oyunu", "gösteri yapıldı",
            "müzik festivali", "film festivali", "kültür sanat",
            "sanat galerisi", "ödül töreni", "şenlik başladı",
            "karnaval yapılacak", "bayram kutlaması", "bayram etkinlikleri",
            "kültür merkezi", "halk konseri", "turnuva başladı",
        ],
        "orta": [
            "festival", "konser", "sergi",
            "tiyatro", "gösteri", "şenlik",
            "atölye çalışması", "workshop",
            "orkestra", "koro", "sahne aldı",
            "söyleşi",
        ],
        "zayif": [],
        "oncelik": 5
    }
}

# En az bu kadar puan gerekli
MIN_SCORE_THRESHOLD = 5

# Bir kategoriye girebilmek için EN AZ 1 güçlü VEYA 2 farklı orta kelime gerekli
MIN_GUCLU_MATCHES = 1
MIN_ORTA_UNIQUE_MATCHES = 2


# ==============================================================================
# SINIFLANDIRMA FONKSİYONLARI
# ==============================================================================

def _is_dava_haberi(baslik, icerik):
    """6+ farklı dava/mahkeme terimi geçiyorsa → dava haberi"""
    text = f"{baslik} {icerik}".lower()
    unique = sum(1 for kw in DAVA_KELIMELERI if kw in text)
    return unique >= DAVA_THRESHOLD


def _baslik_elenmeli(baslik):
    """Başlıkta kesin eleme kalıpları var mı?"""
    if not baslik:
        return False
    b = baslik.lower()
    return any(kalip in b for kalip in BASLIK_ELEME_KALIPLARI)


def _kategori_negatif_mi(kategori, baslik, icerik):
    """Bu kategoriye özel negatif kalıp var mı? (ör: 'yangın mağduru')"""
    text = f"{baslik} {icerik}".lower()
    for kalip in NEGATIF_KALIPLAR.get(kategori, []):
        if kalip in text:
            return True
    return False


def classify_haber(baslik, icerik):
    """
    Haber başlık ve içeriğinden türünü belirle.
    
    5 katmanlı filtreleme:
      1. Başlık hızlı eleme (dava/siyaset/suç haberleri)
      2. Dava haberi kontrolü (6+ farklı hukuki terim)
      3. Kategori-özel negatif kalıplar (yangın mağduru, temel atıldı...)
      4. Minimum güçlü/orta kelime gereksinimi
      5. Skor eşiği (MIN_SCORE_THRESHOLD = 5)
    
    Returns: (haber_turu, skor) veya (None, 0)
    """
    if not baslik:
        return None, 0

    # KATMAN 1: Başlık hızlı eleme
    if _baslik_elenmeli(baslik):
        return None, 0

    # KATMAN 2: Dava haberi kontrolü
    if _is_dava_haberi(baslik, icerik):
        return None, 0

    baslik_lower = baslik.lower()
    icerik_lower = (icerik or "").lower()

    # Başlık 3x ağırlıklı
    baslik_text = f"{baslik_lower} {baslik_lower} {baslik_lower}"
    full_text = f"{baslik_text} {icerik_lower}"

    scores = {}

    for kategori, data in KATEGORI_ANAHTAR_KELIMELER.items():
        # KATMAN 3: Kategori-özel negatif kalıp kontrolü
        if _kategori_negatif_mi(kategori, baslik, icerik):
            continue  # Bu kategoriyi tamamen atla

        score = 0
        guclu_match_count = 0
        orta_unique_count = 0

        # Güçlü kelimeler: 5 puan
        for keyword in data.get("guclu", []):
            count = full_text.count(keyword.lower())
            if count > 0:
                guclu_match_count += 1
                score += count * 5

        # Orta kelimeler: 2 puan
        for keyword in data.get("orta", []):
            count = full_text.count(keyword.lower())
            if count > 0:
                orta_unique_count += 1
                score += count * 2

        # KATMAN 4: Minimum güçlü/orta kelime gereksinimi
        # En az 1 güçlü VEYA 2 farklı orta kelime olmalı
        if guclu_match_count < MIN_GUCLU_MATCHES and orta_unique_count < MIN_ORTA_UNIQUE_MATCHES:
            continue  # Yeterli kanıt yok

        # KATMAN 5: Skor eşiği
        if score >= MIN_SCORE_THRESHOLD:
            scores[kategori] = score

    if not scores:
        return None, 0

    # En yüksek skorlu kategoriyi bul
    max_score = max(scores.values())
    candidates = [k for k, v in scores.items() if v == max_score]

    if len(candidates) == 1:
        return candidates[0], max_score

    # Birden fazla eşit skor → öncelik sırasına göre
    candidates.sort(key=lambda k: KATEGORI_ANAHTAR_KELIMELER[k]["oncelik"])
    return candidates[0], max_score

