"""Metin benzerliği analizi ve Embedding tabanlı prototip sınıflandırma"""

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import config
import re

# Model global olarak yüklenir (performans için)
_model = None

# ==================== PROTOTİP CÜMLELERİ ====================
# Her kategori ve siyaset eleme için temsili cümleler

PROTOTYPE_SENTENCES = {
    "Trafik Kazası": [
        "İzmit'te trafik kazası meydana geldi, yaralılar hastaneye kaldırıldı",
        "Gebze'de zincirleme kaza, 3 araç birbirine girdi",
        "Kocaeli'de feci kaza, otomobil takla attı",
        "D-100 karayolunda trafik kazası, 2 kişi hayatını kaybetti",
        "Otobüs ile kamyon çarpıştı, çok sayıda yaralı var",
    ],
    "Yangın": [
        "Kocaeli'de büyük yangın çıktı, itfaiye müdahale ediyor",
        "İzmit'te ev yangını, 3 katlı bina alevlere teslim oldu",
        "Gebze'de fabrika yangını söndürüldü",
        "Orman yangını kontrol altına alındı",
        "Araç yangınında sürücü son anda kurtarıldı",
    ],
    "Hırsızlık": [
        "Evden hırsızlık yapan şüpheli yakalandı",
        "İzmit'te oto hırsızlığı çetesi çökertildi",
        "Gebze'de iş yeri soygunu, gaspcı kaçtı",
        "Kocaeli'de kapkaç yapan şüpheli tutuklandı",
        "Dolandırıcılık şebekesi operasyonla çökertildi",
    ],
    "Elektrik Kesintisi": [
        "İzmit'te saatlerce elektrik kesintisi yaşandı",
        "Kocaeli'de planlı elektrik kesintisi yapılacak",
        "Gebze ve Darıca'da elektrikler kesildi",
        "Trafo arızası nedeniyle mahalleler karanlıkta kaldı",
        "SEDAŞ duyurdu, elektrik kesintisi uygulanacak",
    ],
    "Kültürel Etkinlikler": [
        "Kocaeli'de konser ve festival düzenlendi, binlerce kişi katıldı",
        "İzmit'te sergi açıldı, sanat severler akın etti",
        "Gebze'de tiyatro oyunu sahnelendi",
        "Büyükşehir'in kültür etkinlikleri başladı",
        "Açık hava konserinde ünlü sanatçı sahne aldı",
    ],
    "siyaset": [
        "Belediye başkan adayı vaatlerini açıkladı",
        "Meclis toplantısında bütçe tartışıldı",
        "Milletvekili basın açıklaması yaptı",
        "Parti kongresi düzenlendi, yeni başkan seçildi",
        "Belediye başkanı projeleri tanıttı, eleştirilere yanıt verdi",
        "Seçim kampanyası başladı, adaylar meydanlarda",
        "İzmit Belediye Başkanı ziyarette bulundu",
        "Kocaeli milletvekili gündem değerlendirmesi yaptı",
        "Muhalefet partisi eleştirilerini sıraladı",
        "Belediye meclisi kararları açıklandı",
    ],
}

# Prototip embeddingleri cache (lazy-load)
_prototype_embeddings = None
_prototype_labels = None

# Siyaset prototip benzerlik eşiği
POLITICS_SIMILARITY_THRESHOLD = 0.45


def _get_model():
    """Sentence transformer modelini lazy-load et"""
    global _model
    if _model is None:
        print("Benzerlik modeli yükleniyor...")
        _model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
        print("Model yüklendi.")
    return _model


def _get_prototype_embeddings():
    """Prototip cümlelerin embeddinglerini lazy-load et"""
    global _prototype_embeddings, _prototype_labels
    if _prototype_embeddings is None:
        model = _get_model()
        all_sentences = []
        labels = []
        for category, sentences in PROTOTYPE_SENTENCES.items():
            for sentence in sentences:
                all_sentences.append(sentence)
                labels.append(category)
        _prototype_embeddings = model.encode(all_sentences, convert_to_numpy=True)
        _prototype_labels = labels
        print(f"Prototip embeddingleri hesaplandı ({len(labels)} cümle)")
    return _prototype_embeddings, _prototype_labels


def compute_embedding(text):
    """Tek bir metin için embedding hesapla"""
    model = _get_model()
    embedding = model.encode([text], convert_to_numpy=True)
    return embedding[0]


