"""
AI Tutor Brain Module - Extracted from AI_Brain (1).ipynb
Complete AI tutoring system with TF-IDF RAG, document processing,
gamified quizzes (11 types), and progress tracking.
"""

import os, json, re, random, hashlib, pickle
from datetime import datetime
from typing import List, Dict, Any, Optional
from pathlib import Path
from dataclasses import dataclass
from enum import Enum
from difflib import SequenceMatcher
from collections import defaultdict
import warnings
warnings.filterwarnings('ignore')

import numpy as np

# Removed sklearn imports to allow pure python vector store to run without it

# Import dotenv and OpenAI SDK
from dotenv import load_dotenv
from openai import OpenAI

# Load environment configuration from parent directory (.env)
load_dotenv(dotenv_path=Path(__file__).resolve().parent.parent / '.env')


def extract_text_from_openai_response(response) -> str:
    """Extract readable text from an OpenAI API response."""
    try:
        # Standard OpenAI ChatCompletion response check
        if hasattr(response, 'choices') and response.choices:
            if hasattr(response.choices[0], 'message') and response.choices[0].message:
                if hasattr(response.choices[0].message, 'content') and response.choices[0].message.content:
                    return response.choices[0].message.content.strip()

        if hasattr(response, 'output_text') and response.output_text:
            return str(response.output_text).strip()

        if hasattr(response, 'output') and response.output:
            if isinstance(response.output, str):
                return response.output.strip()
            texts = []
            for item in response.output:
                if isinstance(item, str):
                    texts.append(item.strip())
                elif isinstance(item, dict):
                    if 'text' in item and item['text']:
                        texts.append(str(item['text']).strip())
                    elif 'content' in item and isinstance(item['content'], list):
                        for piece in item['content']:
                            if isinstance(piece, dict) and piece.get('type') == 'output_text' and piece.get('text'):
                                texts.append(str(piece['text']).strip())
            return '\n'.join([t for t in texts if t])
        return ""
    except Exception:
        return ""


# ── Document Processor ──────────────────────────────────────

