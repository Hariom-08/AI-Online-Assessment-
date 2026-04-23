# scripts/create_template.py
"""
CLI tool to create interview templates
Run this to create new interview templates from the command line
"""
import sys
from pathlib import Path
import json

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.interview_manager import InterviewManager


def main():
    print("=" * 60)
    print("Interview Template Creator")
    print("=" * 60)
    print()
    
    # Get template info
    template_name = input("Enter template name: ").strip()
    if not template_name:
        print("Template name is required")
        return 1
    
    role_title = input("Enter job role title: ").strip()
    if not role_title:
        print("Role title is required")
        return 1
    
    level = input("Enter experience level (junior/mid/senior) [junior]: ").strip() or "junior"
    
    description = input("Enter template description (optional): ").strip()
    
    created_by = input("Enter admin username [admin]: ").strip() or "admin"
    
    # Get questions
    print("\nEnter interview questions (one per line, empty line when done):")
    questions = []
    question_num = 1
    while True:
        q = input(f"Question {question_num}: ").strip()
        if not q:
            break
        questions.append(q)
        question_num += 1
    
    if not questions:
        print("At least one question is required")
        return 1
    
    # Create template
    manager = InterviewManager()
    result = manager.create_interview_template(
        template_name=template_name,
        role_title=role_title,
        questions=questions,
        level=level,
        description=description,
        created_by=created_by,
    )
    
    if result["success"]:
        print()
        print("=" * 60)
        print(f"✓ Template created successfully!")
        print(f"Template ID: {result['template_id']}")
        print(f"Name: {template_name}")
        print(f"Role: {role_title}")
        print(f"Questions: {len(questions)}")
        print("=" * 60)
        return 0
    else:
        print()
        print(f"✗ Error: {result['error']}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
