# AI Interview Platform

A lightweight AI interview system that keeps voice and camera work in the browser while the backend handles only text, scoring, and interview flow.

## What Changed

- LiveKit was removed.
- Deepgram and Cartesia were removed.
- OpenAI/GPT usage was removed.
- Gemini now powers question generation, answer evaluation, behaviour analysis, difficulty control, and interview continuation decisions.
- LangGraph now runs the interview workflow.
- The frontend now uses:
  - `getUserMedia` for camera preview
  - `SpeechSynthesis` for the avatar voice
  - `SpeechRecognition` / `webkitSpeechRecognition` for answer transcription

## Architecture

Frontend responsibilities:
- Show the AI interviewer avatar
- Keep the candidate camera preview on
- Speak questions aloud with browser speech synthesis
- Capture spoken answers with browser speech recognition
- Send answer text to the backend

Backend responsibilities:
- Start interview sessions
- Run the LangGraph workflow
- Evaluate answers with Gemini
- Adjust difficulty dynamically
- Store interviews, answers, templates, and resumes

## LangGraph Flow

`START -> Generate Question -> Evaluate Answer -> Behaviour Analysis -> Decide Next Difficulty -> Interview Controller -> Generate Next Question / END`

## AI Module

The new AI module lives in:

```text
ai/
  agents.py
  graph.py
  prompts.py
  state.py
```

## State Shape

The workflow state includes:
- `current_question`
- `candidate_answer`
- `score`
- `behaviour_score`
- `difficulty_level`
- `interview_history`
- `interview_completed`

It also carries supporting metadata such as `job_role`, `resume_text`, `template_questions`, and `max_questions`.

## API

### `POST /start-interview`

Starts a new interview and returns the first question.

Accepted form fields:
- `candidate_name`
- `candidate_email`
- `job_role`
- `max_questions`
- `template_id` optional
- `file` optional resume upload

Example response:

```json
{
  "session_id": "uuid",
  "interview_id": 1,
  "question": "Tell me about a project where you had to debug a difficult frontend issue.",
  "next_question": "Tell me about a project where you had to debug a difficult frontend issue.",
  "score": 0,
  "behaviour_score": 0,
  "difficulty_level": 1,
  "interview_completed": false,
  "questions_asked": 0,
  "status": "active"
}
```

### `POST /submit-answer`

Send the recognized answer text to the backend.

Headers:
- `X-Session-ID: <session id>`

Body:

```json
{
  "answer": "I led a migration from legacy JavaScript to TypeScript and reduced production bugs."
}
```

Response:

```json
{
  "next_question": "How did you measure the quality improvement after the migration?",
  "score": 8,
  "behaviour_score": 7,
  "difficulty_level": 3,
  "interview_completed": false,
  "feedback": "Strong answer with clear ownership.",
  "behaviour_feedback": "Clear communication with reasonable depth.",
  "questions_asked": 1
}
```

### `POST /end-interview`

Ends the current interview session.

## Environment

Required:

```env
GEMINI_API_KEY=your_gemini_api_key_here
```

Optional:

```env
GEMINI_MODEL=gemini-1.5-flash
SQLITE_DB_PATH=./data/interview_agent.db
RESUME_UPLOAD_DIR=./data/resumes
MAX_RESUME_SIZE=10485760
DEFAULT_JOB_ROLE=Software Engineer
DEFAULT_MAX_QUESTIONS=5
INTERVIEW_OUTPUT_FILE=./data/interview_answers.txt
LOG_LEVEL=INFO
```

Removed environment variables:
- `LIVEKIT_URL`
- `LIVEKIT_API_KEY`
- `LIVEKIT_API_SECRET`
- `DEEPGRAM_API_KEY`
- `CARTESIA_API_KEY`
- `OPENAI_API_KEY`

## Setup

```bash
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
python scripts/init_db.py
python main.py --api
```

Open `http://localhost:8000`.

## Templates

Admin template support is still available.

Create a template:

```bash
python scripts/create_template.py
```

List templates:

```bash
python scripts/list_templates.py
```

## Storage

- Interview records: `data/interview_agent.db`
- Uploaded resumes: `data/resumes/`
- Text output file: `data/interview_answers.txt`

## Notes

- Browser speech APIs depend on browser support and permissions.
- Camera and microphone are not streamed to the backend.
- The backend processes text only.
- The current interview launcher is role-based with a curated job-role dropdown.
