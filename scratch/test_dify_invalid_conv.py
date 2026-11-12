import os
import sys
import requests

from dotenv import load_dotenv
load_dotenv(override=True)

api_key = os.getenv("DIFY_CHATBOT_API_KEY", "").strip()
url = f"{os.getenv('DIFY_API_URL', 'https://api.dify.ai/v1').strip().rstrip('/')}/chat-messages"

headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json",
}

print("Test 1: sending with conversation_id='fallback-session'")
payload = {
    "inputs": {},
    "query": "Hello",
    "response_mode": "blocking",
    "conversation_id": "fallback-session",
    "user": "student_01"
}
res = requests.post(url, json=payload, headers=headers)
print("Status code:", res.status_code)
print("Response:", res.text)
