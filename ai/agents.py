"""
Gemini-backed interview agents with dynamic question generation.
"""
from __future__ import annotations

import json
import logging
import re
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FutureTimeoutError
from typing import Any, Dict

import google.generativeai as genai

from config.settings import GEMINI_API_KEY, GEMINI_MODEL, GEMINI_TIMEOUT_SECONDS
from ai.prompts import (
    answer_evaluator_prompt,
    behaviour_analyzer_prompt,
    difficulty_controller_prompt,
    follow_up_question_prompt,
    interview_controller_prompt,
    question_generator_prompt,
)
from ai.state import InterviewState

# Setup logging for debugging
logger = logging.getLogger(__name__)
logger.setLevel(logging.DEBUG)


def _heuristic_answer_evaluation(state: InterviewState) -> Dict[str, Any]:
    """
    Fallback heuristic evaluation when Gemini fails.
    Scores based on answer length, keywords relevant to role, and structure.
    """
    answer = (state.get("candidate_answer") or "").strip()
    role = (state.get("job_role") or "").lower()
    
    # Role-specific keywords for evaluation
    role_keywords = {
        "machine learning engineer": ["model", "feature", "training", "evaluation", "deployment", "dataset", "accuracy", "validation", "metric"],
        "python developer": ["python", "testing", "debug", "async", "api", "package", "test", "unittest"],
        "frontend engineer": ["ui", "component", "state", "accessibility", "performance", "user", "ux", "responsive"],
        "backend engineer": ["api", "database", "service", "scaling", "cache", "reliability", "optimization"],
        "data analyst": ["analysis", "metric", "dashboard", "sql", "insight", "stakeholder", "data", "validation"],
        "devops engineer": ["deployment", "pipeline", "monitoring", "incident", "cloud", "infrastructure", "automation"],
    }
    
    keywords = role_keywords.get(role, [])
    lowered = answer.lower()
    word_count = len(answer.split())
    keyword_hits = sum(1 for keyword in keywords if keyword in lowered)
    
    score = 2
    if word_count >= 30:
        score += 2
    if word_count >= 60:
        score += 2
    if keyword_hits >= 2:
        score += 2
    if keyword_hits >= 4:
        score += 2
    score = max(1, min(score, 10))
    
    if score >= 8:
        feedback = "Excellent answer with strong technical depth and role-specific knowledge."
    elif score >= 6:
        feedback = "Good answer with reasonable technical depth, though some details could be more specific."
    else:
        feedback = "Answer needs more technical depth, structure, and role-specific examples."
    
    return {"score": score, "feedback": feedback}


def _heuristic_behaviour_evaluation(state: InterviewState) -> Dict[str, Any]:
    """
    Fallback heuristic behaviour evaluation when Gemini fails.
    Scores based on clarity, confidence markers, and structured explanation.
    """
    answer = (state.get("candidate_answer") or "").strip()
    lowered = answer.lower()
    word_count = len(answer.split())
    
    # Positive indicators
    confidence_markers = ["i implemented", "we built", "i designed", "i led", "i resolved", "i optimized"]
    structure_markers = ["first", "then", "next", "after that", "because", "therefore", "for example", "specifically"]
    
    confidence_hits = sum(1 for marker in confidence_markers if marker in lowered)
    structure_hits = sum(1 for marker in structure_markers if marker in lowered)
    
    score = 2
    if word_count >= 25:
        score += 2
    if word_count >= 50:
        score += 2
    if confidence_hits >= 1:
        score += 1
    if confidence_hits >= 2:
        score += 1
    if structure_hits >= 1:
        score += 1
    if structure_hits >= 3:
        score += 1
    score = max(1, min(score, 10))
    
    if score >= 8:
        feedback = "Clear, confident, and well-structured communication."
    elif score >= 6:
        feedback = "Communication is understandable, though could be more structured or confident."
    else:
        feedback = "Communication needs more clarity, structure, and confidence."
    
    return {"behaviour_score": score, "behaviour_feedback": feedback}



