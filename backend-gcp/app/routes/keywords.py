"""
Keywords routes - CRUD operations for stored keywords
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.database import get_db
from app.models import User, Keyword
from app.middleware.auth import get_current_user

router = APIRouter(prefix="/api/keywords", tags=["Keywords"])


class KeywordCreate(BaseModel):
    keyword: str
    searchVolume: Optional[int] = None
    difficulty: Optional[float] = None
    cpc: Optional[float] = None
    intent: Optional[str] = None
    trend: Optional[str] = None
    sourceUrl: Optional[str] = None


class KeywordResponse(BaseModel):
    id: int
    keyword: str
    searchVolume: Optional[int]
    difficulty: Optional[float]
    cpc: Optional[float]
    intent: Optional[str]
    trend: Optional[str]
    sourceUrl: Optional[str]
    createdAt: datetime


@router.get("/", response_model=List[KeywordResponse])
async def get_keywords(
    limit: int = 100,
    offset: int = 0,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all keywords for the current user"""
    result = await db.execute(
        select(Keyword)
        .where(Keyword.user_id == user.id)
        .order_by(Keyword.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    keywords = result.scalars().all()
    
    return [
        KeywordResponse(
            id=kw.id,
            keyword=kw.keyword,
            searchVolume=kw.search_volume,
            difficulty=kw.difficulty,
            cpc=kw.cpc,
            intent=kw.intent,
            trend=kw.trend,
            sourceUrl=kw.source_url,
            createdAt=kw.created_at
        )
        for kw in keywords
    ]


@router.post("/", response_model=KeywordResponse)
async def create_keyword(
    keyword_data: KeywordCreate,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new keyword"""
    keyword = Keyword(
        user_id=user.id,
        keyword=keyword_data.keyword,
        search_volume=keyword_data.searchVolume,
        difficulty=keyword_data.difficulty,
        cpc=keyword_data.cpc,
        intent=keyword_data.intent,
        trend=keyword_data.trend,
        source_url=keyword_data.sourceUrl
    )
    
    db.add(keyword)
    await db.commit()
    await db.refresh(keyword)
    
    return KeywordResponse(
        id=keyword.id,
        keyword=keyword.keyword,
        searchVolume=keyword.search_volume,
        difficulty=keyword.difficulty,
        cpc=keyword.cpc,
        intent=keyword.intent,
        trend=keyword.trend,
        sourceUrl=keyword.source_url,
        createdAt=keyword.created_at
    )


@router.post("/bulk")
async def create_keywords_bulk(
    keywords: List[KeywordCreate],
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create multiple keywords at once"""
    created = []
    for kw_data in keywords:
        keyword = Keyword(
            user_id=user.id,
            keyword=kw_data.keyword,
            search_volume=kw_data.searchVolume,
            difficulty=kw_data.difficulty,
            cpc=kw_data.cpc,
            intent=kw_data.intent,
            trend=kw_data.trend,
            source_url=kw_data.sourceUrl
        )
        db.add(keyword)
        created.append(keyword)
    
    await db.commit()
    
    return {
        "success": True,
        "created": len(created)
    }


@router.delete("/{keyword_id}")
async def delete_keyword(
    keyword_id: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete a keyword"""
    result = await db.execute(
        select(Keyword)
        .where(Keyword.id == keyword_id, Keyword.user_id == user.id)
    )
    keyword = result.scalar_one_or_none()
    
    if not keyword:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Keyword not found"
        )
    
    await db.delete(keyword)
    await db.commit()
    
    return {"success": True, "message": "Keyword deleted"}


@router.delete("/")
async def delete_all_keywords(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete all keywords for the current user"""
    result = await db.execute(
        select(Keyword).where(Keyword.user_id == user.id)
    )
    keywords = result.scalars().all()
    
    for keyword in keywords:
        await db.delete(keyword)
    
    await db.commit()
    
    return {"success": True, "deleted": len(keywords)}

