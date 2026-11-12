import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(parent_dir, ".env"), override=True)

from controllers.tutor_controller import TutorController
from app.container import bootstrap_application

print(f"AI_PROVIDER={os.getenv('AI_PROVIDER')}")
print(f"LLM_PROVIDER={os.getenv('LLM_PROVIDER')}")
print(f"DIFY_CHATBOT_API_KEY={os.getenv('DIFY_CHATBOT_API_KEY')[:10]}...")

container = bootstrap_application()
tutor_ctrl = container.tutor_controller

print("\n--- Calling tutor_ctrl.chat_with_tutor ---")
res = tutor_ctrl.chat_with_tutor(user_id=1, message="Xin chào, bạn là ai?", conversation_id="")
print("Success:", res.success)
print("Data answer:\n", res.data.answer if res.data else "None")
print("Data conv_id:", res.data.conversation_id if res.data else "None")
print("Message:", res.message)
