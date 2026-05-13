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
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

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

class SimpleVectorStore:
    """Vector store using TF-IDF"""

    def __init__(self):
        self.documents = []
        self.vectorizer = TfidfVectorizer(
            stop_words='english', max_features=5000, ngram_range=(1, 2)
        )
        self.tfidf_matrix = None
        self.is_fitted = False

    def add_documents(self, texts: List[str], metadata: List[Dict] = None):
        if metadata is None:
            metadata = [{} for _ in texts]
        for text, meta in zip(texts, metadata):
            self.documents.append({'text': text, 'metadata': meta})
        all_texts = [doc['text'] for doc in self.documents]
        if len(all_texts) > 0:
            self.tfidf_matrix = self.vectorizer.fit_transform(all_texts)
            self.is_fitted = True
        return len(self.documents)

    def search(self, query: str, top_k: int = 3) -> List[str]:
        if not self.is_fitted or self.tfidf_matrix is None:
            return []
        query_vector = self.vectorizer.transform([query])
        similarities = cosine_similarity(query_vector, self.tfidf_matrix)[0]
        top_indices = np.argsort(similarities)[-top_k:][::-1]
        return [self.documents[i]['text'] for i in top_indices if similarities[i] > 0]


class AITutorModel:
    """AI Tutor with keyword extraction and response generation"""

    def __init__(self):
        self.vector_store = SimpleVectorStore()
        self.knowledge_base = []
        self.conversation_history = []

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
        if not self.vector_store.is_fitted:
            return text.split()[:top_n]
        temp_vectorizer = TfidfVectorizer(stop_words='english', max_features=top_n)
        try:
            temp_vectorizer.fit_transform([text])
            return temp_vectorizer.get_feature_names_out().tolist()
        except Exception:
            return [w for w in text.split() if len(w) > 3][:top_n]

    def generate_response(self, question: str, context: List[str] = None) -> str:
        if context is None:
            context = self.query_knowledge(question)
        if not context:
            return ("📚 **I need some learning materials first!**\n\n"
                    "Please upload your study materials (PDF, Word, TXT, etc.) "
                    "and I'll be happy to help you learn!")
        combined_text = " ".join(context[:3])
        sentences = [s.strip() for s in combined_text.split('.') if len(s.strip()) > 20]
        keywords = self._extract_keywords(combined_text)
        bullet_points = '\n'.join(f'• {s[:150]}' for s in sentences[:3])
        response = (
            f"📚 **Based on Your Learning Materials:**\n\n"
            f"**Your Question:** {question}\n\n"
            f"**Key Concepts Found:**\n{bullet_points}\n\n"
            f"**Important Terms:** {', '.join(keywords[:5])}\n\n"
            f"**📝 Summary:** Your study materials contain relevant information "
            f"about this topic. Let me break it down further if needed.\n\n"
            f"**💡 Study Tips:**\n"
            f"• Create flashcards with the key terms above\n"
            f"• Try explaining these concepts in your own words\n"
            f"• Take a quiz to test your understanding"
        )
        self.conversation_history.append({
            'question': question, 'timestamp': datetime.now().isoformat()
        })
        return response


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

    def generate_quiz_adventure(self, content: str, num_questions: int = 5) -> Dict:
        sentences = [s.strip() for s in content.split('.') if len(s.strip()) > 20]
        if not sentences:
            sentences = [content[:200]]
        adventure = {
            'title': "🎮 Learning Adventure: Discover Knowledge!",
            'story': f"Welcome to your epic learning quest! {len(sentences)} concepts await!",
            'chapters': [], 'total_points': 0,
            'power_ups': random.sample(self.power_ups, min(3, len(self.power_ups))),
        }
        quiz_types = list(QuizType)
        random.shuffle(quiz_types)
        for i in range(num_questions):
            qt = quiz_types[i % len(quiz_types)]
            difficulty = min(i // 2 + 1, 5)
            concept = sentences[i % len(sentences)]
            q = self._create_question(qt, concept, difficulty, i)
            adventure['chapters'].append(q.to_dict())
            adventure['total_points'] += q.points
        return adventure

    def _create_question(self, q_type, concept, difficulty, index):
        qid = hashlib.md5(f"{q_type}{concept}{index}{datetime.now()}".encode()).hexdigest()[:8]
        generators = {
            QuizType.RIDDLE: self._make_riddle, QuizType.PUZZLE: self._make_puzzle,
            QuizType.WORD_GAME: self._make_word_game, QuizType.MCQ_BATTLE: self._make_mcq,
            QuizType.TRUE_FALSE: self._make_tf, QuizType.FILL_BLANK: self._make_fill,
            QuizType.MATCHING: self._make_match, QuizType.CODE_BREAKER: self._make_code,
            QuizType.STORY_QUEST: self._make_story, QuizType.TIME_TRIAL: self._make_time,
            QuizType.BOSS_BATTLE: self._make_boss,
        }
        return generators.get(q_type, self._make_mcq)(qid, concept, difficulty)

    def _make_riddle(self, qid, concept, diff):
        riddles = [
            ("I speak without a mouth, teach without a classroom. What am I?", "Knowledge"),
            ("I have keys but no locks, space but no room. What am I?", "A keyboard"),
        ]
        r, a = random.choice(riddles)
        return GameQuestion(qid, QuizType.RIDDLE,
            f"🧩 RIDDLE TIME!\n\n{r}\n\n(Related to: {concept[:50]}...)",
            "Think creatively about learning", [a, "A book", "The internet", "A teacher"],
            a, f"The answer is '{a}'. Related: {concept[:100]}",
            15, 45, random.choice(self.power_ups),
            "🧩 Riddles improve lateral thinking!", diff, "🧩")

    def _make_puzzle(self, qid, concept, diff):
        words = [w for w in concept.split() if len(w) > 4][:5]
        if len(words) >= 3:
            scrambled = []
            for w in words:
                c = list(w); random.shuffle(c); scrambled.append(''.join(c))
            q = f"🧠 UNSCRAMBLE: {' | '.join(scrambled)}"
            a = ' '.join(words)
        else:
            q = f"🧠 Complete: {concept[:50]}... → ???"
            a = concept[:50]
        return GameQuestion(qid, QuizType.PUZZLE, q, "Look at key terms", [],
            a, f"Key terms: {concept[:100]}", 20, 60, '🧩 Pattern Recognition',
            "🧠 Puzzles activate both brain hemispheres!", diff, "🧠")

    def _make_word_game(self, qid, concept, diff):
        kw = [w for w in concept.split() if len(w) > 4][:4]
        a = ', '.join(kw) if kw else concept[:30]
        return GameQuestion(qid, QuizType.WORD_GAME,
            f"🔍 Find key terms:\n\n{concept[:150]}", "Look for 5+ letter words", [],
            a, "Great detective work!", 12, 40, '🔍 Magnifying Glass',
            "🔤 Word games boost vocabulary 60%!", diff, "🔍")

    def _make_mcq(self, qid, concept, diff):
        correct = f"A) {concept[:80]}"
        opts = [correct, "B) Different interpretation", "C) Similar but incorrect", "D) Opposite meaning"]
        random.shuffle(opts)
        return GameQuestion(qid, QuizType.MCQ_BATTLE,
            f"⚔️ BATTLE QUIZ!\n\n'{concept[:150]}...'\n\nChoose correctly:",
            "Read carefully", opts, "A", "Victory!", 10, 30,
            '🛡️ Battle Shield', "⚔️ Quick decisions improve exam performance!", diff, "⚔️")

    def _make_tf(self, qid, concept, diff):
        is_true = random.choice([True, False])
        stmt = concept[:200]
        if not is_true:
            if " is " in stmt: stmt = stmt.replace(" is ", " is NOT ")
            elif " can " in stmt: stmt = stmt.replace(" can ", " cannot ")
            else: stmt = "NOT " + stmt
        ans = "TRUE" if is_true else "FALSE"
        return GameQuestion(qid, QuizType.TRUE_FALSE,
            f"✅ True or False?\n\n{stmt}", "Trust your understanding",
            ["TRUE ✅", "FALSE ❌"], ans,
            f"It's {ans}!", 5, 10, '⚡ Quick Thinking',
            "✅ Rapid true/false builds quick recall!", diff, "✅")

    def _make_fill(self, qid, concept, diff):
        words = concept.split()
        if len(words) > 6:
            idx = random.randint(1, min(len(words)-2, 10))
            ans = words[idx]; words[idx] = "_____"
            q = f"✍️ FILL THE GAP:\n\n{' '.join(words[:15])}"
        else:
            q = f"✍️ Complete: {concept[:50]}..."
            ans = concept[:30]
        return GameQuestion(qid, QuizType.FILL_BLANK, q,
            f"Starts with '{ans[0]}', {len(ans)} letters", [],
            ans, f"'{ans}' is correct!", 10, 25, '✍️ Auto-Hint',
            "📝 Fill-in-the-blank improves recall 55%!", diff, "✍️")

    def _make_match(self, qid, concept, diff):
        terms = [w for w in concept.split() if len(w) > 4][:4]
        if len(terms) >= 2:
            pairs = [f"Term {i+1}: {terms[i]} → ???" for i in range(len(terms))]
            q = "🔗 MATCH:\n\n" + "\n".join(pairs)
            a = ", ".join(terms)
        else:
            q = f"🔗 Match concepts from:\n{concept[:150]}"
            a = concept[:50]
        return GameQuestion(qid, QuizType.MATCHING, q, "Connect terms", [],
            a, "Excellent matching!", 15, 45, '🔗 Link Vision',
            "🔗 Matching enhances associative memory 35%!", diff, "🔗")

    def _make_code(self, qid, concept, diff):
        shift = random.randint(2, 5)
        encoded = ''
        txt = concept[:50]
        for c in txt:
            if c.isalpha():
                base = ord('A') if c.isupper() else ord('a')
                encoded += chr((ord(c) - base + shift) % 26 + base)
            else:
                encoded += c
        return GameQuestion(qid, QuizType.CODE_BREAKER,
            f"💻 CODE BREAKER (Caesar shift {shift}):\n\n'{encoded}'",
            f"Shift backward by {shift}", [], txt,
            f"Decoded: '{concept[:100]}'", 25, 90, '🔑 Cipher Key',
            "💻 Code breaking develops logical thinking!", diff, "💻")

    def _make_story(self, qid, concept, diff):
        return GameQuestion(qid, QuizType.STORY_QUEST,
            f"📖 STORY QUEST\n\nA holographic mentor says:\n\n'{concept[:150]}'\n\nWhat's the key lesson?",
            "Think about the main message", [], concept[:100],
            "You grasped the wisdom!", 20, 60, '📖 Story Vision',
            "📚 Stories make info 22x more memorable!", diff, "📖")

    def _make_time(self, qid, concept, diff):
        return GameQuestion(qid, QuizType.TIME_TRIAL,
            f"⏱️ SPEED ROUND! (15s)\n\nSummarize:\n\n{concept[:150]}",
            "Trust your instincts!", [], concept[:50],
            "Great speed!", 15, 15, '⚡ Lightning Reflexes',
            "⚡ Speed training improves test performance 30%!", diff, "⏱️")

    def _make_boss(self, qid, concept, diff):
        bosses = ["Knowledge Kraken 🐙", "Professor Puzzleton 🧩", "Learning Dragon 🐉"]
        return GameQuestion(qid, QuizType.BOSS_BATTLE,
            f"👾 BOSS: {random.choice(bosses)}\n\nMaster this:\n\n{concept[:200]}",
            "Combine ALL your knowledge", [], concept,
            "🏆 EPIC VICTORY! Legendary achievement!", 50, 120,
            '⭐ Ultimate Power-Up', "🏆 Boss battles reinforce cumulative learning!", diff, "👾")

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

    def start_quiz(self, num_questions: int = 5) -> Dict:
        if not self.uploaded_docs:
            return {'error': 'Please upload learning materials first! 📚'}
        all_text = ' '.join([doc['cleaned_text'] for doc in self.uploaded_docs])
        self.current_quiz = self.quiz_gen.generate_quiz_adventure(all_text, num_questions)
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
