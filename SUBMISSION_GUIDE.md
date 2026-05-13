# StudyBuddy Submission Guide

This guide provides step-by-step instructions to set up and run the **StudyBuddy** platform for evaluation.

## 📋 Prerequisites

Before starting, ensure you have the following installed:
1.  **XAMPP**: To run the Apache server and MySQL database.

---

## 🚀 Setup Instructions

### 1. Deployment
If you need to move the files to your XAMPP `htdocs` directory:
1.  Run the `deploy.bat` file in the project root.
2.  It will automatically copy all necessary files to `C:\xampp\htdocs\studybuddy\`.

### 2. Database Setup
1.  Open the **XAMPP Control Panel** and start **Apache** and **MySQL**.
2.  Open your browser and navigate to: `http://localhost/studybuddy/php/setup/install.php`.
3.  Enter your database credentials (default: Host=`localhost`, User=`root`, Password=`[empty]`).
4.  Click **"Install Database"**. This will create the `studybuddy` database and all required tables.

---

## 🧪 Testing the Platform

1.  Open `http://localhost/studybuddy/` in your browser.
2.  **Register** a new account.
3.  Go to **Study Sets** and create a new set.
4.  **Upload a PDF, PowerPoint, or Image** (e.g., lecture notes).
5.  Organize your materials and track your progress on the **Dashboard**.
6.  Earn XP and level up as you manage your academic assets!

---

## 🛠️ Troubleshooting

*   **Database Error**: Ensure MySQL is started in XAMPP and you've run the `install.php` script.
*   **Path Issues**: Run `diagnostic.php` in the root of the site to check system health and verify all folders exist.

---
**StudyBuddy - Final Year Project Submission**
