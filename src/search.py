import time
import urllib.parse
import re
from typing import List, Dict, Any, Optional
import httpx
try:
    from bs4 import BeautifulSoup
    HAS_BS4 = True
except ImportError:
    HAS_BS4 = False


try:
    from duckduckgo_search import DDGS
    HAS_DDGS = True
except ImportError:
    HAS_DDGS = False

class SearchProvider:
    def search(self, query: str, max_results: int = 10) -> List[Dict[str, str]]:
        raise NotImplementedError

class DuckDuckGoSearchProvider(SearchProvider):
    def __init__(self):
        self.client = httpx.Client(
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            },
            timeout=10.0,
            follow_redirects=True
        )

    def close(self):
        if hasattr(self, "client") and self.client:
            self.client.close()


    def search(self, query: str, max_results: int = 10) -> List[Dict[str, str]]:
        results = []
        
        # Method 1: Try official duckduckgo_search library if available
        if HAS_DDGS:
            try:
                with DDGS() as ddgs:
                    ddg_results = list(ddgs.text(query, max_results=max_results))
                    for r in ddg_results:
                        results.append({
                            "title": r.get("title", ""),
                            "url": r.get("href", r.get("link", "")),
                            "snippet": r.get("body", r.get("snippet", ""))
                        })
                if results:
                    return results
            except Exception as e:
                # Fallback to direct HTML scrape if DDGS fails/rate limits
                pass

        # Method 2: Fallback HTML scraper for DuckDuckGo
        try:
            url = "https://html.duckduckgo.com/html/"
            data = {"q": query}
            response = self.client.post(url, data=data)
            if response.status_code == 200:
                if HAS_BS4:
                    soup = BeautifulSoup(response.text, "html.parser")
                    for a in soup.find_all("a", class_="result__a", limit=max_results):
                        href = a.get("href", "")
                        if "uddg=" in href:
                            parsed = urllib.parse.parse_qs(urllib.parse.urlparse(href).query)
                            href = parsed.get("uddg", [href])[0]
                        
                        snippet_div = a.find_parent("div", class_="result__body")
                        snippet_text = ""
                        if snippet_div:
                            snippet_elem = snippet_div.find("a", class_="result__snippet")
                            if snippet_elem:
                                snippet_text = snippet_elem.get_text(strip=True)

                        if href and href.startswith("http"):
                            results.append({
                                "title": a.get_text(strip=True),
                                "url": href,
                                "snippet": snippet_text
                            })
                else:
                    # Regex fallback for DDG links
                    matches = re.findall(r'href="([^"]*uddg=[^"]*)"', response.text)
                    for m in matches[:max_results]:
                        parsed = urllib.parse.parse_qs(urllib.parse.urlparse(m).query)
                        target_url = parsed.get("uddg", [m])[0]
                        if target_url.startswith("http"):
                            results.append({"title": target_url, "url": target_url, "snippet": ""})

        except Exception as e:
            print(f"Search warning for '{query}': {e}")

        return results

def generate_search_queries(category: str = "Both", deployment: str = "both", custom_prompt: Optional[str] = None) -> List[str]:
    """Generates targeted, high-intent search queries."""
    queries = []
    
    if custom_prompt:
        queries.append(custom_prompt)
        queries.append(f"{custom_prompt} pricing free tier")

    if category in ["Image", "Both"]:
        queries.extend([
            "best free AI image generator 2026",
            "free AI image generator no credit card",
            "free Flux image generator online",
            "open source AI image generation github"
        ])
    
    if category in ["Video", "Both"]:
        queries.extend([
            "best free AI video generator 2026",
            "free text to video AI generator no credit card",
            "free image to video AI generator no watermark",
            "open source AI video generation github local"
        ])

    if deployment in ["local", "both"]:
        queries.extend([
            "best local AI image video generator free",
            "open source text to video model huggingface github"
        ])

    return list(dict.fromkeys(queries))  # Remove duplicates preserving order
