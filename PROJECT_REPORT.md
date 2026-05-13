# AI Study Platform - Project Report

## 1. Executive Summary
The **AI Study Platform** (G16B) is an advanced educational tool designed to leverage Large Language Models (LLMs) to enhance the learning experience. By integrating Google Gemini 1.5 Flash with a robust PHP/MySQL backend, the platform allows students to transform their lecture notes, slides, and textbooks into interactive study aids.

## 2. Technical Stack
*   **Frontend**: HTML5, Vanilla CSS3 (Custom Design System), JavaScript (ES6+).
*   **Backend**: PHP 8.1+ (Authentication & API Management).
*   **Database**: MySQL (Relational data for users, files, study sets, and progress).
*   **AI Micro-service**: Python (Flask) integrated with Google Gemini 1.5 Flash.
*   **Deployment**: Local XAMPP environment.

## 3. Core Features
### 3.1 Study Set Management
Users can organize their materials into "Study Sets" (e.g., Biology 101, Computer Networks). Each set supports multiple file uploads including PDFs, PowerPoints, and images.

### 3.2 Automated Text Extraction
Upon upload, the AI micro-service processes files using various libraries (PyPDF2, python-pptx, etc.) or multimodal LLM vision. This extraction allows the AI to understand the specific content of the user's materials.

### 3.3 Personalized AI Tutoring
A context-aware chat interface allows students to ask questions. The AI prioritizes the user's uploaded content, providing specific references to their materials rather than generic internet knowledge.

### 3.4 Smart Quiz Generation
The platform can dynamically generate five question types (Multiple Choice, True/False, Fill-blank, Short Answer, and Matching) based on the uploaded materials, enabling students to test their understanding effectively.

### 3.5 Progress Tracking
A dedicated dashboard provides statistics on quizzes taken, average scores, and recent activity, helping students stay on track with their learning goals.

## 4. System Architecture
The platform follows a decoupled architecture where the PHP backend handles user state and storage, while the Python Flask service handles computationally intensive AI tasks. This ensures scalability and better resource management.

```mermaid
graph TD
    User((User)) --> WebUI[Web Interface]
    WebUI --> PHP[PHP Backend]
    PHP --> DB[(MySQL Database)]
    PHP --> AI[Python AI Service]
    AI --> Gemini[Google Gemini API]
    WebUI --> Assets[Assets/CSS/JS]
```

## 5. Security & Best Practices
*   **Password Security**: Uses `password_hash()` with BCrypt for secure credential storage.
*   **Session Management**: Secure server-side sessions to protect user data.
*   **Data Sanitization**: Prepared statements to prevent SQL injection and input sanitization to prevent XSS.
*   **File Handling**: Secure file upload validation with size and extension limits.

## 6. Conclusion
The AI Study Platform successfully demonstrates the potential of AI in education. By providing a "walled garden" of knowledge based on the user's own materials, it reduces "hallucinations" and provides a highly relevant, personal learning experience.