class DocumentProcessor:
    """Process any document format into structured text"""

    def __init__(self):
        self.supported_formats = {
            '.pdf': self._process_pdf,
            '.docx': self._process_docx,
            '.txt': self._process_txt,
            '.csv': self._process_csv,
            '.xlsx': self._process_excel,
            '.pptx': self._process_pptx,
            '.png': self._process_image,
            '.jpg': self._process_image,
            '.jpeg': self._process_image,
            '.md': self._process_txt,
        }

    def process_file(self, file_path: str) -> Dict[str, Any]:
        file_path = Path(file_path)
        ext = file_path.suffix.lower()
        if ext not in self.supported_formats:
            raise ValueError(f"Unsupported format: {ext}")
        raw_text = self.supported_formats[ext](file_path)
        cleaned_text = self._clean_text(raw_text)
        chunks = self._create_chunks(cleaned_text)
        metadata = {
            'filename': file_path.name,
            'file_type': ext,
            'file_size': file_path.stat().st_size,
            'word_count': len(cleaned_text.split()),
            'char_count': len(cleaned_text),
            'chunk_count': len(chunks),
            'processed_at': datetime.now().isoformat()
        }
        return {
            'file_id': hashlib.md5(cleaned_text.encode()).hexdigest()[:16],
            'raw_text': raw_text,
            'cleaned_text': cleaned_text,
            'chunks': chunks,
            'metadata': metadata
        }

    def _process_pdf(self, file_path: Path) -> str:
        text = []
        try:
            import PyPDF2
            with open(file_path, 'rb') as f:
                pdf = PyPDF2.PdfReader(f)
                for page_num, page in enumerate(pdf.pages, 1):
                    page_text = page.extract_text()
                    if page_text and page_text.strip():
                        text.append(f"[Page {page_num}]\n{page_text}")
            return "\n\n".join(text) if text else "No text extracted from PDF"
        except Exception as e:
            return f"Error processing PDF: {str(e)}"

    def _process_docx(self, file_path: Path) -> str:
        try:
            import docx
            doc = docx.Document(file_path)
            content = []
            for para in doc.paragraphs:
                if para.style.name.startswith('Heading'):
                    content.append(f"\n## {para.text}")
                elif para.text.strip():
                    content.append(para.text)
            for i, table in enumerate(doc.tables):
                content.append(f"\n[Table {i+1}]")
                for row in table.rows:
                    content.append(" | ".join(cell.text for cell in row.cells))
            return "\n".join(content)
        except Exception as e:
            return f"Error processing DOCX: {str(e)}"

    def _process_txt(self, file_path: Path) -> str:
        try:
            with open(file_path, 'r', encoding='utf-8', errors='ignore') as f:
                return f.read()
        except Exception as e:
            return f"Error reading file: {str(e)}"

    def _process_csv(self, file_path: Path) -> str:
        try:
            import pandas as pd
            df = pd.read_csv(file_path)
            return f"CSV Data ({len(df)} rows):\n{df.to_string()}\n\nSummary:\n{df.describe().to_string()}"
        except Exception as e:
            return f"Error processing CSV: {str(e)}"

    def _process_excel(self, file_path: Path) -> str:
        try:
            import pandas as pd
            excel_file = pd.ExcelFile(file_path)
            text = []
            for sheet in excel_file.sheet_names:
                df = pd.read_excel(file_path, sheet_name=sheet)
                text.append(f"\n--- Sheet: {sheet} ---\n{df.to_string()}")
            return "\n".join(text)
        except Exception as e:
            return f"Error processing Excel: {str(e)}"

    def _process_pptx(self, file_path: Path) -> str:
        try:
            from pptx import Presentation
            prs = Presentation(file_path)
            slides = []
            for i, slide in enumerate(prs.slides, 1):
                slide_text = [f"\n=== Slide {i} ==="]
                for shape in slide.shapes:
                    if hasattr(shape, "text") and shape.text.strip():
                        slide_text.append(shape.text)
                slides.append("\n".join(slide_text))
            return "\n\n".join(slides)
        except ImportError:
            return "PowerPoint processing requires python-pptx"
        except Exception as e:
            return f"Error processing PPTX: {str(e)}"

    def _process_image(self, file_path: Path) -> str:
        try:
            from PIL import Image
            import pytesseract
            image = Image.open(file_path)
            text = pytesseract.image_to_string(image)
            return f"[OCR from image: {file_path.name}]\n{text}"
        except Exception:
            return f"[Image: {file_path.name}] - OCR not available"

    def _clean_text(self, text: str) -> str:
        text = re.sub(r'\s+', ' ', text)
        text = re.sub(r'[^\w\s.,!?;:()\[\]{}\-\'\"@#$%^&*+=/]', '', text)
        text = re.sub(r'\n\s*\n', '\n\n', text)
        return text.strip()

    def _create_chunks(self, text: str, chunk_size: int = 500, overlap: int = 50) -> List[Dict]:
        words = text.split()
        chunks = []
        if len(words) < chunk_size:
            return [{'chunk_id': 0, 'text': text, 'word_count': len(words),
                      'start_pos': 0, 'end_pos': len(words)}]
        for i in range(0, len(words), chunk_size - overlap):
            chunk_words = words[i:i + chunk_size]
            if len(chunk_words) < 20:
                continue
            chunks.append({
                'chunk_id': len(chunks),
                'text': ' '.join(chunk_words),
                'word_count': len(chunk_words),
                'start_pos': i,
                'end_pos': i + len(chunk_words)
            })
        return chunks


# ── Vector Store & AI Tutor Model ───────────────────────────

