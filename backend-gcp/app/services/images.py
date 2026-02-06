"""
Image Generation Service with multi-model fallback
Supports: DALL-E 3, BFL FLUX models
"""
import httpx
import asyncio
from typing import Dict, Any, Optional, List
from app.config import settings


# Image generation models in priority order
IMAGE_MODELS = [
    {"name": "DALL-E 3", "provider": "openai"},
    {"name": "FLUX 1.1 Pro", "provider": "bfl", "endpoint": "flux-pro-1.1"},
    {"name": "FLUX 2 Pro", "provider": "bfl", "endpoint": "flux-pro"},
    {"name": "FLUX 2 Flex", "provider": "bfl", "endpoint": "flux-dev"},
]


async def generate_with_dalle(prompt: str) -> Dict[str, Any]:
    """Generate image using OpenAI DALL-E 3"""
    if not settings.OPENAI_API_KEY:
        raise ValueError("OPENAI_API_KEY not configured")
    
    url = "https://api.openai.com/v1/images/generations"
    headers = {
        "Authorization": f"Bearer {settings.OPENAI_API_KEY}",
        "Content-Type": "application/json"
    }
    payload = {
        "model": "dall-e-3",
        "prompt": prompt,
        "n": 1,
        "size": "1024x1024",
        "quality": "standard"
    }
    
    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
        
        if data.get("data") and len(data["data"]) > 0:
            return {
                "url": data["data"][0]["url"],
                "revised_prompt": data["data"][0].get("revised_prompt")
            }
        raise ValueError("No image in DALL-E response")


async def generate_with_bfl(prompt: str, endpoint: str, model_name: str) -> Dict[str, Any]:
    """Generate image using BFL FLUX models"""
    if not settings.BFL_API_KEY:
        raise ValueError("BFL_API_KEY not configured")
    
    url = f"https://api.bfl.ml/v1/{endpoint}"
    headers = {
        "X-Key": settings.BFL_API_KEY,
        "Content-Type": "application/json"
    }
    payload = {
        "prompt": prompt,
        "width": 1024,
        "height": 1024
    }
    
    async with httpx.AsyncClient(timeout=180.0) as client:
        # Submit the request
        response = await client.post(url, headers=headers, json=payload)
        response.raise_for_status()
        data = response.json()
        
        task_id = data.get("id")
        if not task_id:
            raise ValueError("No task ID in BFL response")
        
        # Poll for result
        result_url = "https://api.bfl.ml/v1/get_result"
        for _ in range(60):  # Max 60 attempts (2 minutes)
            await asyncio.sleep(2)
            
            result_response = await client.get(
                result_url,
                headers=headers,
                params={"id": task_id}
            )
            result_data = result_response.json()
            
            status = result_data.get("status")
            if status == "Ready":
                image_url = result_data.get("result", {}).get("sample")
                if image_url:
                    return {"url": image_url}
                raise ValueError("No image URL in BFL result")
            elif status == "Error":
                raise ValueError(f"BFL error: {result_data.get('error', 'Unknown error')}")
        
        raise ValueError("BFL image generation timeout")


async def generate_image_with_fallback(prompt: str) -> Optional[Dict[str, Any]]:
    """Generate image with automatic fallback through multiple models"""
    for model in IMAGE_MODELS:
        try:
            print(f"🖼️ Trying image generation with {model['name']}...")
            
            if model["provider"] == "openai":
                result = await generate_with_dalle(prompt)
            elif model["provider"] == "bfl":
                result = await generate_with_bfl(prompt, model["endpoint"], model["name"])
            else:
                continue
            
            if result and result.get("url"):
                print(f"✅ Image generated successfully with {model['name']}")
                return {
                    "url": result["url"],
                    "model": model["name"],
                    "revised_prompt": result.get("revised_prompt")
                }
        except Exception as e:
            print(f"⚠️ {model['name']} failed: {e}")
            continue
    
    print("❌ All image generation models failed")
    return None


async def generate_images_batch(prompts: List[str]) -> List[Dict[str, Any]]:
    """Generate multiple images, one for each prompt"""
    results = []
    for prompt in prompts:
        result = await generate_image_with_fallback(prompt)
        if result:
            results.append({
                "prompt": prompt,
                "url": result["url"],
                "model": result["model"]
            })
        else:
            results.append({
                "prompt": prompt,
                "url": None,
                "error": "Generation failed"
            })
    return results

