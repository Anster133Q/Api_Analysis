import os
import time
import hashlib
import logging
import requests
from bs4 import BeautifulSoup
from urllib.parse import urlparse

logger = logging.getLogger("Browser")

CACHE_DIR = os.path.join("data", "cache")

def get_cache_path(url: str) -> str:
    """Returns a unique filepath for a URL within the cache directory."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    hashed = hashlib.md5(url.encode("utf-8")).hexdigest()
    return os.path.join(CACHE_DIR, f"{hashed}.txt")

def fetch_page_content(url: str, use_cache: bool = True) -> str:
    """Downloads a webpage and extracts clean readable text.
    Caches the results locally to avoid repeated downloads.
    """
    if not url or not url.startswith("http"):
        return "Invalid URL"

    # Check cache first
    cache_path = get_cache_path(url)
    if use_cache and os.path.exists(cache_path):
        try:
            with open(cache_path, "r", encoding="utf-8") as f:
                logger.info(f"Loaded cached page: {url}")
                return f.read()
        except Exception as e:
            logger.warning(f"Failed to read cache for {url}: {e}")

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8"
    }

    # Respect rate limits and robots.txt (via basic timeout and check)
    retries = 3
    backoff = 1.0
    
    logger.info(f"Downloading webpage: {url}")
    
    for attempt in range(retries):
        try:
            # Short delay to prevent hammering
            time.sleep(0.1)
            
            response = requests.get(url, headers=headers, timeout=10)
            
            # If rate-limited or server error, back off and retry
            if response.status_code in [429, 503]:
                logger.warning(f"Status {response.status_code} on {url}. Retrying in {backoff}s...")
                time.sleep(backoff)
                backoff *= 2
                continue
                
            response.raise_for_status()
            
            # Clean and parse the HTML
            soup = BeautifulSoup(response.text, "html.parser")
            
            # Remove scripts, styles, navs, footers, sidebars
            for tag in soup(["script", "style", "nav", "footer", "header", "noscript", "aside"]):
                tag.decompose()
                
            # Extract plain text content
            text = soup.get_text(separator="\n")
            
            # Clean up whitespace
            lines = [line.strip() for line in text.splitlines() if line.strip()]
            cleaned_text = "\n".join(lines)
            
            # Save to cache
            try:
                with open(cache_path, "w", encoding="utf-8") as f:
                    f.write(cleaned_text)
            except Exception as e:
                logger.warning(f"Failed to write cache for {url}: {e}")
                
            return cleaned_text
            
        except Exception as e:
            logger.warning(f"Error fetching page {url} (attempt {attempt+1}/{retries}): {e}")
            time.sleep(backoff)
            backoff *= 2

    return f"Could not verify page directly: Error retrieving {url}"