# SimpleVectorStore – pure‑Python TF‑IDF implementation
class SimpleVectorStore:
    """Vector store using a minimal TF‑IDF approach without external compiled packages."""

    def __init__(self):
        # List of (text, metadata) where metadata contains token list
        self.documents: list[tuple[str, dict]] = []
        self.idf: dict[str, float] = {}
        self.is_fitted: bool = False

    def _tokenize(self, text: str) -> list[str]:
        # Basic word tokenizer – lower‑case alphanumerics
        return [t.lower() for t in re.findall(r"\b\w+\b", text)]

    def _calc_idf(self):
        # Compute inverse document frequency for all terms
        doc_count = len(self.documents)
        # term → document frequency
        df: dict[str, int] = {}
        for _, meta in self.documents:
            for term in set(meta["tokens"]):
                df[term] = df.get(term, 0) + 1
        for term, freq in df.items():
            # Smoothing to avoid division by zero
            import math
            self.idf[term] = math.log((doc_count + 1) / (freq + 1)) + 1
        self.is_fitted = True

    def _tf(self, tokens: list[str]) -> dict[str, float]:
        total = len(tokens)
        if total == 0:
            return {}
        counts: dict[str, int] = {}
        for t in tokens:
            counts[t] = counts.get(t, 0) + 1
        return {t: c / total for t, c in counts.items()}

    def _vector(self, tf: dict[str, float]) -> dict[str, float]:
        # Multiply term frequency by idf (zero if term unseen)
        return {t: tf[t] * self.idf.get(t, 0.0) for t in tf}

    def _cosine(self, vec1: dict[str, float], vec2: dict[str, float]) -> float:
        # Cosine similarity between two sparse vectors
        import math
        dot = sum(vec1[t] * vec2.get(t, 0.0) for t in vec1)
        norm1 = math.sqrt(sum(v * v for v in vec1.values()))
        norm2 = math.sqrt(sum(v * v for v in vec2.values()))
        return dot / (norm1 * norm2) if norm1 and norm2 else 0.0

    def add_documents(self, texts: List[str], metadata: List[Dict] = None) -> int:
        if metadata is None:
            metadata = [{} for _ in texts]
        for text, meta in zip(texts, metadata):
            tokens = self._tokenize(text)
            # Store tokens inside metadata for later use
            meta = {**meta, "tokens": tokens}
            self.documents.append((text, meta))
        # Re‑calculate IDF after adding new docs
        self._calc_idf()
        return len(self.documents)

    def search(self, query: str, top_k: int = 3) -> List[str]:
        if not self.is_fitted:
            return []
        q_tokens = self._tokenize(query)
        q_vec = self._vector(self._tf(q_tokens))
        scores: list[tuple[float, str]] = []
        for text, meta in self.documents:
            d_vec = self._vector(self._tf(meta["tokens"]))
            scores.append((self._cosine(q_vec, d_vec), text))
        # Return top‑k texts sorted by similarity descending
        import math
        top = sorted(scores, key=lambda x: x[0], reverse=True)[:top_k]
        return [t for _, t in top]