class GeminiJSONAgent:
    """Helper around Gemini that returns JSON dictionaries with improved error handling."""

    def __init__(self) -> None:
        if not GEMINI_API_KEY:
            raise ValueError("GEMINI_API_KEY is required for the AI interview workflow.")

        genai.configure(api_key=GEMINI_API_KEY)
        self.model = genai.GenerativeModel(GEMINI_MODEL)
        logger.info(f"✅ GeminiJSONAgent initialized with model: {GEMINI_MODEL}")

    def invoke_json(self, prompt: str, fallback: Dict[str, Any]) -> Dict[str, Any]:
        """
        Invoke Gemini with timeout and fallback support.
        
        Args:
            prompt: The prompt to send to Gemini
            fallback: Fallback dictionary if Gemini fails
            
        Returns:
            JSON response from Gemini or fallback
        """
        executor = ThreadPoolExecutor(max_workers=1)
        future = None
        try:
            logger.debug(f"📤 Sending prompt to Gemini (timeout: {GEMINI_TIMEOUT_SECONDS}s)...")
            future = executor.submit(self.model.generate_content, prompt)
            response = future.result(timeout=GEMINI_TIMEOUT_SECONDS)
            text = getattr(response, "text", "") or ""
            
            logger.debug(f"📥 Received response from Gemini (length: {len(text)} chars)")
            
            if not text:
                logger.warning("⚠️ Gemini returned empty response, using fallback")
                return fallback
                
            payload = self._extract_json(text)
            
            if not payload:
                logger.warning("⚠️ Failed to extract JSON from Gemini response, using fallback")
                logger.debug(f"Response text: {text[:200]}...")
                return fallback
                
            logger.debug(f"✅ Successfully extracted JSON from Gemini response")
            return {**fallback, **payload}
            
        except FutureTimeoutError:
            logger.error(f"❌ Gemini API timeout after {GEMINI_TIMEOUT_SECONDS}s")
            if future is not None:
                future.cancel()
            executor.shutdown(wait=False, cancel_futures=True)
            return fallback
            
        except Exception as e:
            logger.error(f"❌ Gemini API error: {type(e).__name__}: {str(e)}")
            executor.shutdown(wait=False, cancel_futures=True)
            return fallback
            
        finally:
            executor.shutdown(wait=False, cancel_futures=True)

    @staticmethod
    def _extract_json(text: str) -> Dict[str, Any]:
        """Extract JSON from text with multiple fallback strategies."""
        text = text.strip()
        if not text:
            return {}

        # Try fenced JSON code block
        fenced_match = re.search(r"```(?:json)?\s*(\{.*?\})\s*```", text, re.DOTALL)
        if fenced_match:
            try:
                result = json.loads(fenced_match.group(1))
                logger.debug("✅ Extracted JSON from fenced code block")
                return result
            except json.JSONDecodeError as e:
                logger.debug(f"Failed to parse fenced JSON: {e}")

        # Try direct JSON object
        try:
            direct_match = re.search(r"\{.*\}", text, re.DOTALL)
            if direct_match:
                result = json.loads(direct_match.group(0))
                logger.debug("✅ Extracted JSON from direct match")
                return result
        except json.JSONDecodeError as e:
            logger.debug(f"Failed to parse direct JSON: {e}")

        # Try parsing entire text as JSON
        try:
            result = json.loads(text)
            logger.debug("✅ Parsed entire text as JSON")
            return result
        except json.JSONDecodeError as e:
            logger.debug(f"Failed to parse entire text as JSON: {e}")
            return {}



