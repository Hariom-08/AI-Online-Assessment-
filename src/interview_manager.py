"""
Interview management for browser-driven AI interviews.
"""
from __future__ import annotations

import json
import os
from typing import Any, Dict, Optional

from config.database import get_db
from src.utils import (
    extract_text_from_file,
    save_uploaded_resume,
    validate_resume_file,
)


class InterviewManager:
    """Creates interview records and manages templates/resumes."""

    def __init__(self) -> None:
        self.db = get_db()

    def create_interview_session_data(
        self,
        *,
        candidate_name: str,
        candidate_email: str = "",
        job_role: str = "",
        resume_file_path: Optional[str] = None,
        resume_file_name: Optional[str] = None,
        template_id: Optional[int] = None,
        max_questions: int = 5,
    ) -> Dict[str, Any]:
        resume_text = ""
        saved_path = ""
        template = None
        template_questions = []
        warning = ""

        try:
            if resume_file_path and resume_file_name:
                is_valid, error_msg = validate_resume_file(resume_file_path, resume_file_name)
                if not is_valid:
                    return {"success": False, "error": error_msg}

                file_ext = resume_file_name.split(".")[-1].lower()
                resume_text, extract_error = extract_text_from_file(resume_file_path, file_ext)
                if not resume_text:
                    warning = extract_error or (
                        "Resume text could not be extracted. The interview will continue "
                        "using the selected role and template context only."
                    )

                saved_path = save_uploaded_resume(resume_file_path, resume_file_name)
                self.db.create_resume(
                    file_name=resume_file_name,
                    file_path=saved_path,
                    file_size=os.path.getsize(resume_file_path),
                    candidate_name=candidate_name,
                    candidate_email=candidate_email,
                    extracted_text=resume_text,
                )

            if template_id is not None:
                template = self.db.get_interview_template(template_id)
                if not template:
                    return {"success": False, "error": "Template not found"}

                raw_questions = template.get("questions", "[]")
                template_questions = json.loads(raw_questions) if isinstance(raw_questions, str) else list(raw_questions)
                if not job_role:
                    job_role = template.get("role_title", "")

            interview_id = self.db.create_interview(
                candidate_name=candidate_name,
                email=candidate_email,
                resume_path=saved_path,
                resume_text=resume_text,
                interview_template_id=template_id,
                notes=f"Browser interview for role: {job_role or 'Generalist'}",
            )

            return {
                "success": True,
                "interview_id": interview_id,
                "job_role": job_role or "Generalist",
                "resume_text": resume_text,
                "template": template,
                "template_questions": template_questions,
                "max_questions": max_questions,
                "warning": warning,
            }
        except Exception as exc:
            return {"success": False, "error": f"Error creating interview: {exc}"}

    def get_interview_options(self) -> Dict[str, Any]:
        try:
            templates = self.db.list_interview_templates(active_only=True)
            return {"success": True, "templates": templates, "template_count": len(templates)}
        except Exception as exc:
            return {"success": False, "templates": [], "error": f"Error retrieving templates: {exc}"}

    def create_interview_template(
        self,
        template_name: str,
        role_title: str,
        questions: list[str],
        level: str = "junior",
        description: str = "",
        created_by: str = "admin",
    ) -> Dict[str, Any]:
        try:
            template_id = self.db.create_interview_template(
                template_name=template_name,
                role_title=role_title,
                questions=json.dumps(questions),
                level=level,
                description=description,
                created_by=created_by,
            )
            return {
                "success": True,
                "template_id": template_id,
                "message": f"Template '{template_name}' created successfully",
            }
        except Exception as exc:
            return {"success": False, "template_id": None, "error": f"Error creating template: {exc}"}
