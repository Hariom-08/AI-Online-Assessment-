"""
Main entry point for the browser-driven AI interview platform.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


def show_menu() -> None:
    print("=" * 60)
    print("AI Interview Platform")
    print("=" * 60)
    print("\nAvailable commands:\n")
    print("1. Start FastAPI server")
    print("   Command: python main.py --api\n")
    print("2. Create interview template")
    print("   Command: python scripts/create_template.py\n")
    print("3. List interview templates")
    print("   Command: python scripts/list_templates.py\n")
    print("4. Initialize database")
    print("   Command: python scripts/init_db.py\n")
    print("=" * 60)


def start_api() -> None:
    print("\nStarting AI Interview Platform on http://localhost:8000")
    print("Open http://localhost:8000 in your browser\n")
    import uvicorn

    uvicorn.run("src.api:app", host="0.0.0.0", port=8000, reload=True)


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--api":
        start_api()
    else:
        show_menu()
        print("\nUsage:")
        print("  python main.py --api")
