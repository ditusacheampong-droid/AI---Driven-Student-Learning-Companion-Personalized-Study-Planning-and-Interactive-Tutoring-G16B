"""
StudyBuddy AI Tutor - FastAPI Backend
Uses the AI Brain module (TF-IDF RAG + 11 Gamified Quiz Types)
Designed to run on Google Colab with ngrok, or locally.
"""

import os
import uuid
import shutil
import random
from pathlib import Path
from datetime import datetime
# Ensure local module imports work when running as a package
import sys, os
sys.path.append(os.path.dirname(__file__))
from typing import Optional

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ai_tutor_colab import AITutorSystem

# ── Initialize ──────────────────────────────────────────────

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

# Maintain isolated tutor state per user
active_tutors = {}

def get_tutor(user_id: str) -> AITutorSystem:
    # Ensure safe filename representation of user_id
    safe_user_id = "".join([c for c in str(user_id) if c.isalnum() or c in ('-', '_')])
    if not safe_user_id:
        safe_user_id = "default"
        
    if safe_user_id not in active_tutors:
        tutor = AITutorSystem()
        active_tutors[safe_user_id] = tutor
        
        # Load user's existing documents
        user_dir = UPLOAD_DIR / safe_user_id
        user_dir.mkdir(exist_ok=True)
        
        loaded_count = 0
        for file_path in sorted(user_dir.iterdir()):
            if file_path.is_file():
                try:
                    res = tutor.upload_document(str(file_path))
                    if res.get('success'):
                        loaded_count += 1
                except Exception as exc:
                    print(f"Failed to load user document {file_path.name}: {exc}")
        print(f"Loaded {loaded_count} documents for user: {safe_user_id}")
        
    return active_tutors[safe_user_id]

