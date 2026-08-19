import os
from dotenv import load_dotenv
from groq import Groq

# Load .env
load_dotenv(override=True)

# Read configuration
api_key = os.getenv("GROQ_API_KEY")
model_name = os.getenv("GROQ_MODEL")

if not api_key:
    raise RuntimeError("GROQ_API_KEY is not set")

if not model_name:
    raise RuntimeError("GROQ_MODEL is not set")

print(f"Using model: {model_name}")

# Create Groq client
client = Groq(api_key=api_key)

# Send test request
response = client.chat.completions.create(
    model=model_name,
    messages=[
        {
            "role": "user",
            "content": "Hello! Tell me in one sentence that the Groq API is working."
        }
    ],
)

print("\nResponse:")
print(response.choices[0].message.content)