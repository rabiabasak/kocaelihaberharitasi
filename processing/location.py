"""Haber metninden konum bilgisi çıkarma modülü - Akıllı konum doğrulama (v2)"""

import re
import config


# Kocaeli ilçeleri ve yazım varyantları
ILCE_PATTERNS = {
    "İzmit": ["İzmit", "Izmit", "izmit"],
    "Gebze": ["Gebze", "gebze"],
    "Darıca": ["Darıca", "darıca"],
    "Çayırova": ["Çayırova", "çayırova", "Cayırova"],
    "Dilovası": ["Dilovası", "dilovası", "Dilovas"],
    "Gölcük": ["Gölcük", "gölcük", "Golcük"],
    "Kandıra": ["Kandıra", "kandıra"],
    "Karamürsel": ["Karamürsel", "karamürsel"],
    "Kartepe": ["Kartepe", "kartepe"],
    "Körfez": ["Körfez", "körfez", "Korfez"],
    "Derince": ["Derince", "derince"],
    "Başiskele": ["Başiskele", "başiskele", "Basiskele"],
}

# Unvan kalıpları - ilçe adı bu kalıplarla birlikte geçiyorsa olay konumu DEĞİLDİR
UNVAN_PATTERNS = [
    "Belediye Başkanı",
    "belediye başkanı",
    "Belediye Başkan Adayı",
    "belediye başkan adayı",
    "Belediye Başkan Yardımcısı",
    "belediye başkan yardımcısı",
    "Belediyesi",
    "belediyesi",
    "Valisi",
    "valisi",
    "Vali",
    "vali",
    "Kaymakamı",
    "kaymakamı",
    "Kaymakam",
    "kaymakam",
    "Müdürü",
    "müdürü",
    "Müdürlüğü",
    "müdürlüğü",
    "Başkanı",
    "başkanı",
    "Milletvekili",
    "milletvekili",
    "Emniyet Müdürü",
    "emniyet müdürü",
    "İl Müdürü",
    "il müdürü",
    "İlçe Başkanı",
    "ilçe başkanı",
    "Cumhuriyet Başsavcısı",
    "cumhuriyet başsavcısı",
    "Ağır Ceza Mahkemesi",
    "ağır ceza mahkemesi",
    "Adliyesi",
    "adliyesi",
    "Savcılığı",
    "savcılığı",
]

# Olay fiilleri - bu fiillerle birlikte geçen ilçe adı olay konumudur
OLAY_FIILLERI = [
    "kaza yaptı",
    "kaza yapıldı",
    "kaza meydana geldi",
    "kaza oldu",
    "yangın çıktı",
    "yangın söndürüldü",
    "yangın kontrol altına alındı",
    "yaralandı",
    "yaralı",
    "hayatını kaybetti",
    "öldü",
    "can verdi",
    "yakalandı",
    "tutuklandı",
    "gözaltına alındı",
    "hırsızlık yapıldı",
    "soyuldu",
    "gasp edildi",
    "kesildi",
    "kesilecek",
    "kesintisi",
    "çıktı",
    "meydana geldi",
    "oldu",
    "gerçekleşti",
    "düzenlendi",
    "yapıldı",
    "başladı",
    "devrildi",
    "çarpıştı",
    "çarptı",
    "takla attı",
]

