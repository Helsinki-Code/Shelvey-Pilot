"""
Jina AI Service for web crawling and content extraction
"""
import httpx
from typing import Dict, Any, Optional
from app.config import settings


JINA_READER_URL = "https://r.jina.ai"


async def crawl_url(url: str) -> Dict[str, Any]:
    """Crawl a URL and extract content using Jina AI Reader"""
    if not settings.JINA_API_KEY:
        raise ValueError("JINA_API_KEY not configured")
    
    headers = {
        "Authorization": f"Bearer {settings.JINA_API_KEY}",
        "Accept": "application/json",
        "X-Return-Format": "markdown"
    }
    
    jina_url = f"{JINA_READER_URL}/{url}"
    
    async with httpx.AsyncClient(timeout=60.0) as client:
        response = await client.get(jina_url, headers=headers)
        response.raise_for_status()
        
        data = response.json() if response.headers.get("content-type", "").startswith("application/json") else {"content": response.text}
        
        return {
            "url": url,
            "title": data.get("title", ""),
            "content": data.get("content", response.text),
            "description": data.get("description", ""),
            "status": "completed"
        }


async def extract_content(url: str) -> Optional[str]:
    """Extract main content from a URL"""
    try:
        result = await crawl_url(url)
        return result.get("content", "")
    except Exception as e:
        print(f"Content extraction error: {e}")
        return None

