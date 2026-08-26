# Automatic Continuous Recording Implementation

## Overview
The voice agent now supports fully automatic recording that starts immediately after the AI finishes speaking, with no manual interaction required. The system operates in a continuous flow where:

1. **AI Speaks** → Recording is disabled to avoid capturing AI audio
2. **AI Finishes** → Recording is automatically re-enabled
3. **User Speaks** → Audio is automatically captured and transcribed
4. **Loop Repeats** → AI responds automatically and the cycle continues

---

## Key Changes Made

### 1. **ContinuousAudioProcessor Enhancement** (`app/continuous_audio.py`)

Added recording state management with thread-safe control:

#### New Attributes:
- `_recording_enabled`: Boolean flag to control whether the processor captures audio

#### New Methods:

```python
def enable_recording(self):
    """Enable automatic recording of user voice."""
    # Enables audio capture and resets internal state
    
def disable_recording(self):
    """Disable recording (e.g., while AI is speaking)."""
    # Disables audio capture and clears buffer
    
def is_recording_enabled(self):
    """Check if recording is currently enabled."""
    # Returns boolean status
    
def reset_recording_state(self):
    """Reset the recording state for a new utterance."""
    # Clears speech frames and state variables
```

#### Modified recv() Method:
- Now checks `self._recording_enabled` before processing audio
- Only VAD (voice activity detection) occurs when recording is enabled
- Prevents audio capture during AI speaking phase

---

### 2. **Voice Application Flow** (`app_voice.py`)

#### Enhanced `process_call_utterance()` Function:

```python
def process_call_utterance(voice_agent, audio_bytes, webrtc_ctx=None):
```

**Recording Control Flow:**
1. **If transcription fails**: Re-enable recording immediately
2. **Before AI response**: Disable recording (`webrtc_ctx.audio_processor.disable_recording()`)
3. **After audio playback**: Re-enable recording (`webrtc_ctx.audio_processor.enable_recording()`)

This ensures clean transitions between user and AI speaking turns.

#### Session State Initialization:
- Added `recording_initialized` flag to track recording setup state
- Prevents duplicate initialization on page reruns

#### Recording Status Display:
- **Live visual feedback** in the call interface:
  - 🔴 **RECORDING** - Listening for your voice... (when recording enabled)
  - ⏸️ AI is speaking... (when recording disabled)

#### Improved Fragment Loop:
- Changed refresh rate from 0.5s to 0.3s for faster responsiveness
- Real-time status updates showing recording state
- Passes `webrtc_ctx` to `process_call_utterance()` for recording control

---

## How It Works

### Call Lifecycle:

1. **Start Call**
   - AI generates greeting/intro message
   - Audio plays via Sarvam TTS
   - Recording is automatically enabled

2. **Listening Phase**
   - Microphone actively listens for user speech
   - Status shows: 🔴 **RECORDING** - Listening for your voice...
   - Voice Activity Detection (VAD) detects speech/silence

3. **User Speaking**
   - Audio frames are captured and buffered
   - When silence is detected (silence_limit = 24 frames), utterance is ready
   - Recording is triggered to `consume_call_audio()` fragment

4. **Processing Utterance**
   - Recording is disabled (⏸️ AI is speaking...)
   - Speech-to-text (Whisper) transcription occurs
   - RAG answer generation runs
   - Sarvam TTS converts response to audio

5. **AI Response**
   - Audio is played to user
   - Recording is automatically re-enabled
   - **Cycle repeats**

6. **Call Ends**
   - When user says goodbye phrases: "goodbye", "bye", "thank you", etc.
   - Call state resets
   - Recording disabled

---

## Configuration

### Recording Parameters (in `ContinuousAudioProcessor`):

```python
_speech_threshold = 450          # RMS level to detect speech
_silence_limit = 24              # Frames of silence before utterance is ready
_minimum_frames = 8              # Minimum frames required for utterance
_sample_rate = 16_000            # Audio sample rate (16 kHz)
```

**Fine-tuning Tips:**
- **Increase `_speech_threshold`** if background noise causes false triggers
- **Decrease `_speech_threshold`** if quiet speech is missed
- **Increase `_silence_limit`** for longer pauses between words
- **Decrease `_silence_limit`** for snappier response

---

## User Experience Improvements

### Before:
- ❌ Manual clicking required to start recording
- ❌ Unclear when recording is active
- ❌ Gaps between AI speaking and recording starting
- ❌ Manual trigger needed for each interaction

### After:
- ✅ Fully automatic recording with no clicks
- ✅ Clear visual status (🔴 RECORDING / ⏸️ AI speaking)
- ✅ Instant recording after AI finishes
- ✅ Seamless continuous flow
- ✅ True hands-free operation

---

## Technical Details

### Thread Safety:
- All recording state changes use `threading.Lock()` for thread-safe access
- Critical sections protected to prevent race conditions

### State Transitions:

```
Initial State: RECORDING ENABLED
        ↓
User speaks → Captured by VAD
        ↓
Silence detected → Utterance ready
        ↓
process_call_utterance() called
        ↓
RECORDING DISABLED (AI is speaking)
        ↓
Transcription & Answer generation
        ↓
Sarvam TTS audio generation
        ↓
play_audio_auto() plays response
        ↓
RECORDING ENABLED (ready for next user input)
        ↓
Back to Initial State
```

---

## Troubleshooting

### Issue: Recording not starting automatically
**Solution:** Ensure `enable_recording()` is called after AI finishes speaking. Check that `webrtc_ctx.audio_processor` is available.

### Issue: AI audio captured in user recording
**Solution:** Verify `disable_recording()` is called before AI starts speaking. The timing should be before Sarvam TTS generation.

### Issue: User speech not detected
**Solution:** Adjust `_speech_threshold` parameter. Current value (450) works for most environments. Try lowering to 350 for quiet speech.

### Issue: Recording triggers on background noise
**Solution:** Increase `_speech_threshold` to filter out noise. Also increase `_silence_limit` for cleaner utterance boundaries.

---

## Testing the Implementation

To verify automatic recording works:

1. Start the Streamlit app: `streamlit run app_voice.py`
2. Enable voice in sidebar settings
3. Click "▶️ Start Automated Conversation"
4. Wait for AI greeting to complete
5. **Observe the status indicator:**
   - Should show 🔴 **RECORDING** after greeting
   - Should show ⏸️ **AI is speaking** after you speak
6. Speak naturally without clicking any buttons
7. Verify the conversation continues automatically

---

## Future Enhancements

Potential improvements for future iterations:

1. **Adaptive noise filtering** - Dynamically adjust threshold based on environment
2. **Speaker diarization** - Better distinguish user vs background sounds
3. **Real-time transcription feedback** - Show partial transcription as user speaks
4. **Call quality metrics** - Display signal strength, clarity indicators
5. **Custom wake words** - Trigger recording on specific phrases
6. **Interrupt handling** - Allow user to interrupt AI while speaking