# Konum belirten regex kalıpları
KONUM_PATTERNS = [
    # Mahalle + ilçe bileşik kalıpları
    r"([A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+Mahallesi)[\s,]+([A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3})\s+[İiIı]lçesi",
    r"([A-ZÇĞİÖŞÜ][\wçğıöşü]+)\s+[İiIı]lçesi[\s,]+([A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+Mahallesi)",
    r"([A-ZÇĞİÖŞÜ][\wçğıöşü]+)\s+[İiIı]lçesi\s+([A-ZÇĞİÖŞÜ][\wçğıöşü]+\s+Mahallesi)",
    
    # Mahalle + cadde birleşik adres
    r"([A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+Mahallesi\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+Caddesi(?:nde|ne|ni|nin)?)",
    
    # Mahalle + sokak birleşik adres
    r"([A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+Mahallesi\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+Sokak(?:ta|te|tı|ti)?)",
    
    # Mahalle + bulvar birleşik adres
    r"([A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+Mahallesi\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+Bulvarı(?:nda|na|nı|nın)?)",
    
    # Sadece Mahalle
    r"([A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+Mahallesi)",
    r"([A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+Mah\.)",
    
    # Sadece Cadde
    r"([A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+Caddesi(?:nde|ne|ni|nin)?)",
    r"([A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+Cad\.)",
    
    # Sadece Sokak
    r"([A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+Sokak(?:ta|te|tı|ti)?)",
    r"([A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+Sok\.)",
    
    # Sadece Bulvar
    r"([A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+Bulvarı(?:nda|na|nı|nın)?)",
    r"([A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+Bulv\.)",
    
    # Mevki, Sanayi, Otoyol kalıpları
    r"([A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+[Mm]evki[i]?)",
    r"([A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+[Ss]anayi\s+[Bb]ölgesi)",
    r"([A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+OSB)",
    r"(D[\s-]?100(?:\s+[Kk]arayolu)?)",
    r"(E[\s-]?5(?:\s+[Kk]arayolu)?)",
    r"(TEM(?:\s+[Oo]toyolu)?)"
]

# Tek başına kalınca anlamsız olan kelimeler
NOISE_WORDS = {
    "ilçesi",
    "ilçe",
    "ilçesinde",
    "ilçelerinde",
    "ilçesine",
    "mevkii",
    "mevki",
    "bölgesi",
    "bölge",
    "semti",
    "semt",
    "semtinde",
    "yolu",
    "yol",
    "yolunda",
    "köyü",
    "köy",
    "köyünde",
    # Yön/konum kelimeleri
    "alt",
    "üst",
    "üzeri",
    "yan",
    "ön",
    "arka",
    "karşı",
    "yakın",
    "bitişik",
    "altında",
    "üstünde",
    "yanında",
    "önünde",
    "arkasında",
    "karşısında",
    # Adres kelimeleri
    "adres",
    "adresi",
    "adresinde",
    "adresindeki",
    # Bağlaç ve ekler
    "ve",
    "ile",
    "de",
    "da",
    "ki",
    "bir",
    "bu",
    "şu",
    "olan",
    "ise",
    "için",
    "olarak",
    "olan",
    "gibi",
    "kadar",
    "den",
    "dan",
    "kocaeli",
    "türkiye",
}

# Parça sonundaki temizlenecek bağlaçlar (regex pattern)
TRAILING_BAGLAC_PATTERN = re.compile(
    r"\s+(ve|ile|de|da|ki|bir|bu|şu|olan|ise|için)$", re.IGNORECASE
)


def _is_street_name_usage(text, variant):
    text_lower = text.lower()
    variant_lower = variant.lower()

    return (
        re.search(
            rf"\b{re.escape(variant_lower)}\s+"
            r"(caddesi|cad\.|sokak|sok\.|bulvarı|bulv\.|karayolu|otoyolu)"
            r"(?:[a-zçğıöşü’']*)?\b",
            text_lower,
        )
        is not None
    )


def extract_ilce(text):
    """Metinden ilk bulunan Kocaeli ilçesini çıkar"""
    if not text:
        return None

    for ilce, variants in ILCE_PATTERNS.items():
        for variant in variants:
            if _is_street_name_usage(text, variant):
                continue

            if re.search(rf"\b{re.escape(variant)}\b", text, re.IGNORECASE):
                return ilce

    return None


def extract_all_ilceler(text):
    """Metinden TÜM Kocaeli ilçelerini çıkar (birden fazla ilçe geçebilir)"""
    if not text:
        return []

    found = []
    for ilce, variants in ILCE_PATTERNS.items():
        for variant in variants:
            if _is_street_name_usage(text, variant):
                continue

            if re.search(rf"\b{re.escape(variant)}\b", text, re.IGNORECASE):
                if ilce not in found:
                    found.append(ilce)
                break

    return found