def compute_similarity(text1, text2):
    """İki metin arasındaki cosine benzerliğini hesapla"""
    model = _get_model()
    embeddings = model.encode([text1, text2], convert_to_numpy=True)
    similarity = cosine_similarity([embeddings[0]], [embeddings[1]])[0][0]
    return float(similarity)


def classify_by_prototype(baslik, icerik):
    """
    Embedding tabanlı prototip sınıflandırma.

    Haber metnini tüm kategori prototipleriyle karşılaştırır.
    Siyaset prototibine olan benzerlik en yüksekse ve eşiği aşıyorsa
    'siyaset' döndürür (haberin elenmesi gerektiği anlamına gelir).

    Returns:
        'siyaset' → haber elenmeli
        None → embedding eleme yok, keyword sonucu kullanılabilir
    """
    model = _get_model()
    proto_embeddings, proto_labels = _get_prototype_embeddings()

    # Haber metni
    text = f"{baslik} {(icerik or '')[:500]}"
    news_embedding = model.encode([text], convert_to_numpy=True)

    # Tüm prototiplerle benzerlik hesapla
    similarities = cosine_similarity(news_embedding, proto_embeddings)[0]

    # Her kategori için ortalama benzerlik
    category_scores = {}
    category_counts = {}
    for i, label in enumerate(proto_labels):
        if label not in category_scores:
            category_scores[label] = 0.0
            category_counts[label] = 0
        category_scores[label] += similarities[i]
        category_counts[label] += 1

    # Ortalama benzerlik
    for cat in category_scores:
        category_scores[cat] /= category_counts[cat]

    # En yüksek benzerlik skorlu kategoriyi bul
    best_category = max(category_scores, key=category_scores.get)
    best_score = category_scores[best_category]

    # Siyaset kontrolü: siyaset en yüksekse VE eşiği aşıyorsa
    politics_score = category_scores.get("siyaset", 0.0)

    if best_category == "siyaset" and politics_score >= POLITICS_SIMILARITY_THRESHOLD:
        return "siyaset"

    # Siyaset en yüksek olmasa bile, olay kategorisi kazanıyorsa eşik farkına bak
    # Eğer siyaset skoru ile kazanan kategori skoru arasında çok az fark varsa
    # ve siyaset eşiğini aşıyorsa yine ele
    if (
        politics_score >= POLITICS_SIMILARITY_THRESHOLD
        and best_category != "siyaset"
        and politics_score > best_score - 0.05
    ):
        return "siyaset"

    return None


def normalize_similarity_text(baslik, icerik):
    text = f"{baslik} {icerik or ''}"

    # Küçük harfe çevir
    text = text.lower()

    # Tarih ve saat parçalarını temizle
    text = re.sub(r"\b\d{1,2}\s+\w+\s+\d{4}\b", " ", text)
    text = re.sub(r"\b\d{1,2}:\d{2}\b", " ", text)

    # Çoklu boşlukları temizle
    text = re.sub(r"\s+", " ", text).strip()

    # İlk 500 karakter yeterli
    return text[:500]


def find_similar_news(new_baslik, new_icerik, existing_haberler, threshold=None):
    """
    Yeni haberin mevcut haberlerle benzerliğini kontrol et.

    Args:
        new_baslik: Yeni haberin başlığı
        new_icerik: Yeni haberin içeriği
        existing_haberler: Mevcut haberler listesi [{_id, baslik, icerik, kaynaklar}, ...]
        threshold: Benzerlik eşiği (varsayılan: config'den)

    Returns:
        Benzer haber bulunursa haber dict, bulunamazsa None
    """
    if threshold is None:
        threshold = config.SIMILARITY_THRESHOLD

    if not existing_haberler:
        return None

    model = _get_model()

    # Yeni haber metni
    new_text = normalize_similarity_text(new_baslik, new_icerik)
    new_embedding = model.encode([new_text], convert_to_numpy=True)

    # Mevcut haberlerin metinlerini hazırla
    existing_texts = []
    for h in existing_haberler:
        text = normalize_similarity_text(h.get("baslik", ""), h.get("icerik", ""))
        existing_texts.append(text)

    if not existing_texts:
        return None

    # Tüm mevcut haberlerin embeddinglerini hesapla
    existing_embeddings = model.encode(existing_texts, convert_to_numpy=True)

    # Cosine similarity hesapla
    similarities = cosine_similarity(new_embedding, existing_embeddings)[0]

    # En yüksek benzerliği bul
    max_idx = np.argmax(similarities)
    max_sim = similarities[max_idx]

    if max_sim >= threshold:
        return existing_haberler[max_idx]

    return None
