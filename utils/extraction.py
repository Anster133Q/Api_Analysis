import re
from typing import List

def extract_urls(text: str) -> List[str]:
    """Helper to extract all HTTP/HTTPS links from a text block."""
    return re.findall(r'https?://[^\s<>"]+|www\.[^\s<>"]+', text)

def clean_text_segment(text: str, max_chars: int = 15000) -> str:
    """Clips the extracted documentation to prevent prompt token bloat."""
    if len(text) <= max_chars:
        return text
    return text[:max_chars] + "\n...[truncated due to length]..."
