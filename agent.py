import json
import os

from dotenv import load_dotenv
from groq import Groq

from tools import TOOL_SCHEMAS, run_tool


load_dotenv()

client = Groq(
    api_key=os.getenv("GROQ_API_KEY")
)

MODEL = "openai/gpt-oss-20b"


SYSTEM_PROMPT = """You are an AI Academic Advisor for BSCS and BSIT students.

Work step by step and use tools instead of guessing.

1. Read the saved profile first.
2. Save any new details the student shares.
3. For GPA calculations, call calculate_required_gpa using EXACTLY these parameter names:
   - current_cgpa
   - completed_credits
   - target_cgpa
   - next_credits

Never use current_gpa or target_gpa.

4. Use recommend_courses for course advice.
5. Check the handbook before stating university rules.
6. When saving a profile, only include information the student has actually provided. Never send null values. Omit unknown fields.
If important information is missing, ask for it.
Never invent courses or rules.

7. For degree completion questions, call degree_progress.
8. You only help with academics. Politely decline other topics.

End with a short, clear action plan.
"""


def run_agent(question, history, student_id):

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        }
    ]

    messages += history[-6:]

    messages.append({
        "role": "user",
        "content": question
    })

    steps = []

    for _ in range(8):

        reply = client.chat.completions.create(
            model=MODEL,
            messages=messages,
            tools=TOOL_SCHEMAS,
            temperature=0.2
        ).choices[0].message

        if not reply.tool_calls:
            return reply.content, steps

        messages.append({
            "role": "assistant",
            "content": reply.content or "",
            "tool_calls": [
                {
                    "id": t.id,
                    "type": "function",
                    "function": {
                        "name": t.function.name,
                        "arguments": t.function.arguments
                    }
                }
                for t in reply.tool_calls
            ]
        })

        for call in reply.tool_calls:

            try:
                args = json.loads(call.function.arguments or "{}") or {}
                result = run_tool(call.function.name, args, student_id)
            except json.JSONDecodeError:
                args = {}
                result = {"error": "Invalid arguments. Please call the tool again."}

            steps.append({
                "tool": call.function.name,
                "input": args,
                "output": result
            })

            messages.append({
                "role": "tool",
                "tool_call_id": call.id,
                "content": json.dumps(result)
            })

    return "I could not finish this task. Please ask a simpler question.", steps