"""Base scraper sınıfı - Tüm scraperlar bundan türer"""
import requests
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from abc import ABC, abstractmethod
import config
import time


class BaseScraper(ABC):
    """Temel web scraper sınıfı"""

    def __init__(self, site_name, base_url):
        self.site_name = site_name
        self.base_url = base_url
        self.session = requests.Session()
        self.session.headers.update(config.REQUEST_HEADERS)

    def fetch_page(self, url, retries=3):
        """Sayfayı indir, hata durumunda tekrar dene"""
        for attempt in range(retries):
            try:
                response = self.session.get(url, timeout=config.REQUEST_TIMEOUT)
                response.raise_for_status()
                response.encoding = response.apparent_encoding or 'utf-8'
                return response.text
            except Exception as e:
                print(f"[{self.site_name}] Sayfa indirme hatası (deneme {attempt + 1}): {url} - {e}")
                if attempt < retries - 1:
                    time.sleep(2)
        return None

    def parse_soup(self, html):
        """HTML'den BeautifulSoup objesi oluştur"""
        return BeautifulSoup(html, "lxml")

    def is_within_date_range(self, article_date, days=3, start_date=None, end_date=None):
        """Haberin belirtilen tarih aralığında olup olmadığını kontrol et"""
        if not article_date:
            return True  # Tarih bulunamazsa dahil et

        if isinstance(article_date, str):
            try:
                article_date = datetime.strptime(article_date, "%Y-%m-%d")
            except ValueError:
                try:
                    article_date = datetime.strptime(article_date, "%d.%m.%Y")
                except ValueError:
                    return True

        if start_date and end_date:
            if isinstance(start_date, str):
                start_date = datetime.strptime(start_date, "%Y-%m-%d")
            if isinstance(end_date, str):
                end_date = datetime.strptime(end_date, "%Y-%m-%d")
            return start_date <= article_date <= end_date

        # Son N günlük kontrol
        cutoff = datetime.now() - timedelta(days=days)
        return article_date >= cutoff

    def parse_turkish_date(self, date_str):
        """Türkçe ve ISO tarih formatlarını parse et"""
        if not date_str:
            return None

        import re
        date_str = date_str.strip()

        # 1) ISO datetime: "2026-03-18T14:30:00+03:00" veya "2026-03-18T14:30:00Z"
        match = re.search(r'(\d{4})-(\d{1,2})-(\d{1,2})[T ]', date_str)
        if match:
            yil, ay, gun = match.groups()
            return f"{yil}-{ay.zfill(2)}-{gun.zfill(2)}"

        # 2) Sade ISO: "2026-03-18"
        match = re.search(r'(\d{4})-(\d{1,2})-(\d{1,2})', date_str)
        if match:
            yil, ay, gun = match.groups()
            return f"{yil}-{ay.zfill(2)}-{gun.zfill(2)}"

        # 3) Türkçe ay isimleri: "18 Mart 2026", "18 Mart 2026 Pazartesi"
        tr_months = {
            'ocak': '01', 'şubat': '02', 'mart': '03', 'nisan': '04',
            'mayıs': '05', 'haziran': '06', 'temmuz': '07', 'ağustos': '08',
            'eylül': '09', 'ekim': '10', 'kasım': '11', 'aralık': '12'
        }

        date_str_lower = date_str.lower().strip()
        for ay_tr, ay_num in tr_months.items():
            if ay_tr in date_str_lower:
                try:
                    # "18 Mart 2026" veya "18 Mart 2026, 14:30"
                    m = re.search(r'(\d{1,2})\s+' + ay_tr + r'\s+(\d{4})', date_str_lower)
                    if m:
                        gun = m.group(1).zfill(2)
                        yil = m.group(2)
                        return f"{yil}-{ay_num}-{gun}"
                except Exception:
                    pass

        # 4) "18.03.2026" veya "18/03/2026" veya "18.03.2026 14:30"
        match = re.search(r'(\d{1,2})[./](\d{1,2})[./](\d{4})', date_str)
        if match:
            gun, ay, yil = match.groups()
            return f"{yil}-{ay.zfill(2)}-{gun.zfill(2)}"

        return None

    def extract_date(self, soup):
        """Haberin tarihini sayfadan çıkar - çoklu strateji"""
        import re
        import json

        # 1) <time> tag - datetime attribute
        time_tag = soup.find("time")
        if time_tag:
            dt = time_tag.get("datetime", "")
            if dt:
                result = self.parse_turkish_date(dt)
                if result:
                    return result
            result = self.parse_turkish_date(time_tag.get_text())
            if result:
                return result

        # 2) Meta tag: article:published_time ve benzerleri
        for prop in ["article:published_time", "article:published", "datePublished", "og:article:published_time"]:
            meta = soup.find("meta", property=prop) or soup.find("meta", attrs={"name": prop})
            if meta and meta.get("content"):
                result = self.parse_turkish_date(meta["content"])
                if result:
                    return result

        # 3) JSON-LD script tag
        for script in soup.find_all("script", type="application/ld+json"):
            try:
                data = json.loads(script.string)
                if isinstance(data, dict):
                    for key in ["datePublished", "dateCreated"]:
                        if key in data:
                            result = self.parse_turkish_date(data[key])
                            if result:
                                return result
            except Exception:
                pass

        # 4) CSS class tabanlı arama
        date_class_pattern = re.compile(r'date|tarih|time|zaman|publish|yayın', re.I)
        for tag in soup.find_all(["span", "div", "p", "small", "em", "i"], class_=date_class_pattern):
            text = tag.get_text(strip=True)
            if text and len(text) < 80:
                result = self.parse_turkish_date(text)
                if result:
                    return result

        # 5) Metin içinde tarih pattern'ı ara (Türkçe ve DD.MM.YYYY)
        date_pattern = re.compile(
            r'\d{1,2}\s+(?:Ocak|Şubat|Mart|Nisan|Mayıs|Haziran|Temmuz|Ağustos|Eylül|Ekim|Kasım|Aralık)\s+\d{4}'
            r'|\d{1,2}[./]\d{1,2}[./]\d{4}',
            re.I
        )
        for tag in soup.find_all(["span", "div", "p", "small", "time", "em"]):
            text = tag.get_text(strip=True)
            if text and len(text) < 100:
                match = date_pattern.search(text)
                if match:
                    result = self.parse_turkish_date(match.group())
                    if result:
                        return result

        # 6) Tüm sayfa metninde tarih pattern'ı
        page_text = soup.get_text()
        matches = date_pattern.findall(page_text)
        for m in matches:
            result = self.parse_turkish_date(m)
            if result:
                return result

        # 7) Fallback: bugünün tarihi
        return datetime.now().strftime("%Y-%m-%d")

    @abstractmethod
    def get_article_links(self, days=3, start_date=None, end_date=None):
        """Haber linklerini topla - her scraper kendisi implement eder"""
        pass

    @abstractmethod
    def parse_article(self, url):
        """Tek bir haberi parse et - her scraper kendisi implement eder
        
        Returns:
            dict: {baslik, icerik, tarih, link, site_adi} veya None
        """
        pass

    def scrape(self, days=3, start_date=None, end_date=None):
        """Ana scraping fonksiyonu"""
        print(f"\n{'='*50}")
        print(f"[{self.site_name}] Scraping başlıyor...")
        print(f"{'='*50}")

        articles = []
        links = self.get_article_links(days=days, start_date=start_date, end_date=end_date)
        print(f"[{self.site_name}] {len(links)} haber linki bulundu")

        for i, link in enumerate(links):
            try:
                article = self.parse_article(link)
                if article:
                    article["site_adi"] = self.site_name
                    article["link"] = link
                    articles.append(article)
                    if (i + 1) % 5 == 0:
                        print(f"[{self.site_name}] {i + 1}/{len(links)} haber işlendi")
                time.sleep(0.5)  # Rate limiting
            except Exception as e:
                print(f"[{self.site_name}] Haber parse hatası: {link} - {e}")

        print(f"[{self.site_name}] Toplam {len(articles)} haber çekildi")
        return articles
