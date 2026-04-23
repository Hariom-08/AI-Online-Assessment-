# src/utils.py
"""
Utility functions for resume processing and file handling
"""
import io
import os
from pathlib import Path
from typing import Tuple

from config.settings import (
    RESUME_UPLOAD_DIR,
    ALLOWED_RESUME_FORMATS,
    MAX_RESUME_SIZE,
    TESSERACT_CMD,
)


def extract_text_from_pdf_with_ocr(file_path: str) -> Tuple[str, str]:
    """Fallback OCR extraction for scanned PDFs."""
    try:
        import fitz
    except Exception:
        return "", (
            "This PDF appears to be scanned or image-based. OCR fallback requires PyMuPDF "
            "to be installed."
        )

    try:
        from PIL import Image
    except Exception:
        return "", (
            "This PDF appears to be scanned or image-based. OCR fallback requires Pillow "
            "to be installed."
        )

    try:
        import pytesseract
    except Exception:
        return "", (
            "This PDF appears to be scanned or image-based. OCR fallback requires pytesseract "
            "to be installed."
        )

    if TESSERACT_CMD:
        pytesseract.pytesseract.tesseract_cmd = TESSERACT_CMD

    try:
        text_parts = []
        with fitz.open(file_path) as document:
            for page in document:
                pixmap = page.get_pixmap(matrix=fitz.Matrix(2, 2), alpha=False)
                image = Image.open(io.BytesIO(pixmap.tobytes("png")))
                page_text = pytesseract.image_to_string(image).strip()
                if page_text:
                    text_parts.append(page_text)

        text = "\n".join(text_parts).strip()
        if not text:
            return "", (
                "OCR ran on the scanned PDF but no text could be recognized. "
                "Try a clearer PDF or a DOCX version of the resume."
            )
        return text, ""
    except Exception as e:
        return "", (
            "Scanned PDF OCR fallback failed. Make sure Tesseract OCR is installed and "
            f"configured correctly. Details: {e}"
        )


def extract_text_from_pdf(file_path: str) -> Tuple[str, str]:
    """Extract text from a PDF file."""
    try:
        import PyPDF2

        text_parts = []
        with open(file_path, "rb") as file:
            pdf_reader = PyPDF2.PdfReader(file)
            for page_num in range(len(pdf_reader.pages)):
                page = pdf_reader.pages[page_num]
                page_text = page.extract_text() or ""
                if page_text.strip():
                    text_parts.append(page_text)

        text = "\n".join(text_parts).strip()
        if not text:
            return extract_text_from_pdf_with_ocr(file_path)
        return text, ""
    except Exception as e:
        return "", f"Error extracting text from PDF: {e}"


def extract_text_from_docx(file_path: str) -> Tuple[str, str]:
    """Extract text from a DOCX file."""
    try:
        from docx import Document
        doc = Document(file_path)
        text = "\n".join(paragraph.text for paragraph in doc.paragraphs).strip()
        if not text:
            return "", "The DOCX file was read successfully but it did not contain extractable paragraph text."
        return text, ""
    except Exception as e:
        return "", f"Error extracting text from DOCX: {e}"


def extract_text_from_txt(file_path: str) -> Tuple[str, str]:
    """Extract text from a plain text file with encoding fallbacks."""
    for encoding in ("utf-8", "utf-8-sig", "cp1252", "latin-1"):
        try:
            with open(file_path, "r", encoding=encoding) as f:
                text = f.read().strip()
                if not text:
                    return "", "The text file is empty."
                return text, ""
        except UnicodeDecodeError:
            continue
        except Exception as e:
            return "", f"Error reading text file: {e}"

    return "", "Could not decode the text file with supported encodings."


def extract_text_from_file(file_path: str, file_format: str) -> Tuple[str, str]:
    """
    Extract text from resume file based on format
    
    Args:
        file_path: Path to the resume file
        file_format: File format (pdf, docx, doc, txt)
    
    Returns:
        Tuple of (extracted text, error message)
    """
    file_format = file_format.lower()
    
    if file_format == "pdf":
        return extract_text_from_pdf(file_path)
    if file_format == "docx":
        return extract_text_from_docx(file_path)
    if file_format == "doc":
        return "", "Legacy .doc files are not supported for text extraction. Please upload PDF, DOCX, or TXT."
    if file_format == "txt":
        return extract_text_from_txt(file_path)
    return "", f"Unsupported file format: {file_format}"


def validate_resume_file(file_path: str, file_name: str) -> Tuple[bool, str]:
    """
    Validate resume file
    
    Returns:
        (is_valid, error_message)
    """
    # Check if file exists
    if not os.path.exists(file_path):
        return False, "File not found"
    
    # Check file format
    file_ext = Path(file_name).suffix.lstrip('.').lower()
    if file_ext not in ALLOWED_RESUME_FORMATS:
        return False, f"Invalid file format. Allowed: {', '.join(ALLOWED_RESUME_FORMATS)}"
    
    # Check file size
    file_size = os.path.getsize(file_path)
    if file_size > MAX_RESUME_SIZE:
        return False, f"File size exceeds maximum allowed size ({MAX_RESUME_SIZE / 1024 / 1024}MB)"
    
    return True, ""


def save_uploaded_resume(file_path: str, file_name: str) -> str:
    """
    Save uploaded resume to upload directory
    
    Returns:
        Path to saved resume
    """
    os.makedirs(RESUME_UPLOAD_DIR, exist_ok=True)
    
    # Create a unique filename
    file_ext = Path(file_name).suffix
    base_name = Path(file_name).stem
    
    # Save with timestamp to avoid conflicts
    from datetime import datetime
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    saved_name = f"{base_name}_{timestamp}{file_ext}"
    saved_path = os.path.join(RESUME_UPLOAD_DIR, saved_name)
    
    # Copy file
    import shutil
    shutil.copy(file_path, saved_path)
    
    return saved_path


def parse_interview_template_questions(questions_str: str) -> list:
    """
    Parse interview template questions from JSON or plain string
    
    Returns:
        List of questions
    """
    import json

    try:
        # Try to parse as JSON
        if questions_str.startswith('['):
            return json.loads(questions_str)
        # Try to parse as JSON object
        elif questions_str.startswith('{'):
            obj = json.loads(questions_str)
            if 'questions' in obj:
                return obj['questions']
            return [str(obj)]
        # Return as single question
        else:
            return [questions_str]
    except:
        # If parsing fails, return as single question
        return [questions_str]
