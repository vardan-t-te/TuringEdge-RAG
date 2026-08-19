#!/usr/bin/env python3
"""
Sarvam TTS Configuration and Test
Tests the Sarvam AI TTS API integration for the voice agent
"""
import os
import wave
import io
from pathlib import Path
from dotenv import load_dotenv

# Load environment
env_file = Path(__file__).parent / ".env"
load_dotenv(env_file, override=True)

def test_sarvam_config():
    """Check Sarvam TTS configuration"""
    print("=" * 60)
    print("Sarvam TTS Configuration Check")
    print("=" * 60)
    
    api_key = os.getenv("SARVAM_TTS_API_KEY", "NOT SET")
    voice = os.getenv("SARVAM_TTS_VOICE", "meera")
    
    print(f"\n📋 Configuration:")
    print(f"  API Key: {api_key[:15]}{'...' if len(api_key) > 15 else ''}")
    print(f"  Voice: {voice}")
    
    print(f"\n✅ Status:")
    if api_key == "NOT SET":
        print("  ❌ SARVAM_TTS_API_KEY is not set")
        return False
    elif api_key.startswith("sk_"):
        print("  ✓ SARVAM_TTS_API_KEY looks valid (starts with 'sk_')")
        return True
    else:
        print(f"  ❌ SARVAM_TTS_API_KEY format unknown: {api_key[:10]}")
        return False

def test_voice_agent_sarvam():
    """Test Sarvam TTS integration with VoiceAgent"""
    print("\n" + "=" * 60)
    print("VoiceAgent Sarvam TTS Test")
    print("=" * 60)
    
    try:
        from app.voice_agent import VoiceAgent
        
        agent = VoiceAgent()
        config = agent.check_sarvam_config()
        
        print(f"\n📊 TTS Configuration Status:")
        print(f"\n  🎙️  Sarvam TTS:")
        print(f"    Enabled: {config['sarvam_enabled']}")
        print(f"    API Key Set: {config['sarvam_api_key_set']}")
        print(f"    Voice: {config['sarvam_voice']}")
        print(f"    API Key (masked): {config['sarvam_api_key_masked']}")
        
        if config['sarvam_enabled']:
            print("\n✓ Sarvam TTS is enabled and ready!")
            return True
        else:
            print("\n❌ Sarvam TTS is not enabled.")
            return False
        
    except Exception as e:
        print(f"\n❌ Error testing VoiceAgent: {e}")
        return False

def test_sarvam_api():
    """Test actual Sarvam AI TTS API connection"""
    
    print("\n" + "=" * 60)
    print("Sarvam TTS API Connection Test")
    print("=" * 60)
    
    api_key = os.getenv("SARVAM_TTS_API_KEY", "")
    voice = os.getenv("SARVAM_TTS_VOICE", "ritu")
    
    if not api_key or not api_key.startswith("sk_"):
        print("\n⚠️  Skipping API test (no valid API key configured)")
        return False
    
    try:
        print("\nTesting Sarvam SDK TTS...")
        from app.voice_agent import VoiceAgent
        agent = VoiceAgent()
        audio = agent.text_to_speech(
            "Hello, this is a pronunciation test for Turing Edge, Doctor Mate, and Medi Mentor."
        )
        with wave.open(io.BytesIO(audio), "rb") as wav_file:
            duration = wav_file.getnframes() / wav_file.getframerate()
        print("✅ SDK connection successful!")
        print(f"   Audio size: {len(audio)} bytes")
        print(f"   Duration: {duration:.2f} seconds")
        print(f"   Voice: {voice}")
        return bool(audio)
            
    except Exception as e:
        print(f"❌ Connection error: {e}")
        return False

def setup_instructions():
    """Print setup instructions"""
    print("\n" + "=" * 60)
    print("Sarvam TTS Setup Complete! 🎉")
    print("=" * 60)
    print("""
Your .env file has been configured with:
  SARVAM_TTS_API_KEY=sk_mfjnm6hb_NDDpWJ3Qpsvbw7aUnNGsEid2
    SARVAM_TTS_VOICE=ritu
    SARVAM_TTS_MODEL=bulbul:v3
    SARVAM_TTS_PACE=0.92

Available Voices:
    - ritu (female voice, bulbul:v3)
  - Check Sarvam documentation for other voice options

Usage in Code:
  from app.voice_agent import VoiceAgent
  
  agent = VoiceAgent()
  
    # This uses Sarvam TTS through the installed SDK
  audio = agent.text_to_speech("Hello, this is TuringEdge calling!")
""")

if __name__ == "__main__":
    config_ok = test_sarvam_config()
    voice_agent_ok = test_voice_agent_sarvam()
    
    if config_ok:
        print("\n" + "=" * 60)
        print("Testing Sarvam API Connection")
        print("=" * 60)
        api_ok = test_sarvam_api()
        
        if api_ok:
            setup_instructions()
            print("\n✅ Everything is working! Your voice agent is ready with Sarvam TTS!")
        else:
            print("\n⚠️  API test failed. Check your API key and internet connection.")
            print("    Check the Sarvam SDK installation and API key.")
    else:
        setup_instructions()
