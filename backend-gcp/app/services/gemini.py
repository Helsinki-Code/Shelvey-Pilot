"""
Google Gemini AI Service for article generation and keyword extraction
"""
import httpx
import json
import re
from typing import Optional, List, Dict, Any
from app.config import settings


GEMINI_API_URL = "https://generativelanguage.googleapis.com/v1beta/models/gemini-1.5-flash:generateContent"


async def call_gemini_api(prompt: str, max_tokens: int = 8192) -> str:
    """Call Gemini API with a prompt and return the response text"""
    if not settings.GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY not configured")
    
    url = f"{GEMINI_API_URL}?key={settings.GEMINI_API_KEY}"
    
    payload = {
        "contents": [
            {
                "parts": [
                    {"text": prompt}
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.7,
            "topK": 40,
            "topP": 0.95,
            "maxOutputTokens": max_tokens,
        }
    }
    
    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(url, json=payload)
        response.raise_for_status()
        
        data = response.json()
        
        if "candidates" in data and len(data["candidates"]) > 0:
            candidate = data["candidates"][0]
            if "content" in candidate and "parts" in candidate["content"]:
                return candidate["content"]["parts"][0].get("text", "")
        
        raise ValueError("No content in Gemini response")


async def extract_keywords(content: str, url: str) -> List[Dict[str, Any]]:
    """Extract SEO keywords from content using Gemini"""
    prompt = f"""Analyze the following web content and extract SEO keywords.
    
URL: {url}

Content:
{content[:8000]}

Return a JSON array of keyword objects with this structure:
[
  {{
    "keyword": "example keyword",
    "searchVolume": 1000,
    "difficulty": 45,
    "cpc": 1.50,
    "intent": "informational",
    "trend": "rising"
  }}
]

Extract 10-20 relevant keywords. Return ONLY the JSON array, no other text."""

    try:
        response = await call_gemini_api(prompt, max_tokens=4096)
        
        # Extract JSON from response
        json_match = re.search(r'\[[\s\S]*\]', response)
        if json_match:
            keywords = json.loads(json_match.group())
            return keywords
        return []
    except Exception as e:
        print(f"Keyword extraction error: {e}")
        return []


async def generate_article(
    keyword: str,
    target_url: Optional[str] = None,
    tone: str = "professional",
    include_images: bool = True,
    include_links: bool = True
) -> Dict[str, Any]:
    """Generate a full SEO article using Gemini"""
    
    prompt = f"""You are a world-class expert SEO content writer and strategist.
Write a comprehensive, engaging, and SEO-optimized article on the topic: "{keyword}".

CRITICAL REQUIREMENTS:
1. MINIMUM 3500 WORDS - This is MANDATORY! Do not stop until you reach this length.
2. Structure with ONE <h1>, 8-12 <h2>, multiple <h3> tags
3. Professional, authoritative tone: {tone}
4. Output ONLY raw HTML - NO markdown, NO code blocks
5. Start directly with <h1> and end with closing tag
"""

    if include_images:
        prompt += """
6. Include 6-8 image placeholders: [IMAGE: Detailed description]
"""

    if include_links:
        prompt += f"""
7. Include 8-12 high-authority external links to real, authoritative websites (e.g., Wikipedia, .gov, .edu, major news outlets, reputable industry blogs).
8. Naturally include 2-3 internal links to "{target_url}" as relevant resources within the article.
"""
    elif target_url:
        prompt += f"""
6. Naturally include a link to "{target_url}" as a relevant resource
"""

    prompt += """

ARTICLE STRUCTURE:
- Compelling H1 title with the main keyword
- Introduction (200+ words) with hook and thesis
- 8-12 main sections (H2) each with 300+ words
- Sub-sections (H3) where appropriate
- Conclusion with call-to-action
- Use <p>, <ul>, <ol>, <strong>, <em> tags appropriately

START WRITING NOW:"""

    try:
        html_content = await call_gemini_api(prompt, max_tokens=8192)
        
        # Clean up the response
        html_content = html_content.strip()
        if html_content.startswith("```html"):
            html_content = html_content[7:]
        if html_content.startswith("```"):
            html_content = html_content[3:]
        if html_content.endswith("```"):
            html_content = html_content[:-3]
        html_content = html_content.strip()
        
        # Extract title
        title_match = re.search(r'<h1[^>]*>(.*?)</h1>', html_content, re.IGNORECASE | re.DOTALL)
        title = title_match.group(1).strip() if title_match else keyword
        title = re.sub(r'<[^>]+>', '', title)  # Remove any HTML tags from title
        
        # Count words
        text_only = re.sub(r'<[^>]+>', ' ', html_content)
        word_count = len(text_only.split())
        
        # Extract image placeholders
        image_prompts = re.findall(r'\[IMAGE:\s*([^\]]+)\]', html_content)
        
        return {
            "title": title,
            "html_content": html_content,
            "word_count": word_count,
            "image_prompts": [{"prompt": p.strip()} for p in image_prompts]
        }
    except Exception as e:
        print(f"Article generation error: {e}")
        raise


async def check_rank(domain: str, keyword: str, location: str = "United States") -> Dict[str, Any]:
    """Check domain ranking for a keyword using Gemini"""
    prompt = f"""You are an SEO expert. Estimate the Google search ranking position for:

Domain: {domain}
Keyword: "{keyword}"
Location: {location}

Based on your knowledge, provide an estimated ranking position (1-100+).
If the domain is unlikely to rank in top 100, say "Not in top 100".

Return a JSON object:
{{
  "position": 15,
  "confidence": "medium",
  "notes": "Brief explanation"
}}

Return ONLY the JSON, no other text."""

    try:
        response = await call_gemini_api(prompt, max_tokens=1024)
        
        json_match = re.search(r'\{[\s\S]*\}', response)
        if json_match:
            result = json.loads(json_match.group())
            return result
        
        return {"position": None, "confidence": "low", "notes": "Could not determine ranking"}
    except Exception as e:
        print(f"Rank check error: {e}")
        return {"position": None, "confidence": "low", "notes": str(e)}