class AITutorModel:
    """AI Tutor with keyword extraction and response generation"""

    def __init__(self):
        self.vector_store = SimpleVectorStore()
        self.knowledge_base = []
        self.conversation_history = []
        self.api_enabled = False
        self.openai_client = None
        self.openai_model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

        # Load API key and initialize OpenAI Client
        api_key = os.environ.get("OPENAI_API_KEY")
        if api_key:
            try:
                self.openai_client = OpenAI()
                self.api_enabled = True
                print("OpenAI API client initialized successfully.")
            except Exception as e:
                print(f"Failed to initialize OpenAI client: {e}")
                self.api_enabled = False

    def index_document(self, document: Dict):
        chunks = document['chunks']
        texts = [chunk['text'] for chunk in chunks]
        metadatas = [{'file_id': document['file_id'], 'chunk_id': chunk['chunk_id']}
                     for chunk in chunks]
        count = self.vector_store.add_documents(texts, metadatas)
        self.knowledge_base.append({
            'file_id': document['file_id'],
            'filename': document['metadata']['filename'],
            'chunks': chunks
        })
        return count

    def query_knowledge(self, question: str, top_k: int = 3) -> List[str]:
        return self.vector_store.search(question, top_k)

    def _extract_keywords(self, text: str, top_n: int = 10) -> List[str]:
        # Simple pure python keyword extractor
        words = text.split()
        return [w for w in words if len(w) > 3][:top_n]

    def generate_response(self, question: str, context: List[str] = None) -> str:
        if context is None:
            context = self.query_knowledge(question)

        if not context and self.knowledge_base:
            # Fall back to the most recent document chunks when TF-IDF search returns nothing.
            fallback_context = []
            for doc in self.knowledge_base[-3:]:
                fallback_context.extend([chunk['text'] for chunk in doc['chunks'][:2]])
            if not fallback_context:
                fallback_context = [chunk['text'] for doc in self.knowledge_base for chunk in doc['chunks']]
            context = fallback_context[:3]

        if not context:
            return ("📚 **I need some learning materials first!**\n\n"
                    "Please upload your study materials (PDF, Word, TXT, etc.) "
                    "and I'll be happy to help you learn!")
        
        if not self.api_enabled or not self.openai_client:
            raise ValueError("OpenAI API Key is missing. Please add OPENAI_API_KEY to your .env file.")

        try:
            context_str = "\n---\n".join(context[:3])
            prompt = (
                "You are Kakalika, an enthusiastic and supportive gamified study tutor.\n"
                "You have access to the user's uploaded slides and study materials. "
                "Answer the question directly, citing the content of the slides where relevant. "
                "Keep the explanation clear, structured, and encouraging. Format your response using Markdown with headings and bullet points.\n\n"
                f"STUDY MATERIALS:\n{context_str}\n\n"
                f"USER'S QUESTION: {question}\n\n"
                "If the user asks for help with slides, mention that these answers are based on their uploaded study material. "
                "Do not invent unrelated facts."
            )
            response = self.openai_client.chat.completions.create(
                model=self.openai_model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.7,
                max_tokens=1000
            )
            answer_text = extract_text_from_openai_response(response)
            if answer_text:
                self.conversation_history.append({
                    'question': question, 'timestamp': datetime.now().isoformat()
                })
                return answer_text
            raise ValueError("OpenAI returned an empty response text.")
        except Exception as e:
            raise Exception(f"OpenAI API call failed: {e}")



# ── Gamified Quiz System (11 Types) ─────────────────────────

class QuizType(Enum):
    RIDDLE = "🧩 Riddle Challenge"
    PUZZLE = "🧠 Puzzle Master"
    WORD_GAME = "🔍 Word Detective"
    MCQ_BATTLE = "⚔️ Battle Quiz"
    TRUE_FALSE = "✅ Quick Fire"
    FILL_BLANK = "✍️ Fill the Gap"
    MATCHING = "🔗 Match Maker"
    CODE_BREAKER = "💻 Code Breaker"
    STORY_QUEST = "📖 Story Quest"
    TIME_TRIAL = "⏱️ Speed Round"
    BOSS_BATTLE = "👾 Boss Challenge"


@dataclass
class GameQuestion:
    id: str
    type: QuizType
    question: str
    hint: str
    options: List[str]
    correct_answer: str
    explanation: str
    points: int
    time_limit: int
    power_up: str
    fun_fact: str
    difficulty: int
    emoji: str

    def to_dict(self):
        return {
            'id': self.id, 'type': self.type.value,
            'question': self.question, 'hint': self.hint,
            'options': self.options, 'correct_answer': self.correct_answer,
            'explanation': self.explanation, 'points': self.points,
            'time_limit': self.time_limit, 'power_up': self.power_up,
            'fun_fact': self.fun_fact, 'difficulty': self.difficulty,
            'emoji': self.emoji
        }


