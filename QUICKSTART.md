# Quick Start

## 1. Install

```bash
cd "Langgraph AI Interview"
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

## 2. Configure

```bash
copy .env.example .env
```

Add:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

If you want scanned PDF resumes to work through OCR, also install Tesseract OCR locally.

## 3. Initialize

```bash
python scripts/init_db.py
```

## 4. Run

```bash
python main.py --api
```

Open `http://localhost:8000`.

## 5. Use

- Enable camera preview in the browser if available
- Select a job role and start the interview
- Let the avatar speak the question
- Answer verbally or type in the transcript box
- Submit each answer to get the next question

## Useful Commands

```bash
python scripts/create_template.py
python scripts/list_templates.py
python scripts/test_config.py
```
