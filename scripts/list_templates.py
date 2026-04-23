# scripts/list_templates.py
"""
List all available interview templates
"""
import sys
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.interview_manager import InterviewManager


def main():
    print("=" * 80)
    print("Available Interview Templates")
    print("=" * 80)
    print()
    
    manager = InterviewManager()
    result = manager.get_interview_options()
    
    if not result["success"]:
        print(f"Error: {result['error']}")
        return 1
    
    templates = result["templates"]
    
    if not templates:
        print("No templates available yet.")
        print("\nCreate a template by running: python scripts/create_template.py")
        return 0
    
    print(f"Total Templates: {result['template_count']}\n")
    
    for i, template in enumerate(templates, 1):
        print(f"{i}. {template['template_name']}")
        print(f"   Role: {template['role_title']}")
        print(f"   Level: {template['level']}")
        if template['description']:
            print(f"   Description: {template['description']}")
        print(f"   Template ID: {template['id']}")
        print()
    
    print("=" * 80)
    return 0


if __name__ == "__main__":
    sys.exit(main())
