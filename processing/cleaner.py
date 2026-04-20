"""Veri temizleme ve ön işleme modülü"""
import re
import unicodedata
from bs4 import BeautifulSoup


def clean_html(text):
    """HTML taglerini temizle"""
    if not text:
        return ""
    soup = BeautifulSoup(text, "html.parser")
    # Script ve style etiketlerini kaldır
    for tag in soup(["script", "style", "iframe", "noscript"]):
        tag.decompose()
    cleaned = soup.get_text(separator=" ")
    return cleaned


def normalize_text(text):
    """Metin normalizasyonu: boşluklar, özel karakterler, unicode"""
    if not text:
        return ""
    # Unicode normalizasyonu
    text = unicodedata.normalize("NFKC", text)
    # Birden fazla boşluğu teke indir
    text = re.sub(r'\s+', ' ', text)
    # Satır başı ve sonu boşlukları temizle
    text = text.strip()
    return text


def remove_special_chars(text):
    """Gereksiz özel karakterleri temizle (Türkçe karakterleri koru)"""
    if not text:
        return ""
    # Türkçe karakterleri, harfleri, rakamları, temel noktalama işaretlerini koru
    text = re.sub(r'[^\w\s.,;:!?\'\"()\-/çÇğĞıİöÖşŞüÜ]', ' ', text)
    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def remove_ads(text):
    """Reklam ve alakasız içerik kalıplarını temizle"""
    if not text:
        return ""
    # Yaygın reklam kalıpları
    ad_patterns = [
        r'(?i)reklam\s*alanı',
        r'(?i)sponsorlu\s*içerik',
        r'(?i)devamını\s*oku',
        r'(?i)haber\s*devam\s*ediyor',
        r'(?i)paylaş\s*:\s*(facebook|twitter|whatsapp)',
        r'(?i)(facebook|twitter|instagram|youtube)\s*takip\s*et',
        r'(?i)yorum\s*yap',
        r'(?i)haberi\s*paylaş',
        r'(?i)ilgili\s*haberler',
        r'(?i)son\s*dakika\s*haberleri\s*için\s*tıklayın',
        r'(?i)google\s*news',
        r'(?i)haber\s*kaynağı\s*:',
        r'(?i)editör\s*:',
        r'(?i)etiketler\s*:.*',
        r'(?i)kaynak\s*:.*$',
    ]
    for pattern in ad_patterns:
        text = re.sub(pattern, '', text)

    text = re.sub(r'\s+', ' ', text)
    return text.strip()


def full_clean(text):
    """Tam temizleme pipeline'ı"""
    text = clean_html(text)
    text = remove_ads(text)
    text = remove_special_chars(text)
    text = normalize_text(text)
    return text
