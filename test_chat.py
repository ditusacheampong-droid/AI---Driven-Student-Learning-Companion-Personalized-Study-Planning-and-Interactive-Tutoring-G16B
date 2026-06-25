import json, sys
import requests

url = 'http://127.0.0.1:8000/chat'
payload = {
    "question": "What is photosynthesis?",
    "history": [],
    "user_id": "default"
}
try:
    # Ensure console can handle Unicode (e.g., emojis)
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass
    resp = requests.post(url, json=payload, timeout=10)
    print('Status:', resp.status_code)
    print('Response:', resp.text)
except Exception as e:
    print('Error:', e)
    sys.exit(1)
