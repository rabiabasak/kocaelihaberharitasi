"""Yeni Kocaeli haber sitesi scraper"""

import re
from scraper.base_scraper import BaseScraper


class YeniScraper(BaseScraper):
    def __init__(self):
        super().__init__(site_name="Yeni Kocaeli", base_url="https://yenikocaeli.com")

    def get_article_links(self, days=3, start_date=None, end_date=None):
        links = set()
        pages = [
            f"{self.base_url}/",
        ]

        for page_url in pages:
            try:
                html = self.fetch_page(page_url)
                if not html:
                    continue

                soup = self.parse_soup(html)

                for a_tag in soup.find_all("a", href=True):
                    href = a_tag["href"].strip()

                    # Boş link
                    if not href:
                        continue

                    # Relative URL -> absolute URL
                    if href.startswith("/"):
                        href = self.base_url + href

                    # Sadece http/https
                    if not href.startswith("http"):
                        continue

                    # Sadece gerçek haber linkleri
                    if "yenikocaeli.com/haber/" not in href:
                        continue

                    # Sosyal paylaşım / sahte / fragment linklerini ele
                    if "facebook.com" in href:
                        continue
                    if "whatsapp://" in href:
                        continue
                    if "sharer.php" in href:
                        continue
                    if "#" in href:
                        continue

                    # Query string ve fragment temizle
                    href = href.split("?")[0].split("#")[0].strip()

                    if href:
                        links.add(href)

            except Exception as e:
                print(f"[{self.site_name}] Link toplama hatası ({page_url}): {e}")

        return list(links)

    def parse_article(self, url):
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

        content_div = soup.find(
            "div",
            class_=re.compile(
                r"news[_-]?content|article[_-]?content|detail[_-]?content|content[_-]?text|post[_-]?content",
                re.I,
            ),
        )

        if not content_div:
            content_div = soup.find(
                "div",
                class_=re.compile(
                    r"news[_-]?detail|article[_-]?body|entry[_-]?content", re.I
                ),
            )

        if not content_div:
            content_div = soup.find("article")

        if content_div:
            paragraphs = content_div.find_all("p")
            if paragraphs:
                icerik = " ".join(
                    p.get_text(strip=True) for p in paragraphs if p.get_text(strip=True)
                )

        if not icerik:
            all_p = soup.find_all("p")
            texts = [
                p.get_text(strip=True)
                for p in all_p
                if len(p.get_text(strip=True)) > 50
            ]
            if texts:
                icerik = " ".join(texts[:5])

        tarih = self.extract_date(soup)

        return {"baslik": baslik, "icerik": icerik, "tarih": tarih}
