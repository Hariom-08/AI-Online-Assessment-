"""
Prompt builders for Gemini-powered interview agents with dynamic question generation.
"""
from __future__ import annotations

from typing import List

from ai.state import InterviewState, InterviewTurn


def _history_block(history: List[InterviewTurn]) -> str:
    """Format interview history for context."""
    if not history:
        return "No previous interview turns yet."

    lines = []
    for idx, turn in enumerate(history, start=1):
        lines.append(
            "\n".join(
                [
                    f"Turn {idx}:",
                    f"  Question: {turn.get('question', '')}",
                    f"  Answer: {turn.get('answer', '')}",
                    f"  Technical Score: {turn.get('score', 'N/A')}/10",
                    f"  Behaviour Score: {turn.get('behaviour_score', 'N/A')}/10",
                ]
            )
        )
    return "\n".join(lines)


def question_generator_prompt(state: InterviewState) -> str:
    """
    Prompt for generating contextual interview questions.
    Takes into account role, resume, difficulty, and interview history.
    """
    resume_context = (state.get("resume_text", "") or "").strip()
    history = state.get("interview_history", [])
    difficulty = state.get("difficulty_level", 1)
    role = state.get("job_role", "Professional")
    question_number = len(history) + 1
    max_questions = state.get("max_questions", 5)

    difficulty_guidance = {
        1: "Very fundamental - focus on basic concepts and experiences.",
        2: "Beginner to intermediate - mix of basics and some technical depth.",
        3: "Intermediate - balance fundamental and advanced topics.",
        4: "Advanced - focus on complex problem-solving and edge cases.",
        5: "Expert level - deep technical knowledge, architecture, and optimization.",
    }

    return f"""
You are an expert interview question generator for technical roles.
Generate a single professional interview question appropriate for the context.

IMPORTANT: Return ONLY valid JSON with exactly this structure:
{{
  "question": "Your interview question here"
}}

Candidate Information:
- Job Role: {role}
- Question Number: {question_number} of {max_questions}
- Difficulty Level: {difficulty}/5 ({difficulty_guidance.get(difficulty, 'Unknown')})
- Candidate Name: {state.get("candidate_name", "Candidate")}

Resume/Background:
{resume_context if resume_context else "No resume provided."}

Previous Interview History:
{_history_block(history)}

Question Generation Rules:
1. Generate a natural, conversational question suitable for {role}
2. Avoid repeating any previous questions from the history
3. Match the difficulty level: {difficulty_guidance.get(difficulty, 'Intermediate')}
4. If resume context exists, personalize based on their experience
5. Ask about specific experiences, technologies, or problem-solving approaches
6. Make it open-ended to allow detailed answers (30-60 seconds)
7. Progress logically through the interview

DO NOT include any markdown, code blocks, or explanations.
Return ONLY the JSON object.
""".strip()


def answer_evaluator_prompt(state: InterviewState) -> str:
    """
    Prompt for evaluating candidate answer quality.
    Scores technical accuracy, depth, and relevance.
    """
    return f"""
You are an expert technical interviewer evaluating candidate responses.
Score the answer on technical accuracy, depth, and job relevance.

IMPORTANT: Return ONLY valid JSON with exactly this structure:
{{
  "score": 7,
  "feedback": "Your feedback here"
}}

Context:
- Job Role: {state.get("job_role", "Professional")}
- Difficulty Level: {state.get("difficulty_level", 1)}/5
- Current Question: {state.get("current_question", "")}

Candidate Answer:
"{state.get("candidate_answer", "")}"

Scoring Guidelines:
- 1-2: Irrelevant or incorrect; misses the core of the question
- 3-4: Some relevance but significant gaps; missing technical depth
- 5-6: Partially correct; missing details or specificity
- 7-8: Good answer with solid technical depth and relevant examples
- 9-10: Excellent; comprehensive, specific, and demonstrates deep understanding

Provide:
1. A score from 1-10
2. Brief, actionable feedback (1-2 sentences)

DO NOT include markdown or explanations.
Return ONLY the JSON object.
""".strip()