def _is_ilce_in_unvan(text, ilce):
    """
    İlçe adının metinde bir unvan/resmi makam bağlamında geçip geçmediğini kontrol et.
    Örn: 'İzmit Belediye Başkanı' → True (olay konumu değil)
    Örn: 'İzmit'te kaza meydana geldi' → False (olay konumu)
    """
    if not text or not ilce:
        return False

    variants = ILCE_PATTERNS.get(ilce, [ilce])

    for variant in variants:
        for unvan in UNVAN_PATTERNS:
            # İlçe adından SONRA unvan geliyorsa
            pattern_after = f"{variant}\\s+{re.escape(unvan)}"
            if re.search(pattern_after, text, re.IGNORECASE):
                return True
            # İlçe adından ÖNCE unvan geliyorsa
            pattern_before = f"{re.escape(unvan)}\\s+{variant}"
            if re.search(pattern_before, text, re.IGNORECASE):
                return True

    return False


def _ilce_has_event_verb(text, ilce):
    """
    İlçe adının bir olay fiiliyle aynı cümlede geçip geçmediğini kontrol et.
    Aynı cümlede hem ilçe hem olay fiili varsa, bu ilçe olay konumu olarak güçlenir.
    """
    if not text or not ilce:
        return False

    # Cümlelere ayır (nokta, ünlem, soru işareti ile)
    sentences = re.split(r"[.!?]+", text)
    variants = ILCE_PATTERNS.get(ilce, [ilce])

    for sentence in sentences:
        # İlçe bu cümlede geçiyor mu?
        ilce_found = any(v in sentence for v in variants)
        if not ilce_found:
            continue

        # Olay fiili de bu cümlede geçiyor mu?
        sentence_lower = sentence.lower()
        for fiil in OLAY_FIILLERI:
            if fiil in sentence_lower:
                return True

    return False


def extract_location_details(text):
    """Metinden detaylı konum bilgisi çıkar (mahalle, sokak vb.)"""
    if not text:
        return []

    details = []
    for pattern in KONUM_PATTERNS:
        matches = re.findall(pattern, text)
        for match in matches:
            if isinstance(match, tuple):
                for m in match:
                    if len(m) > 2:
                        cleaned = _clean_detail(m)
                        if cleaned:
                            details.append(cleaned)
            elif len(match) > 2:
                cleaned = _clean_detail(match)
                if cleaned:
                    details.append(cleaned)

    # Tekrar edenleri kaldır, sırayı koru
    seen = set()
    unique_details = []
    for d in details:
        d_clean = d.strip()
        if d_clean.lower() not in seen and d_clean:
            seen.add(d_clean.lower())
            unique_details.append(d_clean)

    return unique_details


