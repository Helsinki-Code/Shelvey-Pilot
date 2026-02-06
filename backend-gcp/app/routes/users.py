"""
User routes - Profile, Credits, Usage
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from pydantic import BaseModel
from typing import Optional, List, Any
from datetime import datetime
from app.database import get_db
from app.models import User, CreditUsage
from app.middleware.auth import get_current_user

router = APIRouter(prefix="/api/users", tags=["Users"])


class ProfileResponse(BaseModel):
    id: int
    email: str
    fullName: Optional[str]
    credits: int
    total_credits_purchased: int
    isAdmin: bool
    createdAt: datetime
    updatedAt: datetime


class CreditUsageResponse(BaseModel):
    id: int
    action: str
    credits_used: int
    details: Optional[Any]
    created_at: datetime


class DeductCreditsRequest(BaseModel):
    amount: int
    action: str
    details: Optional[dict] = None


@router.get("/profile", response_model=ProfileResponse)
async def get_profile(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user profile"""
    return ProfileResponse(
        id=user.id,
        email=user.email,
        fullName=user.full_name,
        credits=user.credits,
        total_credits_purchased=user.total_credits_purchased or 0,
        isAdmin=user.is_admin,
        createdAt=user.created_at,
        updatedAt=user.updated_at
    )


@router.get("/credit-usage", response_model=List[CreditUsageResponse])
async def get_credit_usage(
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's credit usage history"""
    result = await db.execute(
        select(CreditUsage)
        .where(CreditUsage.user_id == user.id)
        .order_by(CreditUsage.created_at.desc())
        .limit(100)
    )
    usage_records = result.scalars().all()
    
    return [
        CreditUsageResponse(
            id=record.id,
            action=record.action,
            credits_used=record.credits_used,
            details=record.details,
            created_at=record.created_at
        )
        for record in usage_records
    ]


@router.post("/deduct-credits")
async def deduct_credits(
    request: DeductCreditsRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Deduct credits from user account"""
    if user.credits < request.amount:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Insufficient credits"
        )
    
    # Deduct credits
    user.credits -= request.amount
    
    # Log usage
    usage = CreditUsage(
        user_id=user.id,
        action=request.action,
        credits_used=request.amount,
        details=request.details
    )
    db.add(usage)
    
    await db.commit()
    await db.refresh(user)
    
    return {
        "success": True,
        "credits_remaining": user.credits
    }


@router.post("/add-credits")
async def add_credits(
    amount: int,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Add credits to user account (for purchases)"""
    user.credits += amount
    user.total_credits_purchased = (user.total_credits_purchased or 0) + amount
    
    await db.commit()
    await db.refresh(user)
    
    return {
        "success": True,
        "credits": user.credits,
        "total_credits_purchased": user.total_credits_purchased
    }

