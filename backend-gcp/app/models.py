"""
SQLAlchemy models for AMRO Pilot
"""
from sqlalchemy import Column, Integer, String, Text, Boolean, DateTime, ForeignKey, JSON, Float
from sqlalchemy.sql import func
from sqlalchemy.orm import relationship
from app.database import Base


class User(Base):
    __tablename__ = "users"
    
    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    full_name = Column(String(255))
    credits = Column(Integer, default=10)
    total_credits_purchased = Column(Integer, default=0)
    is_admin = Column(Boolean, default=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    articles = relationship("Article", back_populates="user")
    keywords = relationship("Keyword", back_populates="user")
    crawls = relationship("Crawl", back_populates="user")
    credit_usage = relationship("CreditUsage", back_populates="user")
    transactions = relationship("Transaction", back_populates="user")


class Article(Base):
    __tablename__ = "seo_articles"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    title = Column(String(500))
    html_content = Column(Text)
    keyword = Column(String(255))
    target_url = Column(String(500))
    word_count = Column(Integer, default=0)
    images = Column(JSON, default=list)
    sources = Column(JSON, default=list)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="articles")


class Keyword(Base):
    __tablename__ = "seo_keywords"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    keyword = Column(String(255), nullable=False)
    search_volume = Column(Integer)
    difficulty = Column(Float)
    cpc = Column(Float)
    intent = Column(String(50))
    trend = Column(String(50))
    source_url = Column(String(500))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())
    
    # Relationships
    user = relationship("User", back_populates="keywords")


class Crawl(Base):
    __tablename__ = "seo_crawls"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    url = Column(String(500), nullable=False)
    title = Column(String(500))
    content = Column(Text)
    meta_description = Column(Text)
    headings = Column(JSON, default=list)
    links = Column(JSON, default=list)
    keywords = Column(JSON, default=list)
    status = Column(String(50), default="completed")
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="crawls")


class CreditUsage(Base):
    __tablename__ = "seo_credit_usage"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    action = Column(String(100), nullable=False)
    credits_used = Column(Integer, default=1)
    details = Column(JSON)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="credit_usage")


class Transaction(Base):
    __tablename__ = "transactions"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    stripe_payment_id = Column(String(255), unique=True)
    amount = Column(Float, nullable=False)
    credits = Column(Integer, nullable=False)
    status = Column(String(50), default="completed")
    package_name = Column(String(100))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    user = relationship("User", back_populates="transactions")


class Ranking(Base):
    __tablename__ = "rankings"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    domain = Column(String(255), nullable=False)
    keyword = Column(String(255), nullable=False)
    position = Column(Integer)
    url = Column(String(500))
    location = Column(String(100))
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now())


class RankingHistory(Base):
    __tablename__ = "ranking_history"
    
    id = Column(Integer, primary_key=True, index=True)
    ranking_id = Column(Integer, ForeignKey("rankings.id"), nullable=False)
    position = Column(Integer)
    checked_at = Column(DateTime(timezone=True), server_default=func.now())

