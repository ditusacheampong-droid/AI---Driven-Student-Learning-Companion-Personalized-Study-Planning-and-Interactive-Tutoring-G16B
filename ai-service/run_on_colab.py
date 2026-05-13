"""
========================================================
🚀 PASTE THIS ENTIRE FILE INTO A SINGLE GOOGLE COLAB CELL
========================================================

Steps:
1. Open Google Colab: https://colab.research.google.com
2. Create a New Notebook
3. Copy-paste this ENTIRE file into the first cell
4. Click Run (▶️)
5. Wait for the ngrok URL to appear
6. Copy the URL and paste it into chat.html sidebar
========================================================
"""

# ── STEP 1: Install Dependencies ──
print("📦 Installing dependencies...")
!pip install -q fastapi==0.104.1 uvicorn==0.24.0 python-multipart==0.0.6
!pip install -q pyngrok==7.0.0 nest_asyncio
!pip install -q --force-reinstall "numpy<2.0"
!pip install -q "scikit-learn==1.3.2"
!pip install -q "PyPDF2==3.0.1" "python-docx==1.0.1" "openpyxl==3.1.2"
!pip install -q "pandas==2.0.3" "Pillow==10.1.0"
print("✅ Dependencies installed!")

# ── STEP 2: Upload your ai_tutor_colab.py and app.py ──
print("\n📤 Uploading your AI Brain files...")
from google.colab import files
import os

# Check if files already exist
if not os.path.exists('ai_tutor_colab.py') or not os.path.exists('app.py'):
    print("⬆️  Please upload TWO files when prompted:")
    print("   1. ai_tutor_colab.py")
    print("   2. app.py")
    print("   (Both are in your ai-service folder)")
    uploaded = files.upload()
    print(f"✅ Uploaded: {list(uploaded.keys())}")
else:
    print("✅ Files already present!")

# Create uploads directory
os.makedirs('uploads', exist_ok=True)

# ── STEP 3: Start the FastAPI server with ngrok ──
print("\n🚀 Starting AI Tutor server...")

import nest_asyncio
nest_asyncio.apply()

from pyngrok import ngrok
import threading
import uvicorn
import time

# Kill any existing tunnels
try:
    ngrok.kill()
except:
    pass

# ⚠️ IMPORTANT: Set your ngrok auth token here
# Get your FREE token at: https://dashboard.ngrok.com/get-started/your-authtoken
# Uncomment the next line and paste your token:
# ngrok.set_auth_token("YOUR_NGROK_AUTH_TOKEN_HERE")

# Start the FastAPI server in a background thread
def run_server():
    from app import app
    uvicorn.run(app, host="0.0.0.0", port=8000)

server_thread = threading.Thread(target=run_server, daemon=True)
server_thread.start()

# Give the server a moment to start
time.sleep(3)

# Create ngrok tunnel
public_url = ngrok.connect(8000)

print("\n" + "="*60)
print("🎉 AI TUTOR SERVER IS RUNNING!")
print("="*60)
print(f"\n🌐 YOUR PUBLIC URL: {public_url}")
print(f"\n📋 WHAT TO DO NEXT:")
print(f"   1. Copy this URL: {public_url}")
print(f"   2. Open chat.html in your browser")
print(f"   3. Paste the URL in the sidebar 'AI Backend Connection' box")
print(f"   4. Upload a PDF/DOCX/TXT and start chatting!")
print(f"\n⚠️  Keep this Colab tab OPEN while using the AI Tutor")
print("="*60)

# Keep the cell running
import time
try:
    while True:
        time.sleep(60)
        print(f"⏰ Server still running... ({public_url})")
except KeyboardInterrupt:
    print("\n👋 Server stopped!")
    ngrok.kill()
