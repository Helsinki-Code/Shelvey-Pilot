"""
SEO routes - URL Analysis, Article Generation, Rank Tracking
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List, Any
from app.database import get_db
from app.models import User, Article, Crawl, CreditUsage
from app.middleware.auth import get_current_user
from app.services.gemini import extract_keywords, generate_article, check_rank
from app.services.jina import crawl_url
from app.services.images import generate_image_with_fallback, generate_images_batch
import json

router = APIRouter(prefix="/api/seo", tags=["SEO"])


class AnalyzeUrlRequest(BaseModel):
    url: str


class GenerateArticleRequest(BaseModel):
    keyword: str
    targetUrl: Optional[str] = None
    tone: str = "professional"
    includeImages: bool = True
    includeLinks: bool = True


class CheckRankRequest(BaseModel):
    domain: str
    keyword: str
    location: str = "United States"


class GenerateImageRequest(BaseModel):
    prompt: str


class GenerateImagesBatchRequest(BaseModel):
    prompts: List[str]


@router.post("/analyze-url")
async def analyze_url(
    request: AnalyzeUrlRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Analyze a URL and extract keywords"""
    # Check credits
    if user.credits < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient credits"
        )
    
    try:
        # Crawl the URL
        crawl_result = await crawl_url(request.url)
        
        # Extract keywords using Gemini
        keywords = await extract_keywords(
            crawl_result.get("content", ""),
            request.url
        )
        
        # Deduct credit
        user.credits -= 1
        
        # Save crawl
        crawl = Crawl(
            user_id=user.id,
            url=request.url,
            title=crawl_result.get("title", ""),
            content=crawl_result.get("content", ""),
            meta_description=crawl_result.get("description", ""),
            keywords=keywords,
            status="completed"
        )
        db.add(crawl)
        
        # Log credit usage
        usage = CreditUsage(
            user_id=user.id,
            action="url_analysis",
            credits_used=1,
            details={"url": request.url}
        )
        db.add(usage)
        
        await db.commit()
        await db.refresh(crawl)
        
        return {
            "success": True,
            "crawl_id": crawl.id,
            "url": request.url,
            "title": crawl_result.get("title", ""),
            "content": crawl_result.get("content", "")[:2000],
            "keywords": keywords,
            "credits_remaining": user.credits
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Analysis failed: {str(e)}"
        )


@router.post("/generate-article")
async def generate_article_endpoint(
    request: GenerateArticleRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate an SEO article"""
    # Check credits
    if user.credits < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient credits"
        )
    
    try:
        # Generate article
        result = await generate_article(
            keyword=request.keyword,
            target_url=request.targetUrl,
            tone=request.tone,
            include_images=request.includeImages,
            include_links=request.includeLinks
        )
        
        # Deduct credit
        user.credits -= 1
        
        # Save article
        article = Article(
            user_id=user.id,
            title=result["title"],
            html_content=result["html_content"],
            keyword=request.keyword,
            target_url=request.targetUrl,
            word_count=result["word_count"],
            images=result.get("image_prompts", []),
            sources=[]
        )
        db.add(article)
        
        # Log credit usage
        usage = CreditUsage(
            user_id=user.id,
            action="article_generation",
            credits_used=1,
            details={"keyword": request.keyword, "targetUrl": request.targetUrl}
        )
        db.add(usage)
        
        await db.commit()
        await db.refresh(article)
        
        return {
            "success": True,
            "article": result["html_content"],
            "title": result["title"],
            "wordCount": result["word_count"],
            "imagePrompts": result.get("image_prompts", []),
            "articleId": article.id,
            "credits_used": 1,
            "credits_remaining": user.credits
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Article generation failed: {str(e)}"
        )


@router.post("/check-rank")
async def check_rank_endpoint(
    request: CheckRankRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Check domain ranking for a keyword"""
    try:
        result = await check_rank(
            domain=request.domain,
            keyword=request.keyword,
            location=request.location
        )
        
        return {
            "success": True,
            "domain": request.domain,
            "keyword": request.keyword,
            "location": request.location,
            **result
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Rank check failed: {str(e)}"
        )


@router.post("/generate-image")
async def generate_image_endpoint(
    request: GenerateImageRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate a single image"""
    # Check credits
    if user.credits < 1:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient credits"
        )
    
    try:
        result = await generate_image_with_fallback(request.prompt)
        
        if not result:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Image generation failed with all models"
            )
        
        # Deduct credit
        user.credits -= 1
        
        # Log usage
        usage = CreditUsage(
            user_id=user.id,
            action="image_generation",
            credits_used=1,
            details={"prompt": request.prompt, "model": result.get("model")}
        )
        db.add(usage)
        
        await db.commit()
        
        return {
            "success": True,
            "url": result["url"],
            "model": result.get("model"),
            "credits_remaining": user.credits
        }
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Image generation failed: {str(e)}"
        )


@router.post("/generate-images-batch")
async def generate_images_batch_endpoint(
    request: GenerateImagesBatchRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Generate multiple images"""
    credits_needed = len(request.prompts)
    
    if user.credits < credits_needed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Insufficient credits. Need {credits_needed}, have {user.credits}"
        )
    
    try:
        results = await generate_images_batch(request.prompts)
        
        # Count successful generations
        successful = sum(1 for r in results if r.get("url"))
        
        # Deduct credits for successful generations
        user.credits -= successful
        
        # Log usage
        usage = CreditUsage(
            user_id=user.id,
            action="batch_image_generation",
            credits_used=successful,
            details={"prompts_count": len(request.prompts), "successful": successful}
        )
        db.add(usage)
        
        await db.commit()
        
        return {
            "success": True,
            "images": results,
            "credits_used": successful,
            "credits_remaining": user.credits
        }
        
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Batch image generation failed: {str(e)}"
        )

