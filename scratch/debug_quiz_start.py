import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(parent_dir, ".env"), override=True)

from app.container import bootstrap_application

container = bootstrap_application()
quiz_ctrl = container.quiz_controller

print("Calling quiz_ctrl.start_remedial_quiz for node N1...")
res = quiz_ctrl.start_remedial_quiz(user_id=1, node_id="N1", count=5, use_ai_generation=True)
print("Success:", res.success)
if res.data:
    session = res.data
    print(f"Session id: {session.session_id}, total questions: {len(session.questions)}")
    for idx, q in enumerate(session.questions, 1):
        print(f"  Q{idx} ({q.source_type.value}): {q.content[:50]}... | Ans: {q.correct_option}")
else:
    print("Error message:", res.message)
