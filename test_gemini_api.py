#!/usr/bin/env python
"""
Test script to verify Gemini API connectivity and question generation.
Run this to debug if LLM questions are not being generated.
"""
import sys
import logging
from pathlib import Path

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

# Setup logging to see all debug messages
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_gemini_api():
    """Test basic Gemini API connectivity."""
    print("\n" + "="*60)
    print("🔍 Testing Gemini API Connectivity")
    print("="*60)
    
    try:
        import google.generativeai as genai
        from config.settings import GEMINI_API_KEY, GEMINI_MODEL, GEMINI_TIMEOUT_SECONDS
        
        print(f"\n✅ Settings loaded")
        print(f"   Model: {GEMINI_MODEL}")
        print(f"   Timeout: {GEMINI_TIMEOUT_SECONDS}s")
        print(f"   API Key: {GEMINI_API_KEY[:10]}...{GEMINI_API_KEY[-10:] if len(GEMINI_API_KEY) > 20 else ''}")
        
        if not GEMINI_API_KEY:
            print("\n❌ ERROR: GEMINI_API_KEY is empty!")
            return False
            
        genai.configure(api_key=GEMINI_API_KEY)
        print(f"\n✅ Gemini API configured")
        
        model = genai.GenerativeModel(GEMINI_MODEL)
        print(f"✅ Model initialized: {GEMINI_MODEL}")
        
        # Try a simple test
        print(f"\n📤 Sending test prompt to Gemini...")
        response = model.generate_content('Return this JSON: {"test": "success"}')
        
        if response and response.text:
            print(f"✅ Received response from Gemini")
            print(f"   Response: {response.text[:100]}")
            return True
        else:
            print(f"❌ No response from Gemini")
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_question_generation():
    """Test dynamic question generation."""
    print("\n" + "="*60)
    print("🎯 Testing Dynamic Question Generation")
    print("="*60)
    
    try:
        from ai.state import build_initial_state
        from ai.agents import InterviewAgents
        
        # Create initial state
        state = build_initial_state(
            candidate_name="Test Candidate",
            job_role="Backend Engineer",
            resume_text="5 years Python, Go, PostgreSQL. Built microservices at scale.",
            difficulty_level=2,
            max_questions=5
        )
        
        print(f"\n📋 Initial State:")
        print(f"   Candidate: {state.get('candidate_name')}")
        print(f"   Role: {state.get('job_role')}")
        print(f"   Difficulty: {state.get('difficulty_level')}")
        print(f"   Resume: {state.get('resume_text')[:50]}...")
        
        # Initialize agents
        agents = InterviewAgents()
        print(f"\n✅ Agents initialized")
        
        # Generate first question
        print(f"\n📤 Generating first question...")
        result = agents.question_generator(state)
        
        question = result.get("current_question", "")
        print(f"\n✅ Question generated:")
        print(f"   {question}")
        
        if "challenging project" in question.lower():
            print(f"\n⚠️  WARNING: Generated question is the fallback!")
            print(f"   This means Gemini API is not responding correctly.")
            return False
        else:
            print(f"\n✅ Question is dynamic and contextual!")
            return True
            
    except Exception as e:
        print(f"\n❌ ERROR: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def test_full_workflow():
    """Test complete interview workflow."""
    print("\n" + "="*60)
    print("🔄 Testing Full Interview Workflow")
    print("="*60)
    
    try:
        from ai.state import build_initial_state
        from ai.graph import create_interview_graph
        
        # Create initial state
        state = build_initial_state(
            candidate_name="John Doe",
            job_role="Python Developer",
            resume_text="3 years Python, FastAPI, async programming experience",
            difficulty_level=2
        )
        
        # Create and run graph
        graph = create_interview_graph()
        print(f"\n✅ Graph created and compiled")
        
        # Generate first question
        print(f"\n📤 Running graph to generate question...")
        output = graph.invoke(state)
        
        question = output.get("current_question", "")
        print(f"\n✅ First question generated:")
        print(f"   {question}")
        
        if not question:
            print(f"\n❌ ERROR: No question generated!")
            return False
            
        if "challenging project" in question.lower():
            print(f"\n⚠️  WARNING: Using fallback question")
            return False
        
        print(f"\n✅ Workflow test passed!")
        return True
        
    except Exception as e:
        print(f"\n❌ ERROR: {type(e).__name__}: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """Run all tests."""
    print("\n")
    print("╔" + "="*58 + "╗")
    print("║" + " "*15 + "🧪 GEMINI API & QUESTION GENERATION TESTS" + " "*14 + "║")
    print("╚" + "="*58 + "╝")
    
    results = {
        "Gemini API": test_gemini_api(),
        "Question Generation": test_question_generation(),
        "Full Workflow": test_full_workflow(),
    }
    
    print("\n" + "="*60)
    print("📊 Test Results Summary")
    print("="*60)
    
    for test_name, passed in results.items():
        status = "✅ PASSED" if passed else "❌ FAILED"
        print(f"{test_name}: {status}")
    
    all_passed = all(results.values())
    
    print("\n" + "="*60)
    if all_passed:
        print("✅ All tests passed! Questions should be generated dynamically.")
    else:
        print("❌ Some tests failed. Check errors above.")
        print("\nCommon issues:")
        print("1. Invalid GEMINI_API_KEY in .env file")
        print("2. Network connectivity issues")
        print("3. Gemini API is down or rate-limited")
        print("4. Timeout is too short (current: see .env)")
    print("="*60 + "\n")
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
