# scripts/test_config.py
"""
Test configuration and environment setup
Verifies that all required environment variables and files are properly configured
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config.settings import (
    GEMINI_API_KEY,
    SQLITE_DB_PATH,
)


def test_config():
    print("=" * 60)
    print("AI Interview Platform - Configuration Test")
    print("=" * 60)
    print()
    
    checks = [
        ("Gemini API Key", bool(GEMINI_API_KEY), GEMINI_API_KEY),
        ("SQLite DB Path", Path(SQLITE_DB_PATH).parent.exists(), SQLITE_DB_PATH),
    ]
    
    passed = 0
    failed = 0
    
    for name, status, value in checks:
        status_str = "✓ PASS" if status else "✗ FAIL"
        display_value = value if len(value) < 50 else value[:47] + "..."
        print(f"{status_str}: {name}")
        print(f"       → {display_value}\n")
        
        if status:
            passed += 1
        else:
            failed += 1
    
    print("=" * 60)
    print(f"Results: {passed} passed, {failed} failed")
    print("=" * 60)
    
    if failed > 0:
        print("\n⚠️  Some configuration checks failed.")
        print("Please verify your .env file and ensure all required files exist.")
        return 1
    else:
        print("\n✓ All configuration checks passed!")
        return 0


if __name__ == "__main__":
    sys.exit(test_config())
