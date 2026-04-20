"""Çağdaş Kocaeli haber sitesi scraper"""
import re
from scraper.base_scraper import BaseScraper


class CagdasScraper(BaseScraper):
    def __init__(self):
        super().__init__(
            site_name="Çağdaş Kocaeli",
            base_url="https://www.cagdaskocaeli.com.tr"
        )

    def get_article_links(self, days=3, start_date=None, end_date=None):
        """Ana sayfadan ve kategori sayfalarından haber linklerini topla"""
        links = set()
        pages = [
            f"{self.base_url}/",
            f"{self.base_url}/asayis",
            f"{self.base_url}/gundem",
            f"{self.base_url}/yasam",
        ]
        for page_url in pages:
            try:
                html = self.fetch_page(page_url)
                if not html:
                    continue
                soup = self.parse_soup(html)
                for a_tag in soup.find_all("a", href=True):
                    href = a_tag["href"]
                    if "/haber/" in href or "/foto/" in href or "/video/" in href:
                        if href.startswith("/"):
                            href = self.base_url + href
                        if self.base_url in href:
                            links.add(href)
            except Exception as e:
                print(f"[{self.site_name}] Link toplama hatası ({page_url}): {e}")
        return list(links)

    def parse_article(self, url):
        """Tek bir haberi parse et"""
        html = self.fetch_page(url)
        if not html:
            return None
        soup = self.parse_soup(html)

        baslik = None
        title_tag = soup.find("h1")
        if title_tag:
            baslik = title_tag.get_text(strip=True)
        if not baslik:
            og_title = soup.find("meta", property="og:title")
            if og_title:
                baslik = og_title.get("content", "")
        if not baslik:
            return None

        icerik = ""
        og_desc = soup.find("meta", property="og:description")
        if og_desc:
            icerik = og_desc.get("content", "")

        content_div = soup.find("div", class_=re.compile(r"news[_-]?content|article[_-]?content|detail[_-]?content|content[_-]?text", re.I))
        if not content_div:
            content_div = soup.find("div", class_=re.compile(r"news[_-]?detail|article[_-]?body", re.I))
        if not content_div:
            content_div = soup.find("article")
        if content_div:
            paragraphs = content_div.find_all("p")
            if paragraphs:
                icerik = " ".join(p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True))
        if not icerik:
            all_p = soup.find_all("p")
            texts = [p.get_text(strip=True) for p in all_p if len(p.get_text(strip=True)) > 50]
            if texts:
                icerik = " ".join(texts[:5])

        tarih = self.extract_date(soup)

        return {"baslik": baslik, "icerik": icerik, "tarih": tarih}