def _clean_detail(detail):
    """
    Tek bir konum detayını temizle.
    'mahalle ve' -> None (anlamsız)
    'Yahya Kaptan' -> 'Yahya Kaptan' (anlamlı)
    """
    d = detail.strip()

    # Birleşik yazılmış kelimeleri ayır
    d = re.sub(r"([a-zçğıöşü])([A-ZÇĞİÖŞÜ])", r"\1 \2", d)

    # Mahallesi/Caddesi/Sokak/Bulvarı/ilçesi gibi ekler bitişik geldiyse ayır
    d = re.sub(
        r"([A-Za-zÇĞİÖŞÜçğıöşü]+)(Mahallesi|Caddesi|Sokak|Bulvarı|Bulv\.|Cad\.|Mah\.|ilçesi|İlçesi|ilçe|İlçe)",
        r"\1 \2",
        d,
    )

    # Fazla boşlukları toparla
    d = re.sub(r"\s+", " ", d).strip()

    # Boş veya çok kısa
    if not d or len(d) < 2:
        return None

    # Sadece sayı
    if d.isdigit():
        return None

    # Tek kelime ve noise listesinde
    if d.lower() in NOISE_WORDS:
        return None

    # prefix noise temizle
    prefixes_to_strip = ["ilçe ", "İlçe ", "mahalle ", "Mahalle ", "adres ", "Adres "]
    for prefix in prefixes_to_strip:
        if d.startswith(prefix):
            d = d[len(prefix) :].strip()

    # Sondaki bağlaçları regex ile temizle
    d = TRAILING_BAGLAC_PATTERN.sub("", d).strip()

    # Kelime kelime temizle
    words = d.split()
    clean_words = [w for w in words if w.lower() not in NOISE_WORDS]

    if not clean_words:
        return None

    result = " ".join(clean_words).strip()

    # Eğer cadde/sokak/bulvar içinde başta mahalle parçası kaldıysa temizle
    if any(
        x in result.lower()
        for x in ["caddesi", "sokak", "bulvarı", "karayolu", "otoyolu"]
    ):
        result = re.sub(
            r"^[A-ZÇĞİÖŞÜ][\wçğıöşü]+(?:\s+[A-ZÇĞİÖŞÜ][\wçğıöşü]+){0,3}\s+[Mm]ahallesi\s+",
            "",
            result,
        ).strip()

    # Temizleme sonrası tekrar birleşik yazım kalmışsa bir kez daha ayır
    result = re.sub(r"([a-zçğıöşü])([A-ZÇĞİÖŞÜ])", r"\1 \2", result)
    result = re.sub(
        r"([A-Za-zÇĞİÖŞÜçğıöşü]+)(Mahallesi|Caddesi|Sokak|Bulvarı|Bulv\.|Cad\.|Mah\.|ilçesi|İlçesi|ilçe|İlçe)",
        r"\1 \2",
        result,
    )
    result = re.sub(r"\s+", " ", result).strip()

    # Sondaki bağlaçları bir kez daha temizle (kelime bazlı temizlemeden sonra)
    result = TRAILING_BAGLAC_PATTERN.sub("", result).strip()

    # Tek başına kalan anlamsız adres parçalarını ele
    generic_fragments = {
        "sokak",
        "sok.",
        "cadde",
        "caddesi",
        "cad.",
        "bulvar",
        "bulvarı",
        "bulv.",
        "mahallesi",
        "mah.",
        "yol",
        "yolu",
        "karayolu",
        "otoyolu",
    }

    if result.lower() in generic_fragments:
        return None

    # İlçe ifadesi detay alanında görünmesin
    if "ilçesi" in result.lower() or result.lower().endswith(" ilçe"):
        return None

    # Temizlemeden sonra çok kısa kaldıysa
    if len(result) < 2:
        return None

    # Sonuç bir ilçe adıysa detay olarak ekleme (ilçe ayrı ekleniyor)
    for ilce_name in ILCE_PATTERNS:
        if result.lower() == ilce_name.lower():
            return None

    # Aynı kelime tekrarını engelle
    words = result.split()
    if len(words) >= 2 and words[0].lower() == words[1].lower():
        result = " ".join(words[1:])

    # Mahalle / Cadde / Sokak kelimesi varsa ASLA silme
    if any(x in result.lower() for x in ["mahallesi", "caddesi", "sokak", "bulvarı"]):
        return result

    result = re.sub(r"\bCaddesinde\b", "Caddesi", result, flags=re.IGNORECASE)
    result = re.sub(r"\bSokakta\b", "Sokak", result, flags=re.IGNORECASE)
    result = re.sub(r"\bBulvarında\b", "Bulvarı", result, flags=re.IGNORECASE)

    return result


def build_location_text_for_ilce(text, target_ilce):
    """
    Belirli bir ilçe için geocoding konum stringi oluştur.
    Returns: konum_text string veya None
    """
    if not text:
        return None

    details = extract_location_details(text)

    # Tekrar eden / iç içe geçen detayları temizle
    clean_details = []
    seen = set()

    for detail in details:
        cleaned = _clean_detail(detail)
        if not cleaned:
            continue

        lower_cleaned = cleaned.lower()

        # Aynı şeyin birebir tekrarını alma
        if lower_cleaned in seen:
            continue

        # Eğer bu detay, mevcut daha uzun bir detayın içindeyse alma
        if any(lower_cleaned in existing.lower() for existing in clean_details):
            continue

        # Eğer mevcut detaylardan biri bunun içindeyse, onu sil
        clean_details = [
            existing
            for existing in clean_details
            if existing.lower() not in lower_cleaned
        ]

        clean_details.append(cleaned)
        seen.add(lower_cleaned)

    # En fazla ilk 2 detay yeterli
    clean_details = clean_details[:2]

    # Eğer hem mahalle hem de cadde/sokak/bulvar varsa tek adres halinde birleştir
    mahalle = None
    yol = None

    for d in clean_details:
        dl = d.lower()
        if "mahallesi" in dl and mahalle is None:
            mahalle = d
        elif (
            any(x in dl for x in ["caddesi", "caddesinde", "sokak", "bulvarı"])
            and yol is None
        ):
            yol = d

    if mahalle and yol:
        clean_details = [f"{mahalle} {yol}"]

    parts = []
    if clean_details:
        parts.extend(clean_details)
    if target_ilce:
        parts.append(target_ilce)
    parts.append("Kocaeli")

    return ", ".join(parts)


