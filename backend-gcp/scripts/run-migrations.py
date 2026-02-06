#!/usr/bin/env python3
"""
AMRO Pilot - Database Migration Script
Run this script to apply SQL migrations to your PostgreSQL database
"""
import os
import sys
import psycopg2
from pathlib import Path


def get_db_connection():
    """Create database connection from environment variables"""
    return psycopg2.connect(
        host=os.getenv("DB_HOST", "localhost"),
        port=os.getenv("DB_PORT", "5432"),
        database=os.getenv("DB_NAME", "amropilot"),
        user=os.getenv("DB_USER", "postgres"),
        password=os.getenv("DB_PASSWORD", ""),
        sslmode="require" if os.getenv("DB_SSL", "false").lower() == "true" else "prefer"
    )


def run_migration(conn, sql_file: Path):
    """Run a single migration file"""
    print(f"📄 Running migration: {sql_file.name}")
    
    with open(sql_file, "r") as f:
        sql = f.read()
    
    with conn.cursor() as cur:
        cur.execute(sql)
    
    conn.commit()
    print(f"✅ Migration {sql_file.name} completed")


def main():
    # Get migrations directory
    migrations_dir = Path(__file__).parent.parent / "migrations"
    
    if not migrations_dir.exists():
        print("❌ Migrations directory not found!")
        sys.exit(1)
    
    # Get all SQL files
    sql_files = sorted(migrations_dir.glob("*.sql"))
    
    if not sql_files:
        print("⚠️ No migration files found")
        sys.exit(0)
    
    print("🚀 AMRO Pilot - Database Migration")
    print("=" * 40)
    print(f"Found {len(sql_files)} migration file(s)")
    print()
    
    # Connect to database
    try:
        print("📡 Connecting to database...")
        conn = get_db_connection()
        print("✅ Connected successfully")
        print()
    except Exception as e:
        print(f"❌ Failed to connect to database: {e}")
        sys.exit(1)
    
    # Run migrations
    try:
        for sql_file in sql_files:
            run_migration(conn, sql_file)
        
        print()
        print("🎉 All migrations completed successfully!")
        
    except Exception as e:
        print(f"❌ Migration failed: {e}")
        conn.rollback()
        sys.exit(1)
    finally:
        conn.close()


if __name__ == "__main__":
    main()

