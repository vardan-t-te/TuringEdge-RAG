import os
from groq import Groq

client = Groq(
    api_key=os.environ.get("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")
)

response = client.chat.completions.create(
    model="llama-3.1-8b-instant",
    messages=[
        {
            "role": "user",
            "content": "Explain what Python is in simple terms."
        }
    ]
)

print(response.choices[0].message.content)