def behaviour_analyzer_prompt(state: InterviewState) -> str:
    """
    Prompt for analyzing communication style and confidence.
    Evaluates clarity, structure, and communication confidence.
    """
    return f"""
You are an expert at evaluating communication skills in interviews.
Analyze the candidate's response for clarity, confidence, and structured thinking.

IMPORTANT: Return ONLY valid JSON with exactly this structure:
{{
  "behaviour_score": 7,
  "behaviour_feedback": "Your feedback here"
}}

Context:
- Job Role: {state.get("job_role", "Professional")}
- Question: {state.get("current_question", "")}

Candidate Answer:
"{state.get("candidate_answer", "")}"

Communication Scoring Guidelines:
- 1-2: Very unclear, extremely hesitant, disorganized thoughts
- 3-4: Unclear or fragmented; limited confidence
- 5-6: Understandable but somewhat unstructured; moderate confidence
- 7-8: Clear and well-structured; good confidence and clarity
- 9-10: Excellent clarity, high confidence, well-organized narrative

Evaluate:
1. Clarity of communication
2. Confidence markers (e.g., "I implemented", "We designed")
3. Structured thinking (e.g., "First... Then... Because")
4. Appropriate pace and detail level

Provide:
1. A score from 1-10
2. Brief feedback on communication (1-2 sentences)

DO NOT include markdown or explanations.
Return ONLY the JSON object.
""".strip()


def follow_up_question_prompt(state: InterviewState) -> str:
    """
    Prompt for generating contextual follow-up questions.
    Only called for good answers to probe deeper.
    """
    current_q = state.get("current_question", "")
    answer = state.get("candidate_answer", "")
    score = state.get("score", 0)
    
    return f"""
You are an expert technical interviewer skilled at asking probing follow-up questions.
Generate a follow-up question to deepen understanding of the candidate's answer.

IMPORTANT: Return ONLY valid JSON with exactly this structure:
{{
  "follow_up_question": "Your follow-up question or empty string if not needed",
  "should_ask_followup": true
}}

Context:
- Job Role: {state.get("job_role", "Professional")}
- Difficulty Level: {state.get("difficulty_level", 1)}/5
- Technical Score of Previous Answer: {score}/10

Original Question:
"{current_q}"

Candidate Answer:
"{answer}"

Follow-up Rules:
1. Only generate a follow-up if the answer shows depth (score >= 5)
2. Ask to probe deeper into the candidate's understanding
3. Challenge assumptions or ask about edge cases
4. Make it natural and conversational
5. If no good follow-up is needed, return empty string and false

Examples of good follow-ups:
- "You mentioned X, how would you handle Y situation?"
- "What were the main tradeoffs in your approach?"
- "How did you debug when something went wrong?"
- "What would you do differently next time?"

DO NOT include markdown or explanations.
Return ONLY the JSON object.
""".strip()


def difficulty_controller_prompt(state: InterviewState) -> str:
    """
    Prompt for AI-assisted difficulty adjustment.
    Considers performance trends and interview progression.
    """
    history = state.get("interview_history", [])
    current_difficulty = state.get("difficulty_level", 1)
    latest_score = state.get("score", 0)
    latest_behaviour = state.get("behaviour_score", 0)
    
    return f"""
You are an expert interview coordinator adjusting difficulty dynamically.
Recommend difficulty for the next question based on performance.

IMPORTANT: Return ONLY valid JSON with exactly this structure:
{{
  "difficulty_level": 3,
  "reason": "Brief explanation"
}}

Current Status:
- Current Difficulty: {current_difficulty}/5
- Questions Asked: {len(history)}
- Latest Technical Score: {latest_score}/10
- Latest Behaviour Score: {latest_behaviour}/10

Performance Trend:
{_history_block(history) if history else "No history yet"}

Adjustment Guidelines:
- Increase difficulty if performance is strong (average score >= 8)
- Keep steady if performance is mixed (5-7 average)
- Decrease if performance is weak (average < 5)
- Be conservative in first 2 questions
- Keep difficulty between 1-5

DO NOT include markdown or explanations.
Return ONLY the JSON object.
""".strip()


def interview_controller_prompt(state: InterviewState) -> str:
    """
    Prompt for determining interview continuation.
    """
    turns_completed = len(state.get("interview_history", []))
    max_questions = state.get("max_questions", 5)
    return f"""
You are the interview_controller agent.
Decide whether the interview should continue or end.

Return JSON with:
{{
  "interview_completed": false,
  "reason": "short explanation"
}}

Turns completed: {turns_completed}
Maximum questions: {max_questions}
Latest score: {state.get("score", 0)}
Latest behaviour score: {state.get("behaviour_score", 0)}

Rules:
- End the interview when the planned number of questions has been reached.
- You may also end early if the answer indicates the candidate wants to stop.
- Otherwise continue.
""".strip()