def _ilceler_are_listed_together(text, ilceler):
    """
    İlçelerin bir listeleme kalıbı içinde geçip geçmediğini kontrol et.
    Örn: "Derince, İzmit ve Körfez'de kesinti" → True
    "Gebze mahkemesinde... Dilovası'nda yangın" → False
    """
    if len(ilceler) < 2:
        return False

    # İlçe isimlerinin metin içindeki pozisyonlarını bul
    positions = []
    for ilce in ilceler:
        for variant in ILCE_PATTERNS.get(ilce, [ilce]):
            pos = text.find(variant)
            if pos >= 0:
                positions.append(pos)
                break

    if len(positions) < 2:
        return False

    positions.sort()

    # İlçeler birbirine yakınsa (200 karakter içinde) listeleme olabilir
    max_gap = max(positions[i + 1] - positions[i] for i in range(len(positions) - 1))
    if max_gap > 200:
        return False

    # Aradaki metinde listeleme kalıpları var mı?
    start = positions[0]
    end = positions[-1] + 20
    between = text[start:end].lower()

    listing_patterns = [" ve ", ", ", " ile ", " ilçelerinde", " ilçesinde"]
    return any(p in between for p in listing_patterns)


def _find_best_single_location(baslik, icerik, ilceler):
    """
    Birden fazla ilçeden en spesifik konumu seç.
    Akıllı seçim: unvan bağlamındaki ilçeleri ele, olay fiiline yakın ilçeleri tercih et.
    """
    combined_text = f"{baslik} {icerik}"

    # 1) Sondaki # etiket/parça bilgisinden ilçe yakala
    if "#" in combined_text:
        tag_part = combined_text.split("#")[-1]
        tokens = re.split(r"[,;\n]+", tag_part)

        for token in tokens:
            token_clean = token.strip().lower()

            for ilce, variants in ILCE_PATTERNS.items():
                all_variants = [ilce] + variants
                if any(token_clean == v.lower() for v in all_variants):
                    return [(f"{ilce}, Kocaeli", ilce)]

    # 2) Güçlü açık konum varsa önce onu kullan
    strong_keywords = [
        "Bulvarı",
        "Caddesi",
        "Sokak",
        "Mahallesi",
        "Millet Bahçesi",
        "Meydanı",
    ]
    detaylar = extract_location_details(combined_text)

    for detay in detaylar:
        if any(kelime in detay for kelime in strong_keywords):
            for ilce in ilceler:
                ilce_variants = ILCE_PATTERNS.get(ilce, [ilce])

                for sentence in re.split(r"[.!?]+", combined_text):
                    if detay in sentence and any(v in sentence for v in ilce_variants):
                        return [(f"{detay}, {ilce}, Kocaeli", ilce)]

    best_konum = None
    best_ilce = None
    best_priority = -1  # Yüksek = daha iyi

    for ilce in ilceler:
        # Unvan kontrolü: ilçe sadece bir unvanda geçiyorsa atla
        if _is_ilce_in_unvan(combined_text, ilce):
            # Bu ilçede olay fiili de geçmiyor mu kontrol et
            if not _ilce_has_event_verb(combined_text, ilce):
                continue  # Bu ilçe sadece unvanda geçiyor, atla

        # Öncelik hesapla
        priority = 0

        # Olay fiili ile birlikte geçiyorsa yüksek öncelik
        if _ilce_has_event_verb(combined_text, ilce):
            priority += 10

        # Aynı cümlede ilçe + olay fiili varsa ekstra güçlü boost
        sentences = re.split(r"[.!?]+", combined_text)
        ilce_sentence_match = False
        for sentence in sentences:
            if any(v in sentence for v in ILCE_PATTERNS.get(ilce, [ilce])) and any(
                fiil in sentence.lower() for fiil in OLAY_FIILLERI
            ):
                ilce_sentence_match = True
                break

        if ilce_sentence_match:
            priority += 15
        else:
            priority -= 5

        # Başlıkta geçiyorsa ekstra öncelik
        if any(v in baslik for v in ILCE_PATTERNS.get(ilce, [ilce])):
            priority += 15

        konum_text = build_location_text_for_ilce(baslik, ilce)
        detail_count = 0

        if konum_text and konum_text != f"{ilce}, Kocaeli":
            detail_count = konum_text.count(",")
            priority += detail_count
        else:
            konum_text = build_location_text_for_ilce(icerik, ilce)
            if konum_text:
                detail_count = konum_text.count(",")
                priority += detail_count

        if konum_text and priority > best_priority:
            best_priority = priority
            best_konum = konum_text
            best_ilce = ilce

    if best_konum:
        return [(best_konum, best_ilce)]

    # Fallback: ilk ilçeyi kullan (unvan filtresi geçtiyse)
    for ilce in ilceler:
        if not _is_ilce_in_unvan(f"{baslik} {icerik}", ilce):
            return [(f"{ilce}, Kocaeli", ilce)]

    # Hepsi unvan bağlamındaysa boş dön
    return []