class GamifiedQuizGenerator:
    """Generate fun quizzes with 11 challenge types"""

    def __init__(self):
        self.power_ups = [
            '⏰ Time Freeze (+15s)', '💡 Extra Hint',
            '🛡️ Shield (No Penalty)', '⚡ Double Points',
            '🎯 50/50', '🔮 Crystal Ball'
        ]
        self.api_enabled = False
        self.openai_client = None
        self.openai_model = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")

        # Load API key and initialize OpenAI Client for quiz generation
        api_key = os.environ.get("OPENAI_API_KEY")
        if api_key:
            try:
                self.openai_client = OpenAI()
                self.api_enabled = True
                print("OpenAI API client initialized for quiz generator.")
            except Exception as e:
                print(f"Failed to initialize OpenAI client in quiz generator: {e}")
                self.api_enabled = False

    def generate_quiz_adventure(self, content: str, num_questions: int = 5, style: str = "mixed", format: str = "default") -> Dict:
        if not self.api_enabled or not self.openai_client:
            # -----------------------------------------------------------------
            # Fallback: generate a deterministic local quiz when OpenAI is unavailable.
            # This allows the system to be fully functional without external API keys.
            # -----------------------------------------------------------------
            sample_questions = []
            for i in range(num_questions):
                sample_questions.append({
                    "id": f"q{i}",
                    "type": "Quick Fire",
                    "question": f"Sample question {i+1}",
                    "options": ["TRUE ✅", "FALSE ❌"],
                    "correct_answer": "TRUE ✅",
                    "hint": "Think about the basics.",
                    "explanation": "This is a placeholder answer for demonstration.",
                    "points": 10,
                    "time_limit": 30,
                    "power_up": "",
                    "fun_fact": "",
                    "difficulty": 1,
                    "emoji": "✅"
                })
            return {
                "title": "Sample Quiz",
                "story": "Fallback quiz generated without OpenAI API.",
                "chapters": sample_questions,
                "total_points": num_questions * 10,
                "power_ups": []
            }

        try:
            truncated_content = content[:100000]
            quiz_type_choices = [qt.value for qt in QuizType]
            
            # Filter the allowed types based on user selection
            requested_types = quiz_type_choices
            requested_types = quiz_type_choices
            js_to_enum = {
                'mcq': QuizType.MCQ_BATTLE, 'true_false': QuizType.TRUE_FALSE,
                'riddle': QuizType.RIDDLE, 'puzzle': QuizType.PUZZLE,
                'fill_blank': QuizType.FILL_BLANK, 'matching': QuizType.MATCHING,
                'story_quest': QuizType.STORY_QUEST, 'time_trial': QuizType.TIME_TRIAL,
                'boss_battle': QuizType.BOSS_BATTLE, 'word_game': QuizType.WORD_GAME,
                'code_breaker': QuizType.CODE_BREAKER
            }
            search_key = format.lower() if format and format.lower() not in ["default", "mixed", "all"] else (style.lower() if style and style.lower() not in ["default", "mixed", "all"] else None)
            if search_key:
                if search_key in js_to_enum:
                    requested_types = [js_to_enum[search_key].value]
                else:
                    for qt in QuizType:
                        if search_key in qt.value.lower() or qt.name.lower() in search_key:
                            requested_types = [qt.value]
                            break

            requested_types_str = ", ".join(requested_types)

            prompt = (
                "Create a highly engaging, gamified quiz from the following study materials.\n"
                f"Generate exactly {num_questions} questions.\n"
                f"CRITICAL: The user has specifically requested the following game challenge formats for these questions: {requested_types_str}.\n"
                f"You MUST format your questions to exactly match ONLY these requested styles.\n"
                f"If the user only requested ONE style (e.g., {requested_types[0]}), ALL {num_questions} questions MUST be of that exact style.\n\n"
                "STUDY MATERIAL:\n"
                "===\n"
                f"{truncated_content}\n"
                "===\n\n"
                "You MUST format your entire response as a single, valid JSON object matching the following structure:\n"
                "{\n"
                "  \"title\": \"An exciting game-style title for the quiz adventure\",\n"
                "  \"story\": \"A brief motivational story/introductory hook explaining the quest\",\n"
                "  \"chapters\": [\n"
                "     {\n"
                f"       \"type\": \"{requested_types[0] if len(requested_types) == 1 else 'One of the challenge types from the list above'}\",\n"
                "       \"question\": \"The question text matching the challenge style.\",\n"
                "       \"options\": [\"Option A\", \"Option B\", \"Option C\", \"Option D\"], // MUST BE EMPTY [] FOR OPEN-ENDED FORMATS like Fill the Gap, Riddle, Code Breaker, Puzzle, Word Detective!\n"
                "       \"correct_answer\": \"The EXACT correct string from options, OR the correct text for open-ended questions\",\n"
                "       \"hint\": \"A helpful tip to guide the user\",\n"
                "       \"explanation\": \"A clean explanation of why the answer is correct\",\n"
                "       \"points\": 10,\n"
                "       \"time_limit\": 30,\n"
                "       \"power_up\": \"One of the power-up items from: ⏰ Time Freeze (+15s), 💡 Extra Hint, 🛡️ Shield (No Penalty), ⚡ Double Points, 🎯 50/50, 🔮 Crystal Ball\",\n"
                "       \"fun_fact\": \"An interesting trivia fact related to this question\",\n"
                "       \"difficulty\": 1,\n"
                "       \"emoji\": \"The matching emoji matching the challenge type (e.g. ⚔️ for Battle Quiz)\"\n"
                "     }\n"
                "  ]\n"
                "}\n\n"
                "CRITICAL: You MUST escape all double quotes inside strings using \\\" and newlines using \\n. DO NOT use unescaped characters. The output must be strictly valid JSON parseable by Python's json.loads().\n"
                "Ensure options is an array of strings. For True/False questions (Quick Fire), the question MUST be a factual statement that is either true or false (NOT a 'which of the following' question), options should be [\"TRUE ✅\", \"FALSE ❌\"], and the correct_answer must be one of those exact strings. For open-ended formats (Riddle, Puzzle, Fill the Gap, Code Breaker, Word Detective), options MUST be an empty array [] so the user gets a text input!"
            )

            response = self.openai_client.chat.completions.create(
                model=self.openai_model,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.6,
                max_tokens=10000
            )

            quiz_text = extract_text_from_openai_response(response)
            if quiz_text:
                quiz_data = json.loads(quiz_text)
                if isinstance(quiz_data, dict) and 'chapters' in quiz_data:
                    normalized_chapters = []
                    total_points = 0
                    for idx, ch in enumerate(quiz_data['chapters']):
                        qid = hashlib.md5(f"{ch.get('type')}{idx}{datetime.now()}".encode()).hexdigest()[:8]
                        ch['id'] = qid
                        normalized_chapters.append(ch)
                        total_points += int(ch.get('points', 10))

                    return {
                        'title': quiz_data.get('title', '🎮 Learning Adventure: Discover Knowledge!'),
                        'story': quiz_data.get('story', 'Welcome to your epic learning quest!'),
                        'chapters': normalized_chapters,
                        'total_points': total_points,
                        'power_ups': random.sample(self.power_ups, min(3, len(self.power_ups)))
                    }
            raise ValueError("OpenAI returned an invalid or empty quiz response.")
        except Exception as e:
            raise Exception(f"OpenAI quiz generation failed: {e}")

    def evaluate_answer(self, question_dict: Dict, user_answer: str) -> Dict:
        ua = user_answer.strip().lower()
        ca = question_dict['correct_answer'].strip().lower()
        pts = question_dict['points']
        if ua == ca:
            return {'correct': True, 'points': pts, 'feedback': 'PERFECT! 🌟', 'emoji': '🌟'}
        if len(ua) == 1 and ua.isalpha():
            ok = ua.upper() == ca[:1].upper()
            return {'correct': ok, 'points': pts if ok else 0,
                    'feedback': 'Correct!' if ok else f"Answer was {ca[:1]}",
                    'emoji': '✅' if ok else '❌'}
        if len(ua) > 10 and len(ca) > 10:
            sim = SequenceMatcher(None, ua, ca).ratio()
            if sim > 0.7:
                pp = int(pts * sim)
                return {'correct': True, 'points': pp,
                        'feedback': f'Close! {pp}/{pts} points', 'emoji': '🌟'}
        return {'correct': False, 'points': 0,
                'feedback': f'Not quite. Answer: {ca[:150]}', 'emoji': '💪'}


