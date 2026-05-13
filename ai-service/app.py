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
from typing import Optional

from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from ai_tutor_colab import AITutorSystem

# ── Initialize ──────────────────────────────────────────────

UPLOAD_DIR = Path("uploads")
UPLOAD_DIR.mkdir(exist_ok=True)

tutor_system = AITutorSystem()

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
    style: str = "mixed"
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
        "documents_loaded": len(tutor_system.uploaded_docs),
        "timestamp": datetime.now().isoformat()
    }


@app.post("/upload")
async def upload_file(file: UploadFile = File(...)):
    """Upload a document to the AI knowledge base"""
    try:
        allowed = {'.pdf', '.docx', '.txt', '.csv', '.xlsx', '.pptx',
                    '.png', '.jpg', '.jpeg', '.md'}
        ext = Path(file.filename).suffix.lower()
        if ext not in allowed:
            raise HTTPException(400, f"Unsupported file type: {ext}")

        file_path = UPLOAD_DIR / f"{uuid.uuid4()}_{file.filename}"
        with open(file_path, "wb") as buf:
            shutil.copyfileobj(file.file, buf)

        result = tutor_system.upload_document(str(file_path))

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
        answer = tutor_system.ask_tutor(req.question)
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
        content = tutor_system.get_all_content()
        if not content:
            return {
                "reminder": "Upload some study materials to get started! 📚",
                "tip": "I work best when you give me PDFs, Word docs, or text files.",
                "key_concept": "Knowledge begins with curiosity.",
                "activity": "Upload your first document and ask me a question!"
            }

        sentences = [s.strip() for s in content.split('.') if len(s.strip()) > 20]
        picks = random.sample(sentences, min(3, len(sentences)))
        keywords = tutor_system.tutor._extract_keywords(content, 5)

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
    """Generate a gamified quiz adventure"""
    try:
        quiz = tutor_system.start_quiz(req.count)
        if 'error' in quiz:
            raise HTTPException(400, quiz['error'])

        # Convert chapters to the format the frontend expects
        questions = []
        for ch in quiz.get('chapters', []):
            questions.append({
                "question": ch['question'],
                "options": ch.get('options', []),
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
        result = tutor_system.answer_question(req.question_index, req.answer)
        if 'error' in result:
            raise HTTPException(400, result['error'])
        return result
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@app.post("/quiz/finish")
async def finish_quiz():
    """Finish the current quiz and get results"""
    try:
        results = tutor_system.finish_quiz()
        if 'error' in results:
            raise HTTPException(400, results['error'])
        return results
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))


@app.get("/progress")
async def get_progress():
    """Get learning progress statistics"""
    return tutor_system.get_progress()


@app.get("/documents")
async def list_documents():
    """List all uploaded documents"""
    docs = []
    for doc in tutor_system.uploaded_docs:
        docs.append({
            'file_id': doc.get('file_id'),
            'filename': doc.get('metadata', {}).get('filename'),
            'word_count': doc.get('metadata', {}).get('word_count'),
            'processed_at': doc.get('metadata', {}).get('processed_at')
        })
    return {"documents": docs, "total": len(docs)}


# ── Entry Point ─────────────────────────────────────────────

if __name__ == '__main__':
    import uvicorn
    uvicorn.run(app, host='0.0.0.0', port=8000)
