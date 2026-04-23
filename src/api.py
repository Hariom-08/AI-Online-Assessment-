"""
FastAPI backend for the browser-driven AI interview platform.
"""
from __future__ import annotations

import os
import tempfile
from typing import Optional

from fastapi import FastAPI, File, Form, Header, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from config.database import get_db
from config.settings import DEFAULT_JOB_ROLE, DEFAULT_MAX_QUESTIONS, PROJECT_ROOT
from src.interview_manager import InterviewManager
from src.session_manager import get_session_manager

app = FastAPI(
    title="AI Interview Platform",
    description="Lightweight browser-based AI interviewer using Gemini and LangGraph",
    version="3.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

static_dir = PROJECT_ROOT / "static"
app.mount("/static", StaticFiles(directory=static_dir), name="static")

interview_manager = InterviewManager()
session_manager = get_session_manager()


class SubmitAnswerRequest(BaseModel):
    answer: str


@app.get("/", response_class=FileResponse)
async def root() -> FileResponse:
    return FileResponse(static_dir / "index.html")


@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "AI Interview Platform"}


@app.get("/api/templates")
async def get_available_templates():
    return interview_manager.get_interview_options()


@app.post("/api/admin/templates")
async def create_interview_template(
    template_name: str = Form(...),
    role_title: str = Form(...),
    questions: str = Form(...),
    level: str = Form("junior"),
    description: str = Form(""),
    created_by: str = Form("admin"),
):
    import json

    try:
        questions_list = json.loads(questions)
        if not isinstance(questions_list, list):
            raise ValueError("Questions must be a JSON array")
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid questions format: {exc}") from exc

    result = interview_manager.create_interview_template(
        template_name=template_name,
        role_title=role_title,
        questions=questions_list,
        level=level,
        description=description,
        created_by=created_by,
    )
    if not result["success"]:
        raise HTTPException(status_code=400, detail=result["error"])

    return JSONResponse(content=result, status_code=201)


@app.post("/start-interview")
async def start_interview(
    candidate_name: str = Form(""),
    candidate_email: str = Form(""),
    job_role: str = Form(DEFAULT_JOB_ROLE),
    max_questions: int = Form(DEFAULT_MAX_QUESTIONS),
    template_id: Optional[int] = Form(None),
    file: Optional[UploadFile] = File(None),
):
    tmp_file_path = None
    try:
        resume_file_name = None
        if file is not None:
            with tempfile.NamedTemporaryFile(delete=False) as tmp_file:
                tmp_file.write(await file.read())
                tmp_file_path = tmp_file.name
            resume_file_name = file.filename

        interview_data = interview_manager.create_interview_session_data(
            candidate_name=candidate_name,
            candidate_email=candidate_email,
            job_role=job_role,
            resume_file_path=tmp_file_path,
            resume_file_name=resume_file_name,
            template_id=template_id,
            max_questions=max_questions,
        )
        if not interview_data["success"]:
            raise HTTPException(status_code=400, detail=interview_data["error"])

        session = session_manager.create_session(
            interview_id=interview_data["interview_id"],
            candidate_name=candidate_name or "Candidate",
            job_role=interview_data["job_role"],
            resume_text=interview_data.get("resume_text", ""),
            template_questions=interview_data.get("template_questions", []),
            max_questions=interview_data.get("max_questions", DEFAULT_MAX_QUESTIONS),
        )
        result = session_manager.start_interview(session.session_id)
        if interview_data.get("warning"):
            result["warning"] = interview_data["warning"]
        return JSONResponse(content=result, status_code=200)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        if tmp_file_path and os.path.exists(tmp_file_path):
            os.unlink(tmp_file_path)


@app.post("/submit-answer")
async def submit_answer(
    payload: SubmitAnswerRequest,
    x_session_id: Optional[str] = Header(default=None),
):
    if not x_session_id:
        raise HTTPException(status_code=400, detail="X-Session-ID header is required")
    if not payload.answer.strip():
        raise HTTPException(status_code=400, detail="Answer cannot be empty")

    try:
        result = session_manager.submit_answer(x_session_id, payload.answer)
        return JSONResponse(
            content={
                "next_question": result["next_question"],
                "score": result["score"],
                "behaviour_score": result["behaviour_score"],
                "difficulty_level": result["difficulty_level"],
                "interview_completed": result["interview_completed"],
                "feedback": result["feedback"],
                "behaviour_feedback": result["behaviour_feedback"],
                "questions_asked": result["questions_asked"],
            },
            status_code=200,
        )
    except ValueError as exc:
        status = 404 if "not found" in str(exc).lower() else 400
        raise HTTPException(status_code=status, detail=str(exc)) from exc


@app.post("/end-interview")
async def end_interview(x_session_id: Optional[str] = Header(default=None)):
    if not x_session_id:
        raise HTTPException(status_code=400, detail="X-Session-ID header is required")
    if not session_manager.end_session(x_session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    return {"success": True}


@app.get("/api/interviews/{interview_id}")
async def get_interview(interview_id: int):
    db = get_db()
    interview = db.get_interview(interview_id)
    if not interview:
        raise HTTPException(status_code=404, detail="Interview not found")

    answers = db.get_interview_answers(interview_id)
    return {"interview": dict(interview), "answers": answers, "answer_count": len(answers)}


@app.get("/api/interviews")
async def list_interviews(limit: int = 50):
    db = get_db()
    interviews = db.list_interviews(limit=limit)
    return {"interviews": [dict(item) for item in interviews], "count": len(interviews)}


@app.get("/api/sessions/active")
async def get_active_sessions():
    sessions = session_manager.list_active_sessions()
    return {"sessions": sessions, "count": len(sessions)}


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
