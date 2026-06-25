# StudyBuddy - Smart Learning Platform

## Overview
A modern learning platform designed to help students organize materials, track progress, and master their course content through an elegant, focused interface. StudyBuddy turns your scattered slides and notes into an organized academic library.

## Project Structure
- `index.html`, `dashboard.html`, etc. - Application frontend (Root level)
- `css/` - Custom design system and theme styles
- `js/` - Frontend logic and theme management
- `php/` - Main backend logic (Auth and API)
- `assets/` - Images and visual assets
- `uploads/` - Storage for user-uploaded study materials

## Features
- ✅ **Secure Authentication**: BCrypt hashing and session management.
- ✅ **Study Set Management**: Organize materials by course or topic.
- ✅ **Modern File Management**: Support for PDF, Word, PowerPoint, Text, and Images.
- ✅ **Progress Tracking**: Dashboard with learning trends and activity logs.
- ✅ **Focus-First Design**: Distraction-free interface for intensive revision sessions.

## Quick Start
1.  **Deploy**: Run `deploy.bat` to move files to XAMPP `htdocs`.
2.  **Database**: Navigate to `http://localhost/studybuddy/php/setup/install.php` to set up the DB.
3.  **Explore**: Open `http://localhost/studybuddy/` and sign up!

## AI Backend Setup
If you want the AI features to work without depending on a specific local port, configure Apache to proxy requests for the AI endpoints to the Python backend.

Add this to your Apache virtual host or `.conf` file and restart Apache:

```apache
<VirtualHost *:80>
    ServerName localhost

    ProxyPreserveHost On

    ProxyPass /upload http://127.0.0.1:8000/upload
    ProxyPassReverse /upload http://127.0.0.1:8000/upload

    ProxyPass /chat http://127.0.0.1:8000/chat
    ProxyPassReverse /chat http://127.0.0.1:8000/chat

    ProxyPass /health http://127.0.0.1:8000/health
    ProxyPassReverse /health http://127.0.0.1:8000/health

    ProxyPass /api/ http://127.0.0.1:8000/api/
    ProxyPassReverse /api/ http://127.0.0.1:8000/api/
</VirtualHost>
```

This keeps the application working from `http://localhost/studybuddy/` while the Python AI service runs on any internal port.

## Documentation
*   [SUBMISSION_GUIDE.md](SUBMISSION_GUIDE.md) - Detailed setup instructions.
*   [PROJECT_REPORT.md](PROJECT_REPORT.md) - Technical architecture and feature report.
*   [THEME_GUIDE.md](THEME_GUIDE.md) - Documentation for the custom design system.

---
**Developed for Final Year Project (StudyBuddy Edition)**
