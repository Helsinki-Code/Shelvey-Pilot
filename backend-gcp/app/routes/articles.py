"""
Articles routes - CRUD operations for generated articles
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime
from app.database import get_db
from app.models import User, Article
from app.middleware.auth import get_current_user

router = APIRouter(prefix="/api/articles", tags=["Articles"])


class ArticleResponse(BaseModel):
    id: int
    title: Optional[str]
    htmlContent: Optional[str]
    keyword: Optional[str]
    targetUrl: Optional[str]
    wordCount: int
    images: List[Any]
    sources: List[Any]
    createdAt: datetime
    updatedAt: datetime


class ArticleUpdate(BaseModel):
    title: Optional[str] = None
    html_content: Optional[str] = None


@router.get("/", response_model=List[ArticleResponse])
async def get_articles(
    limit: int = 50,
    offset: int = 0,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all articles for the current user"""
    result = await db.execute(
        select(Article)
        .where(Article.user_id == user.id)
        .order_by(Article.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    articles = result.scalars().all()
    
    return [
        ArticleResponse(
            id=article.id,
            title=article.title,
            htmlContent=article.html_content,
            keyword=article.keyword,
            targetUrl=article.target_url,
            wordCount=article.word_count or 0,
            images=article.images or [],
            sources=article.sources or [],
            createdAt=article.created_at,
            updatedAt=article.updated_at
        )
        for article in articles
    ]


@router.get("/{article_id}", response_model=ArticleResponse)
async def get_article(
    article_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get a single article by ID"""
    result = await db.execute(
        select(Article)
        .where(Article.id == article_id, Article.user_id == user.id)
    )
    article = result.scalar_one_or_none()
    
    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article not found"
        )
    
    return ArticleResponse(
        id=article.id,
        title=article.title,
        htmlContent=article.html_content,
        keyword=article.keyword,
        targetUrl=article.target_url,
        wordCount=article.word_count or 0,
        images=article.images or [],
        sources=article.sources or [],
        createdAt=article.created_at,
        updatedAt=article.updated_at
    )


@router.put("/{article_id}", response_model=ArticleResponse)
async def update_article(
    article_id: int,
    update: ArticleUpdate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Update an article"""
    result = await db.execute(
        select(Article)
        .where(Article.id == article_id, Article.user_id == user.id)
    )
    article = result.scalar_one_or_none()
    
    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article not found"
        )
    
    if update.title is not None:
        article.title = update.title
    if update.html_content is not None:
        article.html_content = update.html_content
    
    await db.commit()
    await db.refresh(article)
    
    return ArticleResponse(
        id=article.id,
        title=article.title,
        htmlContent=article.html_content,
        keyword=article.keyword,
        targetUrl=article.target_url,
        wordCount=article.word_count or 0,
        images=article.images or [],
        sources=article.sources or [],
        createdAt=article.created_at,
        updatedAt=article.updated_at
    )


@router.delete("/{article_id}")
async def delete_article(
    article_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete an article"""
    result = await db.execute(
        select(Article)
        .where(Article.id == article_id, Article.user_id == user.id)
    )
    article = result.scalar_one_or_none()
    
    if not article:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Article not found"
        )
    
    await db.delete(article)
    await db.commit()
    
    return {"success": True, "message": "Article deleted"}