app = FastAPI(title="StudyBuddy AI Tutor", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request Models ──────────────────────────────────────────

class ChatRequest(BaseModel):
    question: str
    history: list = []
    user_id: str = "default"

class QuizRequest(BaseModel):
    topic: str = "General"
    style: str = "mixed"  # e.g., 'Riddles', 'Battles', etc.
    format: str = "default"  # gamified quiz type (matches one of 11 types)
    difficulty: str = "medium"
    count: int = 5
    user_id: str = "default"

class QuizAnswerRequest(BaseModel):
    question_index: int
    answer: str

class ReminderRequest(BaseModel):
    topic: str = ""
    user_id: str = "default"
    progress: dict = {}


# ── Endpoints ───────────────────────────────────────────────

@app.get("/health")
async def health():
    return {
        "status": "ready",
        "active_users": len(active_tutors),
        "timestamp": datetime.now().isoformat()
    }


from fastapi import Form

@app.post("/upload")
async def upload_file(file: UploadFile = File(...), user_id: str = Form("default")):
    """Upload a document to the AI knowledge base"""
    try:
        allowed = {'.pdf', '.docx', '.txt', '.csv', '.xlsx', '.pptx',
                    '.png', '.jpg', '.jpeg', '.md'}
        ext = Path(file.filename).suffix.lower()
        if ext not in allowed:
            raise HTTPException(400, f"Unsupported file type: {ext}")

        safe_user_id = "".join([c for c in str(user_id) if c.isalnum() or c in ('-', '_')])
        if not safe_user_id: safe_user_id = "default"
        
        user_dir = UPLOAD_DIR / safe_user_id
        user_dir.mkdir(exist_ok=True)

        file_path = user_dir / f"{uuid.uuid4()}_{file.filename}"
        with open(file_path, "wb") as buf:
            shutil.copyfileobj(file.file, buf)

        tutor = get_tutor(user_id)
        result = tutor.upload_document(str(file_path))

        if not result.get('success'):
            raise HTTPException(500, result.get('error', 'Processing failed'))

        return JSONResponse(content={
            "success": True,
            "filename": result['filename'],
            "chunks_added": result['chunks_added'],
            "word_count": result['word_count'],
            "total_docs": result['total_docs']
        })
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@app.post("/chat")
async def chat(req: ChatRequest):
    """Chat with the AI tutor using RAG"""
    try:
        tutor = get_tutor(req.user_id)
        answer = tutor.ask_tutor(req.question)
        history = req.history + [
            {"role": "user", "content": req.question},
            {"role": "assistant", "content": answer}
        ]
        return {"answer": answer, "history": history}
    except Exception as e:
        raise HTTPException(500, str(e))


@app.post("/reminder")
async def reminder(req: ReminderRequest):
    """Generate a proactive study reminder from indexed content"""
    try:
        tutor = get_tutor(req.user_id)
        content = tutor.get_all_content()
        if not content:
            return {
                "reminder": "Upload some study materials to get started! 📚",
                "tip": "I work best when you give me PDFs, Word docs, or text files.",
                "key_concept": "Knowledge begins with curiosity.",
                "activity": "Upload your first document and ask me a question!"
            }

        sentences = [s.strip() for s in content.split('.') if len(s.strip()) > 20]
        picks = random.sample(sentences, min(3, len(sentences)))
        keywords = tutor.tutor._extract_keywords(content, 5)

        tips = [
            "Try teaching this concept to someone else - it's the best way to learn!",
            "Create a mind map connecting the key terms you've studied.",
            "Use the Pomodoro technique: 25 min study, 5 min break.",
            "Write a one-paragraph summary of what you learned today.",
            "Quiz yourself before looking at your notes - active recall works!",
        ]

        activities = [
            "Take a gamified quiz to test your knowledge! 🎮",
            "Summarize the main ideas in 3 bullet points.",
            "Find a real-world example of one concept you studied.",
            "Create flashcards from the key terms.",
            "Explain the topic as if teaching a 10-year-old.",
        ]

        return {
            "reminder": f"📖 Let's review: {picks[0][:200]}",
            "tip": random.choice(tips),
            "key_concept": f"Key terms to remember: {', '.join(keywords)}",
            "activity": random.choice(activities)
        }
    except Exception as e:
        raise HTTPException(500, str(e))


@app.post("/quiz")
async def generate_quiz(req: QuizRequest):
    """Generate a gamified quiz adventure with selected style/format"""
    try:
        tutor = get_tutor(req.user_id)
        # Forward the style (gamified type) and count to the quiz generator
        quiz = tutor.start_quiz(count=req.count, style=req.style, format=req.format)
        if 'error' in quiz:
            raise HTTPException(400, quiz['error'])

        # Convert chapters to the format the frontend expects
        questions = []
        for ch in quiz.get('chapters', []):
            questions.append({
                "question": ch['question'],
                "options": ch.get('options', []),
                "correct_answer": ch.get('correct_answer', ''),
                "explanation": ch.get('explanation', ''),
                "hint": ch.get('hint', ''),
                "type": ch.get('type', ''),
                "points": ch.get('points', 10),
                "time_limit": ch.get('time_limit', 30),
                "power_up": ch.get('power_up', ''),
                "fun_fact": ch.get('fun_fact', ''),
                "difficulty": ch.get('difficulty', 1),
            })

        return {
            "topic": req.topic,
            "title": quiz.get('title', ''),
            "story": quiz.get('story', ''),
            "total_points": quiz.get('total_points', 0),
            "questions": questions
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@app.post("/quiz/answer")
async def answer_quiz(req: QuizAnswerRequest):
    """Submit an answer for the current quiz"""
    try:
        tutor = get_tutor(req.user_id if hasattr(req, 'user_id') else "default")
        result = tutor.answer_question(req.question_index, req.answer)
        if 'error' in result:
            raise HTTPException(400, result['error'])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@app.post("/quiz/finish")
async def finish_quiz(user_id: str = "default"):
    """Finish the current quiz and get results"""
    try:
        tutor = get_tutor(user_id)
        results = tutor.finish_quiz()
        if 'error' in results:
            raise HTTPException(400, results['error'])
        return results
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@app.get("/progress")
async def get_progress(user_id: str = "default"):
    """Get learning progress statistics"""
    return get_tutor(user_id).get_progress()


@app.get("/documents")
async def list_documents(user_id: str = "default"):
    """List all uploaded documents"""
    tutor = get_tutor(user_id)
    docs = []
    for doc in tutor.uploaded_docs:
        docs.append({
            'file_id': doc.get('file_id'),
            'filename': doc.get('metadata', {}).get('filename'),
            'word_count': doc.get('metadata', {}).get('word_count'),
            'processed_at': doc.get('metadata', {}).get('processed_at')
        })
    return {"documents": docs, "total": len(docs)}


# ── Compatibility Aliases for PythonAnywhere Style ───────────

class PredictRequest(BaseModel):
    features: list[float]

class AskRequest(BaseModel):
    question: str
    context: Optional[str] = None
    user_id: str = "default"

# New endpoint to expose available gamified quiz types
class QuizTypesResponse(BaseModel):
    types: list[str]

@app.get("/quiz/types")
async def get_quiz_types() -> QuizTypesResponse:
    # Hard‑coded list of the 11 gamified quiz challenges defined in the model
    types = [
        "Riddles",
        "Battles",
        "Quick Fire",
        "Memory Match",
        "Puzzle",
        "Trivia",
        "Boss Fight",
        "Treasure Hunt",
        "Mystery Box",
        "Time Trial",
        "Challenge Round"
    ]
    return QuizTypesResponse(types=types)

@app.post("/predict")
async def predict(req: PredictRequest):
    """Predict endpoint matching PythonAnywhere machine learning schema"""
    return {
        "status": "success",
        "prediction": random.choice([0, 1]),
        "probability": round(random.uniform(0.5, 0.99), 2)
    }

@app.post("/api/upload")
async def api_upload(file: UploadFile = File(...), user_id: str = Form("default")):
    """Upload endpoint alias for sample HTML compatibility"""
    return await upload_file(file, user_id=user_id)

@app.get("/api/files")
async def api_files(user_id: str = "default"):
    """Files list endpoint alias matching PythonAnywhere format"""
    tutor = get_tutor(user_id)
    docs = tutor.uploaded_docs
    files = []
    for doc in docs:
        files.append({
            "filename": doc.get('metadata', {}).get('filename', 'document.txt'),
            "modified": doc.get('metadata', {}).get('processed_at', datetime.now().isoformat()),
            "size": doc.get('metadata', {}).get('file_size', 1000),
            "size_kb": round(doc.get('metadata', {}).get('file_size', 1000) / 1024, 2)
        })
    return {
        "status": "success",
        "count": len(files),
        "files": files
    }

@app.post("/api/ask")
async def api_ask(req: AskRequest):
    """Ask question endpoint alias matching PythonAnywhere format"""
    try:
        tutor = get_tutor(req.user_id)
        answer = tutor.ask_tutor(req.question)
        return {
            "status": "success",
            "answer": answer,
            "question": req.question,
            "context": req.context or "",
            "model_used": "TF-IDF RAG / OpenAI",
            "timestamp": datetime.now().isoformat()
        }
    except Exception as e:
        raise HTTPException(500, str(e))


# ── Entry Point ─────────────────────────────────────────────

if __name__ == '__main__':
    import uvicorn
    # Use the port from .env (default 8000) – makes local/remote flexible
    port = int(os.getenv('FASTAPI_PORT', '8000'))
    uvicorn.run(app, host='0.0.0.0', port=port)
