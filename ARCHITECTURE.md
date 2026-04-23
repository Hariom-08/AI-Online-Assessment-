
# AI Interview Platform - Enhanced Architecture

## Overview

The AI Interview Platform has been completely refactored to provide a **fully dynamic, Gemini-powered interview experience** using LangGraph for orchestration. This replaces the previous hardcoded question bank approach with intelligent, context-aware question generation.

## Key Improvements

### 1. **Dynamic Question Generation** ✨
- **Before**: 5 hardcoded questions per role
- **After**: Unlimited questions generated dynamically using Gemini API
- Questions adapt based on:
  - Job role and skill level
  - Candidate's resume/background
  - Current difficulty level (1-5)
  - Interview history and previous answers
  - Specific experience mentioned

**Example Flow:**
```
Candidate: "Backend Engineer with 5 years experience"
Resume: [Python, Go, PostgreSQL, Kubernetes experience]
Difficulty: 3/5

Generated Question: "You mentioned using PostgreSQL at scale. 
How did you approach database optimization when query 
performance became a bottleneck in your previous role?"
```

### 2. **Contextual Follow-up Questions**
- Automatically generates follow-up questions based on answer quality
- Only asks follow-ups for good answers (score >= 5/10)
- Probes deeper into understanding:
  - Edge cases and tradeoffs
  - Problem-solving approach
  - Technical decision reasoning
  
**Example:**
```
Initial Question: "Tell me about a challenging project you led."
Quality Score: 7/10

Generated Follow-up: "You mentioned dealing with performance 
issues. How did you identify the root cause, and what metrics 
did you use to validate your solution?"
```

### 3. **Dual Technical & Behavioral Evaluation**
Each answer is scored on two dimensions:

#### **Technical Score (1-10)**
- Accuracy and relevance of content
- Technical depth and specificity
- Problem-solving approach
- Role-specific knowledge

#### **Behavioral Score (1-10)**
- Clarity of communication
- Confidence indicators ("I implemented", "I designed")
- Structured thinking (first, then, because, for example)
- Presence of concrete examples

### 4. **Dynamic Difficulty Adjustment**
The system automatically adjusts difficulty based on performance:

```
Difficulty Levels:
1 - Fundamentals and basic concepts
2 - Beginner to intermediate 
3 - Intermediate (balanced)
4 - Advanced technical topics
5 - Expert-level deep knowledge

Adjustment Logic:
Average Score >= 8.5: Increase difficulty
Average Score 7-8: Maintain or slightly increase
Average Score 5-7: Maintain current level
Average Score 4-5: Decrease difficulty
Average Score < 4: Decrease difficulty
```

### 5. **Proper LangGraph Workflow**
Replaced the previous simple graph with a sophisticated multi-node workflow:

```
┌─────────────┐
│   START     │
└──────┬──────┘
       │
       ▼
┌──────────────┐
│route_action  │◄─────────────────┐
└──┬─────────┬─┘                  │
   │         │                    │
   │         └──► generate_question
   │             └──► END (return question)
   │
   └──► evaluate_answer
        │
        ├──► assess_behaviour
        │
        ├──► generate_followup
        │
        ├──► update_history
        │
        ├──► adjust_difficulty
        │
        └──► check_completion
             ├──► END (interview complete)
             │
             └──► (loop back if continuing)
```

**Node Responsibilities:**
- `route_action`: Determine if generating new question or evaluating answer
- `generate_question`: Use Gemini to create contextual question
- `evaluate_answer`: Score technical accuracy and depth (1-10)
- `assess_behaviour`: Analyze communication style (1-10)
- `generate_followup`: Optionally create probing follow-up
- `update_history`: Record Q&A turn with all scores
- `adjust_difficulty`: Dynamically adjust next question difficulty
- `check_completion`: Determine if interview should continue or end

### 6. **Speech-to-Text Integration**
New `src/speech_to_text.py` module provides multiple transcription backends:

```python
# Backend Options:
1. Gemini API - Use Gemini's multimodal capabilities
2. Google Cloud Speech-to-Text - Dedicated speech service
3. Web Speech API - Browser-based (client-side)

# Usage:
from src.speech_to_text import initialize_speech_transcriber

transcriber = initialize_speech_transcriber(backend="gemini")
text, confidence = transcriber.transcribe_audio(audio_bytes)
```

### 7. **Enhanced State Management**
New fields in `InterviewState`:

```python
# Follow-up Question Support
follow_up_question: str          # Generated follow-up question
should_ask_followup: bool        # Whether to ask follow-up
follow_up_answer: str            # Candidate's follow-up response
follow_up_score: int             # Score of follow-up answer

# Speech-to-Text
audio_data: Optional[bytes]      # Raw audio data
transcribed_text: str            # Transcribed from audio
transcription_confidence: float   # Confidence 0.0-1.0

# Additional Metadata
candidate_email: str             # Candidate's email
completion_reason: str           # Why interview ended
```

## Usage Examples

### Starting an Interview
```python
from ai.state import build_initial_state
from ai.graph import create_interview_graph

# Create initial state
state = build_initial_state(
    candidate_name="John Doe",
    job_role="Backend Engineer",
    resume_text="5 years Python, Go, PostgreSQL experience...",
    max_questions=5,
    difficulty_level=2
)

# Create and run graph
graph = create_interview_graph()

# Generate first question
output = graph.invoke(state)
print(output["current_question"])
```

### Processing Answer
```python
# Update state with candidate answer
state["candidate_answer"] = "I led a project to optimize our database queries..."

# Run graph to evaluate
output = graph.invoke(state)

print(f"Technical Score: {output['score']}/10")
print(f"Feedback: {output['feedback']}")
print(f"Behavior Score: {output['behaviour_score']}/10")

if output.get("follow_up_question"):
    print(f"Follow-up: {output['follow_up_question']}")
```

## Prompts Architecture

All prompts are now in `ai/prompts.py` with:

1. **question_generator_prompt** - Contextual question generation
2. **answer_evaluator_prompt** - Technical accuracy evaluation
3. **behaviour_analyzer_prompt** - Communication assessment
4. **follow_up_question_prompt** - Contextual follow-up generation
5. **difficulty_controller_prompt** - Adaptive difficulty adjustment
6. **interview_controller_prompt** - Interview flow control

Each prompt includes:
- Clear JSON response format requirements
- Role and context information
- Scoring guidelines
- Specific evaluation criteria
- Safety constraints (no markdown, format enforcement)

## Agent Capabilities

### GeminiJSONAgent
Robust Gemini API wrapper with:
- Timeout handling (configurable via `GEMINI_TIMEOUT_SECONDS`)
- Fallback support if API fails
- Multiple JSON extraction strategies
- Thread-safe concurrent execution

### InterviewAgents
Collection of specialized agents:

1. **question_generator** - Generates contextual questions
2. **answer_evaluator** - Technical scoring with heuristic fallback
3. **behaviour_analyzer** - Communication style analysis
4. **follow_up_generator** - Contextual follow-up creation
5. **difficulty_controller** - Dynamic difficulty adjustment
6. **interview_controller** - Interview flow management

## Heuristic Fallbacks

When Gemini API fails or times out:

### Answer Evaluation Fallback
- Scores based on word count, keyword hits, and structure
- Role-specific keyword matching
- Confidence markers and example detection

### Behaviour Evaluation Fallback  
- Analyzes answer length and structure
- Detects action indicators ("I implemented", "I designed")
- Scores based on clarity signals

## Configuration

Set in `config/settings.py`:
```python
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
GEMINI_MODEL = "gemini-1.5-flash"  # or "gemini-2.0-flash"
GEMINI_TIMEOUT_SECONDS = 30
```

## Interview Flow

