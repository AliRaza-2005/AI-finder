import httpx
import re
from typing import Dict, Any, Optional

try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False


class WebExtractor:
    def __init__(self, timeout: float = 8.0):
        self.client = httpx.Client(
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9"
            },
            timeout=timeout,
            follow_redirects=True
        )

    def close(self):
        if hasattr(self, "client") and self.client:
            self.client.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


    def fetch_page_text(self, url: str) -> Dict[str, Any]:
        """Fetches page content safely without executing JS."""
        result = {
            "url": url,
            "title": "",
            "text": "",
            "pricing_text": "",
            "success": False,
            "status_code": 0
        }
        try:
            response = self.client.get(url)
            result["status_code"] = response.status_code
            if response.status_code == 200:
                if HAS_BS4:
                    soup = BeautifulSoup(response.text, "html.parser")
                    for elem in soup(["script", "style", "nav", "footer", "noscript", "svg", "iframe"]):
                        elem.extract()
                    title_elem = soup.find("title")
                    result["title"] = title_elem.get_text(strip=True) if title_elem else ""
                    text_content = soup.get_text(separator=" ", strip=True)
                    text_content = re.sub(r'\s+', ' ', text_content)
                    result["text"] = text_content[:15000]

                    pricing_sections = []
                    for elem in soup.find_all(re.compile(r'div|section|table|article'), class_=re.compile(r'price|pricing|tier|plan|free', re.I)):
                        pricing_sections.append(elem.get_text(separator=" ", strip=True))
                    
                    if pricing_sections:
                        result["pricing_text"] = " ".join(pricing_sections)[:5000]
                    else:
                        result["pricing_text"] = text_content[:5000]
                else:
                    # Regex fallback
                    raw_html = response.text
                    clean_text = re.sub(r'<(script|style|svg|iframe).*?>.*?</\1>', '', raw_html, flags=re.DOTALL | re.I)
                    clean_text = re.sub(r'<.*?>', ' ', clean_text)
                    clean_text = re.sub(r'\s+', ' ', clean_text).strip()
                    result["text"] = clean_text[:15000]
                    result["pricing_text"] = clean_text[:5000]

                result["success"] = True
        except Exception as e:
            result["text"] = f"Failed to fetch: {str(e)}"
        
        return result
