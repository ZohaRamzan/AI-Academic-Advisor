import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")

if not api_key:
    raise ValueError("API key not found!")

client = Groq(api_key=api_key)

reply = client.chat.completions.create(
    model="openai/gpt-oss-20b",
    messages=[
        {
            "role": "user",
            "content": "Hello! Introduce yourself as an AI Academic Advisor."
        }
    ]
)

print(reply.choices[0].message.content)