class InterviewAgents:
    """Collection of AI agents used by the LangGraph workflow for dynamic interview generation."""

    def __init__(self) -> None:
        self.client: GeminiJSONAgent | None = None

    def _client(self) -> GeminiJSONAgent:
        if self.client is None:
            self.client = GeminiJSONAgent()
        return self.client

    def question_generator(self, state: InterviewState) -> Dict[str, Any]:
        """
        Generate the next interview question dynamically using Gemini.
        Considers role, resume, difficulty, and interview history.
        """
        job_role = state.get("job_role", "Professional")
        difficulty = state.get("difficulty_level", 1)
        question_num = len(state.get("interview_history", [])) + 1
        
        logger.info(f"🎯 Generating question #{question_num} for {job_role} (difficulty {difficulty}/5)")
        
        fallback_question = f"Tell me about a challenging project you worked on as a {job_role}."
        
        result = self._client().invoke_json(
            question_generator_prompt(state),
            fallback={"question": fallback_question},
        )
        
        question = str(result.get("question", "")).strip()
        
        if question == fallback_question:
            logger.warning(f"⚠️ Using fallback question: {question}")
        else:
            logger.info(f"✅ Generated question: {question[:100]}...")
        
        return {
            "current_question": question,
            "follow_up_question": "",  # Will be set after answer evaluation if needed
        }

    def answer_evaluator(self, state: InterviewState) -> Dict[str, Any]:
        """
        Evaluate candidate answer for technical accuracy, depth, and relevance.
        Returns score (1-10) and feedback.
        """
        fallback = _heuristic_answer_evaluation(state)
        result = self._client().invoke_json(
            answer_evaluator_prompt(state),
            fallback=fallback,
        )
        
        score = result.get("score", fallback["score"])
        try:
            score = max(1, min(int(score), 10))
        except (ValueError, TypeError):
            score = fallback["score"]
        
        return {
            "score": score,
            "feedback": str(result.get("feedback", fallback["feedback"])).strip(),
        }

    def behaviour_analyzer(self, state: InterviewState) -> Dict[str, Any]:
        """
        Analyze candidate's communication style, confidence, and structure.
        Returns behaviour_score (1-10) and behaviour_feedback.
        """
        fallback = _heuristic_behaviour_evaluation(state)
        result = self._client().invoke_json(
            behaviour_analyzer_prompt(state),
            fallback=fallback,
        )
        
        score = result.get("behaviour_score", fallback["behaviour_score"])
        try:
            score = max(1, min(int(score), 10))
        except (ValueError, TypeError):
            score = fallback["behaviour_score"]
        
        return {
            "behaviour_score": score,
            "behaviour_feedback": str(result.get("behaviour_feedback", fallback["behaviour_feedback"])).strip(),
        }

    def follow_up_generator(self, state: InterviewState) -> Dict[str, Any]:
        """
        Generate contextual follow-up question based on answer quality and depth.
        Only generates follow-up if answer quality is above threshold (score >= 5).
        """
        score = state.get("score", 0)
        
        # Only generate follow-up for reasonably good answers
        if score < 5:
            return {"follow_up_question": "", "should_ask_followup": False}
        
        result = self._client().invoke_json(
            follow_up_question_prompt(state),
            fallback={"follow_up_question": "", "should_ask_followup": False},
        )
        
        follow_up = str(result.get("follow_up_question", "")).strip()
        should_followup = bool(result.get("should_ask_followup", False))
        
        return {
            "follow_up_question": follow_up if should_followup else "",
            "should_ask_followup": should_followup,
        }

    def difficulty_controller(self, state: InterviewState) -> Dict[str, Any]:
        """
        Dynamically adjust difficulty level based on performance.
        Considers both technical score and behaviour score.
        """
        current = state.get("difficulty_level", 1)
        score = state.get("score", 0)
        behaviour_score = state.get("behaviour_score", 0)
        
        # Calculate average of both scores
        average = (score + behaviour_score) / 2 if (score and behaviour_score) else score
        questions_answered = len(state.get("interview_history", []))
        
        # Difficulty adjustment logic with early stability
        if questions_answered < 2:
            # Be conservative in first two questions
            if average >= 9:
                current = min(5, current + 1)
        else:
            # More aggressive adjustment after stabilization
            if average >= 8.5:
                current = min(5, current + 1)
            elif average >= 7:
                current = min(5, current + 1)
            elif average <= 4:
                current = max(1, current - 1)
            elif average <= 3:
                current = max(1, current - 1)
        
        new_difficulty = max(1, min(current, 5))
        
        return {
            "difficulty_level": new_difficulty,
            "adjusted_from": current,
        }

    def interview_controller(self, state: InterviewState) -> Dict[str, Any]:
        """
        Determine whether interview should continue or end.
        Considers max questions, candidate exit signals, and interview balance.
        """
        answer_text = (state.get("candidate_answer") or "").lower()
        history = state.get("interview_history", [])
        max_questions = state.get("max_questions", 5)
        
        # Check for explicit exit signals
        exit_signals = [
            "stop interview",
            "end interview",
            "quit",
            "no more questions",
            "that's all",
            "i'm done",
            "no further questions",
        ]
        
        if any(signal in answer_text for signal in exit_signals):
            return {
                "interview_completed": True,
                "completion_reason": "Candidate requested end",
            }
        
        # Check if max questions reached
        if len(history) >= max_questions:
            return {
                "interview_completed": True,
                "completion_reason": "Maximum questions reached",
            }
        
        # Continue interview
        return {
            "interview_completed": False,
            "completion_reason": "Continuing interview",
        }

