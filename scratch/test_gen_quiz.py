import os
import sys

current_dir = os.path.dirname(os.path.abspath(__file__))
parent_dir = os.path.dirname(current_dir)
sys.path.append(parent_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(parent_dir, ".env"), override=True)

from ai.adapters import get_llm_adapter
from ai.validator import AIResponseValidator

print("1. Testing get_llm_adapter...")
adapter = get_llm_adapter()
print(f"Adapter: {type(adapter).__name__}")

prompt = '{"node_id": "N1", "node_name": "Động từ To Be", "weakness_score": "5.0", "count": "5"}'
print("2. Calling call_api_generate_quiz...")
try:
    res = adapter.call_api_generate_quiz(prompt)
    print("Success:", res.success)
    print("Raw text from Dify GenTest:\n", res.raw_text)
    
    print("\n3. Validating and parsing questions...")
    validator = AIResponseValidator()
    questions = validator.validate_and_parse_questions(res.raw_text, node_id="N1", expected_count=5)
    print(f"Parsed {len(questions)} questions successfully!")
    for q in questions:
        print(f"  - {q.content} | {q.correct_option}")
except Exception as e:
    print(f"ERROR: {type(e).__name__}: {str(e)}")