### Standard Flow
```
1. START
2. ROUTE: Check if answer exists
   - No: Go to Generate
   - Yes: Go to Evaluate
3. GENERATE: Create next question
4. END (wait for answer)
5. EVALUATE: Score technical accuracy
6. ANALYZE: Assess behavior/communication
7. FOLLOW-UP: Generate optional follow-up
8. UPDATE: Record turn in history
9. ADJUST: Modify difficulty if needed
10. CHECK: Continue or end interview?
    - Continue: Go back to Generate
    - End: FINISHED
```

### Follow-up Flow (Alternative)
```
1. After evaluation, if follow-up generated
2. Ask follow-up question to candidate
3. Receive follow-up answer
4. Evaluate follow-up separately
5. Update history with both Q&A pairs
6. Continue interview
```

## Performance Considerations

### Token Usage
- First question: ~500-800 tokens
- Subsequent questions: ~1000-1500 tokens (includes history)
- Answer evaluation: ~500-800 tokens
- Follow-up generation: ~400-600 tokens

### Optimization Tips
1. Use shorter resumes (summary vs full text)
2. Limit interview history display in prompts
3. Use `gemini-1.5-flash` for faster/cheaper inference
4. Cache frequently generated follow-ups

## Migration Guide

### From Old System to New

**Old State (with hardcoded questions):**
```python
state = {
    "current_question": "",
    "template_questions": ["Question 1", "Question 2"],  # Fixed list
    "question_index": 0,
    # ... rest of state
}
```

**New State (with dynamic generation):**
```python
state = {
    "current_question": "",
    "template_questions": [],  # Empty - all generated
    "follow_up_question": "",  # New
    "should_ask_followup": False,  # New
    "transcribed_text": "",  # New for speech
    # ... rest of state
}
```

### Updated Graph Invocation
```python
# Both start and answer submission use same graph now
graph = create_interview_graph()

# First call - generates initial question
output = graph.invoke(state)

# Update with answer
state["candidate_answer"] = "..."

# Next call - evaluates and decides next action
output = graph.invoke(state)
```

## Testing

```python
# Test dynamic question generation
def test_question_generation():
    from ai.agents import InterviewAgents
    agents = InterviewAgents()
    
    state = build_initial_state(
        candidate_name="Test",
        job_role="Python Developer",
        resume_text="2 years Python, Django",
        difficulty_level=2
    )
    
    result = agents.question_generator(state)
    assert result["current_question"]
    assert len(result["current_question"]) > 20

# Test answer evaluation
def test_answer_evaluation():
    agents = InterviewAgents()
    
    state = build_initial_state(...)
    state["current_question"] = "Tell me about a project."
    state["candidate_answer"] = "I built a web app using Django..."
    
    result = agents.answer_evaluator(state)
    assert 1 <= result["score"] <= 10
    assert result["feedback"]
```

## Future Enhancements

1. **Video Analysis** - Analyze candidate's body language and expressions
2. **Voice Tonality** - Assess confidence through speech analysis
3. **Custom Scoring Weights** - Allow different roles to weight scores differently
4. **Interview Analytics** - Generate reports with trends and recommendations
5. **Multi-language Support** - Support interviews in different languages
6. **Real-time Feedback** - Provide live guidance during interview

## Troubleshooting

### Issue: Questions repeat
- **Cause**: History not properly accumulated
- **Fix**: Ensure `update_history` is called and state is preserved

### Issue: Low difficulty doesn't adjust
- **Cause**: Adjustment only happens after sufficient history
- **Fix**: Wait 2-3 questions before major difficulty changes

### Issue: Gemini API timeout
- **Cause**: Network or API overload
- **Fix**: System uses heuristic fallback automatically

### Issue: Poor transcription
- **Cause**: Audio quality or background noise
- **Fix**: Try different transcriber backend (Google Cloud more robust)

---

**Version**: 3.0.0  
**Last Updated**: 2024  
**Status**: Production-Ready
