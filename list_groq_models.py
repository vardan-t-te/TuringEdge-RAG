import os
from dotenv import load_dotenv
from groq import Groq

load_dotenv(override=True)

key = os.getenv("GROQ_API_KEY")

if not key:
    raise RuntimeError("GROQ_API_KEY missing")

try:
    client = Groq(api_key=key)
    print("Available Groq models:")
    print("-" * 40)
    
    models = client.models.list()
    for model in models.data:
        print(model.id)
        
except Exception as e:
    print(f"Error: {e}")