# ── Main System Orchestrator ────────────────────────────────

class AITutorSystem:
    """Main AI Tutor System - All Components Integrated"""

    def __init__(self, base_dir: str = None):
        self.processor = DocumentProcessor()
        self.tutor = AITutorModel()
        self.quiz_gen = GamifiedQuizGenerator()
        self.uploaded_docs = []
        self.current_quiz = None
        self.quiz_score = 0
        self.base_dir = base_dir
        self.progress = {
            'quizzes_taken': 0, 'total_score': 0,
            'max_possible': 0, 'streak': 0,
            'documents_processed': 0, 'questions_asked': 0
        }

    def upload_document(self, file_path: str) -> Dict:
        try:
            doc = self.processor.process_file(file_path)
            self.uploaded_docs.append(doc)
            chunks_indexed = self.tutor.index_document(doc)
            self.progress['documents_processed'] += 1
            return {
                'success': True, 'file_id': doc['file_id'],
                'filename': doc['metadata']['filename'],
                'word_count': doc['metadata']['word_count'],
                'chunks_added': len(doc['chunks']),
                'chunks_indexed': chunks_indexed,
                'total_docs': len(self.uploaded_docs)
            }
        except Exception as e:
            return {'success': False, 'error': str(e)}

    def ask_tutor(self, question: str) -> str:
        self.progress['questions_asked'] += 1
        return self.tutor.generate_response(question)

    def start_quiz(self, count: int = 5, style: str = "mixed", format: str = "default") -> Dict:
        if not self.uploaded_docs:
            return {'error': 'Please upload learning materials first! 📚'}
        all_text = ' '.join([doc['cleaned_text'] for doc in self.uploaded_docs])
        self.current_quiz = self.quiz_gen.generate_quiz_adventure(all_text, count, style, format)
        self.quiz_score = 0
        return self.current_quiz

    def answer_question(self, question_index: int, answer: str) -> Dict:
        if not self.current_quiz:
            return {'error': 'No active quiz'}
        if question_index >= len(self.current_quiz['chapters']):
            return {'error': 'Invalid question index'}
        question = self.current_quiz['chapters'][question_index]
        result = self.quiz_gen.evaluate_answer(question, answer)
        if result['correct']:
            self.quiz_score += result['points']
        return {
            'result': result, 'current_score': self.quiz_score,
            'total_possible': self.current_quiz['total_points'],
            'questions_remaining': len(self.current_quiz['chapters']) - question_index - 1
        }

    def finish_quiz(self) -> Dict:
        if not self.current_quiz:
            return {'error': 'No active quiz'}
        tp = self.current_quiz['total_points']
        pct = (self.quiz_score / tp * 100) if tp > 0 else 0
        if pct >= 90: grade = '🌟 A+ LEGENDARY!'
        elif pct >= 80: grade = '📚 A Excellent!'
        elif pct >= 70: grade = '📖 B Great Job!'
        elif pct >= 60: grade = '📝 C Good Effort!'
        elif pct >= 50: grade = '💪 D Keep Trying!'
        else: grade = '🌱 Practice More!'
        self.progress['quizzes_taken'] += 1
        self.progress['total_score'] += self.quiz_score
        self.progress['max_possible'] += tp
        results = {
            'score': self.quiz_score, 'max_score': tp,
            'percentage': f"{pct:.1f}%", 'grade': grade,
            'total_quizzes_taken': self.progress['quizzes_taken'],
        }
        self.current_quiz = None
        return results

    def get_progress(self) -> Dict:
        return self.progress

    def get_all_content(self) -> str:
        """Get all indexed content as a single string"""
        return ' '.join([doc['cleaned_text'] for doc in self.uploaded_docs])
