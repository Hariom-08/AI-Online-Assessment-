"""
Session management for browser-driven AI interviews.
"""
from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

from ai.graph import create_interview_graph
from ai.state import InterviewState, build_initial_state
from config.database import get_db


@dataclass
class InterviewSession:
    session_id: str
    interview_id: int
    candidate_name: str
    state: InterviewState
    created_at: datetime = field(default_factory=datetime.utcnow)
    started_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    status: str = "waiting"

    def start(self) -> None:
        self.started_at = datetime.utcnow()
        self.status = "active"

    def end(self) -> None:
        self.ended_at = datetime.utcnow()
        self.status = "completed"

    def to_dict(self) -> Dict[str, Any]:
        return {
            "session_id": self.session_id,
            "interview_id": self.interview_id,
            "candidate_name": self.candidate_name,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "ended_at": self.ended_at.isoformat() if self.ended_at else None,
            "state": self.state,
        }


class SessionManager:
    """Holds active interview sessions and runs the LangGraph workflow."""

    def __init__(self) -> None:
        self.sessions: Dict[str, InterviewSession] = {}
        self.db = get_db()
        self.graph = create_interview_graph()

    def create_session(
        self,
        *,
        interview_id: int,
        candidate_name: str,
        job_role: str,
        resume_text: str = "",
        template_questions: Optional[list[str]] = None,
        max_questions: int = 5,
    ) -> InterviewSession:
        session_id = str(uuid.uuid4())
        state = build_initial_state(
            candidate_name=candidate_name.strip() or f"candidate-{interview_id}",
            job_role=job_role,
            resume_text=resume_text,
            template_questions=template_questions,
            max_questions=max_questions,
        )
        session = InterviewSession(
            session_id=session_id,
            interview_id=interview_id,
            candidate_name=state["candidate_name"],
            state=state,
        )
        self.sessions[session_id] = session
        return session

    def get_session(self, session_id: str) -> Optional[InterviewSession]:
        return self.sessions.get(session_id)

    def start_interview(self, session_id: str) -> Dict[str, Any]:
        session = self.get_session(session_id)
        if not session:
            raise ValueError("Session not found")

        if session.status == "waiting":
            session.start()
            self.db.update_interview_status(session.interview_id, "active")

        session.state = self.graph.invoke(session.state)
        return self._build_response(session)

    def submit_answer(self, session_id: str, answer: str) -> Dict[str, Any]:
        session = self.get_session(session_id)
        if not session:
            raise ValueError("Session not found")

        if session.status == "waiting":
            session.start()
            self.db.update_interview_status(session.interview_id, "active")

        previous_question = session.state.get("current_question", "")
        session.state["candidate_answer"] = answer.strip()
        session.state = self.graph.invoke(session.state)

        history = session.state.get("interview_history", [])
        if history:
            latest_turn = history[-1]
            if latest_turn.get("question") == previous_question and latest_turn.get("answer") == answer.strip():
                self.db.add_answer(
                    interview_id=session.interview_id,
                    question=latest_turn.get("question", ""),
                    answer=latest_turn.get("answer", ""),
                    question_order=max(0, len(history) - 1),
                )

        if session.state.get("interview_completed"):
            session.end()
            self.db.update_interview_status(session.interview_id, "completed")

        return self._build_response(session)

    def end_session(self, session_id: str) -> bool:
        session = self.get_session(session_id)
        if not session:
            return False

        session.state["interview_completed"] = True
        session.end()
        self.db.update_interview_status(session.interview_id, "completed")
        return True

    def list_active_sessions(self) -> list[Dict[str, Any]]:
        return [session.to_dict() for session in self.sessions.values() if session.status == "active"]

    def cleanup_expired_sessions(self, expire_after_minutes: int = 120) -> int:
        now = datetime.utcnow()
        expired = []
        for session_id, session in self.sessions.items():
            if session.status == "completed" and session.ended_at:
                if now - session.ended_at > timedelta(minutes=expire_after_minutes):
                    expired.append(session_id)

        for session_id in expired:
            del self.sessions[session_id]

        return len(expired)

    def _build_response(self, session: InterviewSession) -> Dict[str, Any]:
        state = session.state
        next_question = "" if state.get("interview_completed") else state.get("current_question", "")
        return {
            "session_id": session.session_id,
            "interview_id": session.interview_id,
            "question": state.get("current_question", ""),
            "next_question": next_question,
            "score": state.get("score", 0),
            "behaviour_score": state.get("behaviour_score", 0),
            "difficulty_level": state.get("difficulty_level", 1),
            "interview_completed": state.get("interview_completed", False),
            "feedback": state.get("feedback", ""),
            "behaviour_feedback": state.get("behaviour_feedback", ""),
            "questions_asked": len(state.get("interview_history", [])),
            "status": session.status,
        }


_session_manager: Optional[SessionManager] = None


def get_session_manager() -> SessionManager:
    global _session_manager
    if _session_manager is None:
        _session_manager = SessionManager()
    return _session_manager
