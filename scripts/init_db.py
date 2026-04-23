# scripts/init_db.py
"""
Database initialization script
Run this to initialize the SQLite database with all required tables
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.database import Database
from config.settings import SQLITE_DB_PATH


def main():
    print("=" * 60)
    print("Interview AI Agent - Database Initialization")
    print("=" * 60)
    print(f"\nInitializing database at: {SQLITE_DB_PATH}\n")
    
    try:
        db = Database(SQLITE_DB_PATH)
        print("✓ Database initialized successfully!")
        print("\nTables created:")
        print("  - interviews")
        print("  - answers")
        print("  - rag_queries")
        print("\n✓ Ready to start conducting interviews!\n")
        
    except Exception as e:
        print(f"✗ Error initializing database: {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
