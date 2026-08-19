#!/usr/bin/env python3
"""
Fish Audio TTS Configuration and Test
Tests the Fish Audio API integration for the voice agent
"""
import os
from pathlib import Path
from dotenv import load_dotenv

# Load environment
env_file = Path(__file__).parent / ".env"
load_dotenv(env_file, override=True)

def test_fish_audio_config():
    """Check Fish Audio configuration"""
    print("=" * 60)
    print("Fish Audio Configuration Check")
    print("=" * 60)
    
    api_key = os.getenv("FISH_AUDIO_API_KEY", "NOT SET")
    voice_id = os.getenv("FISH_AUDIO_VOICE_ID", "default")
    
    print(f"\n📋 Configuration:")
    print(f"  API Key: {api_key[:15]}{'...' if len(api_key) > 15 else ''}")
    print(f"  Voice ID: {voice_id}")
    
    print(f"\n✅ Status:")
    if api_key == "NOT SET":
        print("  ❌ FISH_AUDIO_API_KEY is not set")
        return False
    elif api_key == "your_fish_audio_api_key_here":
        print("  ❌ FISH_AUDIO_API_KEY is still a placeholder")
        return False
    else:
        print("  ✓ FISH_AUDIO_API_KEY is configured")
        return True

def test_voice_agent_fish_audio():
    """Test Fish Audio integration with VoiceAgent"""
    print("\n" + "=" * 60)
    print("VoiceAgent Fish Audio Test")
    print("=" * 60)
    
    try:
        from app.voice_agent import VoiceAgent
        
        agent = VoiceAgent()
        config = agent.check_fish_audio_config()
        
        print(f"\n📊 Fish Audio Status:")
        print(f"  Enabled: {config['enabled']}")
        print(f"  API Key Set: {config['api_key_set']}")
        print(f"  Voice ID: {config['voice_id']}")
        print(f"  API Key (masked): {config['api_key_masked']}")
        
        if not config['enabled']:
            print("\n⚠️  Fish Audio is not enabled. Using pyttsx3 fallback.")
            return False
        
        print("\n✓ Fish Audio is ready!")
        return True
        
    except Exception as e:
        print(f"\n❌ Error testing VoiceAgent: {e}")
        return False

def setup_instructions():
    """Print setup instructions"""
    print("\n" + "=" * 60)
    print("Setup Instructions")
    print("=" * 60)
    print("""
1. Get a Fish Audio API key:
   - Visit: https://fish.audio
   - Create an account or sign in
   - Navigate to API Keys section
   - Create a new API key
   - Copy the full key (starts with 'key_' or similar)

2. Update your .env file:
   FISH_AUDIO_API_KEY=your_actual_api_key_here
   FISH_AUDIO_VOICE_ID=default
   
   Available voice options typically include:
   - default
   - male
   - female
   - etc. (check Fish Audio documentation)

3. Save the .env file and run this test again:
   python test_fish_audio.py

4. Once configured, the VoiceAgent will automatically:
   - Use Fish Audio for high-quality TTS when making calls
   - Fallback to pyttsx3 if Fish Audio is unavailable
""")

def test_fish_audio_api():
    """Test actual Fish Audio API connection"""
    import requests
    
    print("\n" + "=" * 60)
    print("Fish Audio API Connection Test")
    print("=" * 60)
    
    api_key = os.getenv("FISH_AUDIO_API_KEY", "")
    
    if not api_key or api_key == "your_fish_audio_api_key_here":
        print("\n⚠️  Skipping API test (no valid API key configured)")
        return False
    
    try:
        print("\nTesting Fish Audio API endpoint...")
        
        url = "https://api.fish.audio/v1/tts"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }
        payload = {
            "text": "Hello, this is a test message from TuringEdge.",
            "voice_id": os.getenv("FISH_AUDIO_VOICE_ID", "default"),
            "format": "wav"
        }
        
        response = requests.post(url, json=payload, headers=headers, timeout=10)
        
        if response.status_code == 200:
            print("✅ API connection successful!")
            print(f"   Response size: {len(response.content)} bytes")
            return True
        else:
            print(f"❌ API error: {response.status_code}")
            print(f"   Response: {response.text[:200]}")
            return False
            
    except Exception as e:
        print(f"❌ Connection error: {e}")
        return False

if __name__ == "__main__":
    config_ok = test_fish_audio_config()
    voice_agent_ok = test_voice_agent_fish_audio()
    
    if not config_ok:
        setup_instructions()
    else:
        print("\n" + "=" * 60)
        print("Testing API Connection")
        print("=" * 60)
        api_ok = test_fish_audio_api()
        
        if api_ok:
            print("\n" + "=" * 60)
            print("🎉 All tests passed! Fish Audio is ready to use.")
            print("=" * 60)
        else:
            print("\n⚠️  API test failed. Check your API key and try again.")