def extract_all_locations_from_text(baslik, icerik):
    """
    Başlık ve içerikten konum çıkar.

    Akıllı çoklu-ilçe mantığı:
    - İlçeler bir listeleme kalıbında geçiyorsa (ör: "Derince, İzmit ve Körfez'de")
      → Her ilçe için ayrı marker
    - İlçeler farklı bağlamlarda geçiyorsa (ör: mahkeme Gebze'de, olay Dilovası'nda)
      → Sadece en spesifik konumu kullan

    Akıllı konum doğrulama:
    - İlçe adı sadece unvanda geçiyorsa (ör: "İzmit Belediye Başkanı") olay konumu olarak alınmaz
    - Olay fiili geçen cümledeki ilçelere öncelik verilir

    Returns: list of (konum_text, ilce) tuples
    """
    combined_text = f"{baslik} {icerik}"

    # Tüm ilçeleri bul
    ilceler = extract_all_ilceler(combined_text)

    if not ilceler:
        # İlçe bulunamadı ama Kocaeli geçiyorsa
        if "Kocaeli" in combined_text or "kocaeli" in combined_text:
            details = extract_location_details(combined_text)
            clean = [_clean_detail(d) for d in details[:3]]
            clean = [c for c in clean if c]
            if clean:
                konum_text = ", ".join(clean + ["Kocaeli"])
                return [(konum_text, None)]
            return [("Kocaeli", None)]
        return []

    # Unvan filtresi: sadece unvanda geçen ilçeleri çıkar
    valid_ilceler = []
    for ilce in ilceler:
        if _is_ilce_in_unvan(combined_text, ilce):
            # Unvanda geçiyor ama aynı zamanda olay fiiliyle de geçiyor mu?
            if _ilce_has_event_verb(combined_text, ilce):
                valid_ilceler.append(ilce)
            # else: sadece unvanda geçiyor, olay konumu değil
        else:
            valid_ilceler.append(ilce)

    if not valid_ilceler:
        # Tüm ilçeler unvan bağlamında → konum yok
        return []

    ilceler = valid_ilceler

    # Tek ilçe → direkt kullan
    if len(ilceler) == 1:
        ilce = ilceler[0]
        konum_text = build_location_text_for_ilce(baslik, ilce)
        if not konum_text or konum_text == f"{ilce}, Kocaeli":
            konum_text2 = build_location_text_for_ilce(icerik, ilce)
            if konum_text2:
                konum_text = konum_text2
        if konum_text:
            return [(konum_text, ilce)]
        return [(f"{ilce}, Kocaeli", ilce)]

    # Birden fazla ilçe → listeleme mi yoksa farklı bağlam mı?
    if _ilceler_are_listed_together(combined_text, ilceler):
        # İlçeler birlikte listelenmiş → her biri için marker
        results = []
        for ilce in ilceler:
            konum_text = build_location_text_for_ilce(baslik, ilce)
            if not konum_text or konum_text == f"{ilce}, Kocaeli":
                konum_text2 = build_location_text_for_ilce(icerik, ilce)
                if konum_text2:
                    konum_text = konum_text2
            if konum_text:
                results.append((konum_text, ilce))
        if results:
            return results

    # İlçeler farklı bağlamlarda → en spesifik konumu seç
    return _find_best_single_location(baslik, icerik, ilceler)
