#!/usr/bin/env python3
"""
Quick test to verify Groq API key validity
Run this after updating your .env file with a new API key
"""
import os
from pathlib import Path
from dotenv import load_dotenv
from groq import Groq

# Load .env
env_file = Path(__file__).parent / ".env"
load_dotenv(env_file, override=True)

api_key = os.getenv("GROQ_API_KEY", "NOT SET")
model = os.getenv("GROQ_MODEL", "NOT SET")

print("=" * 60)
print("Testing Groq API Connection")
print("=" * 60)
print(f"API Key (masked): {api_key[:10]}...{api_key[-5:]}")
print(f"Model: {model}")
print()

if api_key == "NOT SET" or not api_key.startswith("gsk_"):
    print("❌ API Key is invalid or not set in .env")
    print("   Please add: GROQ_API_KEY=gsk_...")
    exit(1)

try:
    print("Testing connection to Groq API...")
    client = Groq(api_key=api_key)
    
    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": "Say hello!"}],
        max_tokens=10
    )
    
    print("✅ SUCCESS! API connection works!")
    print(f"Response: {response.choices[0].message.content}")
    
except Exception as e:
    print(f"❌ ERROR: {e}")
    print()
    print("Your API key appears to be invalid or expired.")
    print()
    print("To fix this:")
    print("1. Go to: https://console.groq.com/keys")
    print("2. Delete any old keys")
    print("3. Create a NEW API key")
    print("4. Copy the full key (starts with 'gsk_')")
    print("5. Update .env file:")
    print("   GROQ_API_KEY=<paste-your-new-key-here>")
    print("6. Run this script again")
    exit(1)
