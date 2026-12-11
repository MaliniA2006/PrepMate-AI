# PrepMate AI

PrepMate AI is a persistent, adaptive placement preparation sidekick built with React, Flask, SQLite, Groq or Gemini, and a local fallback.

## Features

- Student onboarding and editable profile
- Adaptive study plans
- AI/local mock interview questions
- Structured answer evaluation
- Weak-topic and strong-topic detection
- Persistent session and feedback memory
- Performance analytics and first-vs-latest comparison
- Context-aware placement assistant chat

## Prerequisites

- Python 3.10+
- Node.js 18+

## Backend setup

```powershell
cd "C:\Users\Malini\OneDrive\Desktop\PrepMate AI\backend"
.\venv\Scripts\Activate.ps1
python app.py
```

The backend runs at `http://127.0.0.1:5000`.

Create `backend/.env` from the safe template, then add your provider key:

```powershell
Copy-Item .env.example .env
```

In `backend/.env`, configure optional AI providers:

```env
GROQ_API_KEY=your_groq_api_key
GROQ_MODEL=llama-3.3-70b-versatile
GEMINI_API_KEY=your_gemini_api_key
GEMINI_MODEL=gemini-2.5-flash
```

Groq is preferred, Gemini is the secondary provider, and the application uses an explicitly labelled local fallback if neither provider is available or reachable.

## Frontend setup

```powershell
cd "C:\Users\Malini\OneDrive\Desktop\PrepMate AI\frontend"
npm install
npm run dev
```

The frontend runs at `http://localhost:5173`.

## Main API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/register` | Create or update a student |
| GET | `/student/<id>` | Get profile |
| POST | `/study-plan` | Generate/save an adaptive plan |
| GET | `/memory/<id>` | Retrieve persistent memory |
| GET | `/adapt/<id>` | Retrieve adaptation and session comparison |
| POST | `/generate-question` | Generate an adaptive interview question |
| POST | `/evaluate-answer` | Evaluate and save an answer |
| POST | `/feedback` | Save student feedback |
| GET | `/analytics/<id>` | Get analytics |
| POST | `/chat` | Placement assistant chat |

## Verification

```powershell
cd "C:\Users\Malini\OneDrive\Desktop\PrepMate AI\backend"
.\venv\Scripts\Activate.ps1
python -c "from database import create_tables; create_tables()"
python app.py
```

In a second terminal:

```powershell
cd "C:\Users\Malini\OneDrive\Desktop\PrepMate AI\frontend"
npm run build
npm run dev
```
