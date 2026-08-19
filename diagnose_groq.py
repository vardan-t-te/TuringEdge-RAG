#!/usr/bin/env python3
import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# Load environment
env_file = Path(__file__).parent / ".env"
load_dotenv(env_file, override=True)

print("=" * 60)
print("GROQ Configuration Diagnostic")
print("=" * 60)

# Check environment variables
api_key = os.getenv("GROQ_API_KEY", "NOT SET")
model = os.getenv("GROQ_MODEL", "NOT SET")

print(f"\n.env file location: {env_file}")
print(f"File exists: {env_file.exists()}")

if env_file.exists():
    with open(env_file) as f:
        lines = f.readlines()
    print(f"\n.env contents:")
    for line in lines:
        if "GROQ_API_KEY" in line:
            key_val = line.split("=", 1)[1].strip()
            masked = key_val[:10] + "..." if len(key_val) > 10 else key_val
            print(f"  {line.split('=')[0]}={masked}")
        elif "GROQ" in line:
            print(f"  {line.rstrip()}")

print(f"\nLoaded values:")
print(f"  GROQ_API_KEY: {api_key[:10]}{'...' if len(api_key) > 10 else ''}")
print(f"  GROQ_MODEL: {model}")

# Check if values are valid
print(f"\nValidation:")
if api_key == "NOT SET":
    print("  ❌ GROQ_API_KEY is NOT SET")
elif api_key == "YOUR_NEW_API_KEY" or not api_key.startswith("gsk_"):
    print(f"  ❌ GROQ_API_KEY is invalid/placeholder: {api_key}")
else:
    print(f"  ✓ GROQ_API_KEY looks valid (starts with 'gsk_')")

if model == "NOT SET":
    print("  ❌ GROQ_MODEL is NOT SET")
elif model in ["llama-3.1-8b-instant", "llama-3.3-70b-versatile"]:
    print(f"  ✓ GROQ_MODEL is valid: {model}")
else:
    print(f"  ⚠ GROQ_MODEL might be valid but unusual: {model}")

print("\n" + "=" * 60)
print("ACTION REQUIRED:")
print("=" * 60)
if api_key == "YOUR_NEW_API_KEY" or not api_key.startswith("gsk_"):
    print("""
1. Go to https://console.groq.com/keys
2. Sign in or create an account
3. Generate a new API key
4. Copy the key (starts with 'gsk_')
5. Update .env file - set:
   GROQ_API_KEY=<your-new-key-here>
6. Run this script again to verify
""")
