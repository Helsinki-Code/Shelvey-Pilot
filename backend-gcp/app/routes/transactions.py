"""
Transactions routes - Payment history and credit packages
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime
from app.database import get_db
from app.models import User, Transaction
from app.middleware.auth import get_current_user, get_current_admin

router = APIRouter(prefix="/api/transactions", tags=["Transactions"])


# Credit packages
CREDIT_PACKAGES = [
    {"id": "starter", "name": "Starter Pack", "credits": 10, "price": 9.99},
    {"id": "pro", "name": "Pro Pack", "credits": 50, "price": 39.99},
    {"id": "business", "name": "Business Pack", "credits": 150, "price": 99.99},
    {"id": "enterprise", "name": "Enterprise Pack", "credits": 500, "price": 249.99},
]


class TransactionResponse(BaseModel):
    id: int
    amount: float
    credits: int
    status: str
    package_name: Optional[str]
    created_at: datetime


class CreateTransactionRequest(BaseModel):
    stripe_payment_id: str
    amount: float
    credits: int
    package_name: Optional[str] = None


@router.get("/packages")
async def get_credit_packages():
    """Get available credit packages"""
    return CREDIT_PACKAGES


@router.get("/", response_model=List[TransactionResponse])
async def get_transactions(
    limit: int = 50,
    offset: int = 0,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user's transaction history"""
    result = await db.execute(
        select(Transaction)
        .where(Transaction.user_id == user.id)
        .order_by(Transaction.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    transactions = result.scalars().all()
    
    return [
        TransactionResponse(
            id=t.id,
            amount=t.amount,
            credits=t.credits,
            status=t.status,
            package_name=t.package_name,
            created_at=t.created_at
        )
        for t in transactions
    ]


@router.post("/", response_model=TransactionResponse)
async def create_transaction(
    request: CreateTransactionRequest,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new transaction (after successful payment)"""
    # Check for duplicate
    result = await db.execute(
        select(Transaction)
        .where(Transaction.stripe_payment_id == request.stripe_payment_id)
    )
    existing = result.scalar_one_or_none()
    
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Transaction already exists"
        )
    
    # Create transaction
    transaction = Transaction(
        user_id=user.id,
        stripe_payment_id=request.stripe_payment_id,
        amount=request.amount,
        credits=request.credits,
        status="completed",
        package_name=request.package_name
    )
    
    # Add credits to user
    user.credits += request.credits
    user.total_credits_purchased = (user.total_credits_purchased or 0) + request.credits
    
    db.add(transaction)
    await db.commit()
    await db.refresh(transaction)
    
    return TransactionResponse(
        id=transaction.id,
        amount=transaction.amount,
        credits=transaction.credits,
        status=transaction.status,
        package_name=transaction.package_name,
        created_at=transaction.created_at
    )


@router.get("/admin/all", response_model=List[TransactionResponse])
async def get_all_transactions(
    limit: int = 100,
    offset: int = 0,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db)
):
    """Get all transactions (admin only)"""
    result = await db.execute(
        select(Transaction)
        .order_by(Transaction.created_at.desc())
        .limit(limit)
        .offset(offset)
    )
    transactions = result.scalars().all()
    
    return [
        TransactionResponse(
            id=t.id,
            amount=t.amount,
            credits=t.credits,
            status=t.status,
            package_name=t.package_name,
            created_at=t.created_at
        )
        for t in transactions
    ]

