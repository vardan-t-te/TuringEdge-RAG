# Fish Audio TTS Integration Guide

## ✅ What's Been Done

Your project now supports **Fish Audio** for high-quality text-to-speech! Here's what was added:

### 1. **Updated `.env` file**
```
FISH_AUDIO_API_KEY=your_fish_audio_api_key_here
FISH_AUDIO_VOICE_ID=default
```

### 2. **Enhanced `app/voice_agent.py`**
- Added Fish Audio API support
- Automatic fallback to pyttsx3 if Fish Audio is unavailable
- New methods:
  - `_text_to_speech_fish_audio()` - Calls Fish Audio API
  - `_text_to_speech_pyttsx3()` - Local fallback
  - `check_fish_audio_config()` - Diagnostic method

### 3. **Test File: `test_fish_audio.py`**
- Configuration checker
- API connectivity test
- Setup instructions

---

## 🚀 Setup Steps

### Step 1: Get Fish Audio API Key

1. Visit: **https://fish.audio**
2. Create an account or sign in
3. Navigate to **API Keys** section
4. Click **Create API Key**
5. Copy the full key (usually starts with `key_` or similar)

### Step 2: Update `.env` File

Edit `c:\Users\varda\OneDrive\Documents\Desktop\TuringEdge RAG\.env`:

```
FISH_AUDIO_API_KEY=sk_paste_your_actual_key_here
FISH_AUDIO_VOICE_ID=default
```

**Replace** `sk_paste_your_actual_key_here` with your real API key from Fish Audio.

### Step 3: Verify Configuration

```bash
python test_fish_audio.py
```

You should see:
```
✅ FISH_AUDIO_API_KEY looks valid
✅ Fish Audio is ready!
🎉 All tests passed!
```

---

## 💻 Using Fish Audio in Your Code

### In `app_voice.py`

The VoiceAgent automatically uses Fish Audio when available:

```python
from app.voice_agent import VoiceAgent

agent = VoiceAgent()

# This will automatically use Fish Audio if configured, 
# otherwise falls back to pyttsx3
audio_bytes = agent.text_to_speech("Hello, this is TuringEdge calling!")

# Or force pyttsx3 fallback:
audio_bytes = agent.text_to_speech("Hello!", use_fish_audio=False)

# Save to file:
agent.text_to_speech("Hello!", output_file="call.wav")
```

### Integration with Phone Calls

```python
# Generate intro audio with Fish Audio TTS
intro_audio = agent.speak_product_call_intro(products=["DrMate", "MediMentor"])

# Generate follow-up audio with AI answer
followup_audio = agent.speak_phone_call_followup(
    transcribed_text="Tell me about your products",
    answer="We offer AI-powered healthcare solutions..."
)
```

---

## 🎯 Available Voice Options

Fish Audio typically offers these voice IDs:
- `default` - Standard voice
- `male_1`, `male_2`, etc. - Male voices
- `female_1`, `female_2`, etc. - Female voices
- Custom voice IDs if you've created them

Check your Fish Audio dashboard for exact options available on your account.

To change the voice, update `.env`:
```
FISH_AUDIO_VOICE_ID=female_1
```

---

## ⚙️ Features

✅ **High-Quality Audio** - Professional TTS output  
✅ **Automatic Fallback** - Uses pyttsx3 if Fish Audio unavailable  
✅ **Easy Integration** - Just configure API key and it works  
✅ **Custom Voices** - Support for multiple voice options  
✅ **Error Handling** - Graceful degradation if API fails  

---

## 🔧 Troubleshooting

### "Fish Audio is not enabled"
- Make sure `FISH_AUDIO_API_KEY` is set in `.env`
- Make sure it's not the placeholder text
- Run: `python test_fish_audio.py`

### "API error 401"
- Your API key is invalid or expired
- Get a new key from https://fish.audio/dashboard
- Update `.env` with the new key

### "Connection timeout"
- Check your internet connection
- Fish Audio API might be temporarily down
- The app will fallback to pyttsx3 automatically

### Using Fallback TTS
If Fish Audio doesn't work, pyttsx3 is used automatically - so your app keeps working!

---

## 📝 Example: Complete Voice Call

```python
from app.voice_agent import VoiceAgent
from rag import answer_question

agent = VoiceAgent()

# 1. Generate intro call
intro_audio = agent.speak_product_call_intro()
# Returns high-quality audio bytes using Fish Audio

# 2. Get user question (from Whisper STT)
user_question = agent.speech_to_text(audio_bytes)
# "Tell me about your healthcare products"

# 3. Get AI answer
answer = answer_question(user_question)
# "We offer MediMentor, a healthcare AI platform..."

# 4. Generate spoken response with Fish Audio
response_audio = agent.speak_phone_call_followup(
    transcribed_text=user_question,
    answer=answer
)
# Returns high-quality spoken response

# 5. Play the audio to caller
play_audio(response_audio)
```

---

## 🎬 Next Steps

1. ✅ Add your Fish Audio API key to `.env`
2. ✅ Run `python test_fish_audio.py` to verify
3. ✅ Update your `app_voice.py` to use Fish Audio
4. ✅ Test with `streamlit run app_voice.py`

Your voice agent now has production-grade text-to-speech! 🎉
