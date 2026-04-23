"""
State definitions for the dynamic interview workflow.
"""
from __future__ import annotations

from typing import List, Optional, TypedDict


class InterviewTurn(TypedDict, total=False):
    """Represents a single Q&A exchange in the interview."""
    question: str
    answer: str
    score: int
    behaviour_score: int
    difficulty_level: int
    feedback: str
    behaviour_feedback: str
    follow_up_question: str
    follow_up_answer: str
    follow_up_score: int


class InterviewState(TypedDict, total=False):
    """Complete state for the interview workflow."""
    # Question and Answer
    current_question: str
    candidate_answer: str
    
    # Scoring and Evaluation
    score: int
    behaviour_score: int
    difficulty_level: int
    
    # Interview Flow
    interview_history: List[InterviewTurn]
    interview_completed: bool
    completion_reason: str
    
    # Candidate Information
    job_role: str
    candidate_name: str
    candidate_email: str
    resume_text: str
    
    # Configuration
    template_questions: List[str]
    question_index: int
    max_questions: int
    
    # Feedback and Metadata
    feedback: str
    behaviour_feedback: str
    next_action: str
    
    # Follow-up Questions
    follow_up_question: str
    should_ask_followup: bool
    follow_up_answer: str
    
    # Speech-to-Text
    audio_data: Optional[bytes]
    transcribed_text: str
    transcription_confidence: float


def build_initial_state(
    *,
    candidate_name: str,
    job_role: str,
    resume_text: str = "",
    candidate_email: str = "",
    template_questions: Optional[List[str]] = None,
    difficulty_level: int = 1,
    max_questions: int = 5,
) -> InterviewState:
    """
    Create a normalized initial interview state.
    
    Args:
        candidate_name: Name of the candidate
        job_role: Target job role for the interview
        resume_text: Candidate's resume/CV text for context
        candidate_email: Candidate's email address
        template_questions: Pre-defined questions (optional)
        difficulty_level: Starting difficulty (1-5)
        max_questions: Maximum questions to ask
        
    Returns:
        Initialized InterviewState
    """
    return {
        "current_question": "",
        "candidate_answer": "",
        "follow_up_answer": "",
        "score": 0,
        "behaviour_score": 0,
        "difficulty_level": max(1, min(difficulty_level, 5)),
        "interview_history": [],
        "interview_completed": False,
        "completion_reason": "",
        "job_role": job_role or "Professional",
        "candidate_name": candidate_name or "Candidate",
        "candidate_email": candidate_email or "",
        "resume_text": resume_text,
        "template_questions": template_questions or [],
        "question_index": 0,
        "max_questions": max(1, max_questions),
        "feedback": "",
        "behaviour_feedback": "",
        "next_action": "generate_question",
        "follow_up_question": "",
        "should_ask_followup": False,
        "audio_data": None,
        "transcribed_text": "",
        "transcription_confidence": 0.0,
    }
