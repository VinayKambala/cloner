# Telugu TTS Voice Cloning Pipeline with Enhanced Emotion & Prosody

Full production-ready pipeline with advanced audio preprocessing, text normalization, post-processing, **emotion detection**, and **prosody transfer** for high-quality, emotionally expressive voice cloning.

## 🎭 NEW: Enhanced Emotional TTS Features

### 🚀 3-Layer Enhancement Pipeline

**Layer 1 — Emotion Detection (before TTS)**
- Detects emotion from reference audio using SpeechBrain
- Supports: happy, sad, angry, fearful, neutral, disgust, surprise
- Provides confidence scores for detected emotions

**Layer 2 — Prosody Extraction (copy the "feel")**
- Extracts pitch, speaking rate, and energy from reference audio
- Uses Parselmouth for detailed prosodic analysis
- Captures the emotional "feel" of the original speaker

**Layer 3 — Prosody Transfer to Output**
- Applies emotional prosody to generated voice using PyWorld
- Modifies pitch, speed, and energy based on detected emotion
- Creates emotionally expressive synthetic speech

### 🎯 Emotion → Prosody Mapping

| Emotion  | Pitch | Speed | Energy |
|----------|-------|-------|--------|
| Happy    | +15%  | +10%  | High   |
| Sad      | -20%  | -15%  | Low    |
| Angry    | +25%  | +5%   | Very High |
| Fearful  | +10%  | +20%  | Medium |
| Neutral  | 0%    | 0%    | Normal |

### 🎤 Improved Transcription
- Uses Whisper large-v3 for better accuracy
- Supports Hindi, Telugu, Tamil, Bengali, English
- Replaces IndicF5's internal ASR for better results

## 🎯 Pipeline Features

### 1. Audio Preprocessing
- **Noise reduction** - Removes background noise from reference audio
- **Normalization** - Consistent volume levels (-20dB target)
- **Resampling** - Standardizes to 24kHz
- **Silence trimming** - Removes dead air from start/end
- **Clipping detection** - Validates audio quality

### 2. Quality Validation
- Minimum duration: 2 seconds
- Maximum duration: 30 seconds
- Clipping check: <1% of samples
- RMS level check: >0.01

### 3. Text Normalization
- **Number expansion** - "123" → "ఒక వంద ఇరవై మూడు"
- **Punctuation normalization** - Consistent spacing and formatting
- **Whitespace cleanup** - Removes extra spaces
- **Sentence ending** - Ensures proper punctuation

### 4. Multi-Reference Support
- Upload multiple reference audios for better speaker representation
- Averages embeddings across references (future enhancement)

### 5. Post-Processing
- **Denoising** - Cleans up generated audio
- **Dynamic compression** - Smooths volume variations (3:1 ratio, -20dB threshold)
- **Soft limiting** - Prevents clipping (0.95 threshold)
- **Crossfade merging** - 50ms crossfade between chunks for seamless transitions
- **Fade in/out** - 10ms fades to prevent clicks
- **Final normalization** - -16dB target level

## 📦 Installation

### Quick Setup (Enhanced Features)
```bash
# Run the enhanced setup script
python setup_enhanced_tts.py

# Test installation
python test_enhanced_tts.py
```

### Manual Installation

#### Server (GCP)
```bash
# SSH into GCP instance
gcloud compute ssh coqui-xtts-server --zone=us-east1-c

# Navigate to server directory
cd /path/to/telugu-tts-pipeline/server

# Install dependencies (including enhanced features)
pip install -r requirements.txt

# Start server
python api_server.py

# Run in background (survives logout)
nohup python api_server.py > server.log 2>&1 &

# Or use screen
screen -S tts
python api_server.py
# Press Ctrl+A then D to detach
# Reattach: screen -r tts
```

#### Client (Local)
```bash
cd telugu-tts-pipeline/client

# Install dependencies
pip install flask requests soundfile scipy numpy noisereduce

# Configure server URL in .env file
# Edit client/.env and set TTS_SERVER=http://YOUR_GCP_IP:8081

# Start UI
python tts_ui.py
```

Open http://localhost:5000

## 🚀 Usage

### Enhanced Emotional TTS
1. Upload reference audio (.wav, 2-30 seconds)
2. Enter reference text (what the speaker says in the audio)
3. **Enable "Emotion & Prosody Enhancement"** (new!)
4. Select language for improved transcription
5. Enter text to synthesize
6. Click "Generate & Play"

The system will:
- 🎭 Detect emotion from your reference audio
- 🎵 Extract prosodic features (pitch, rhythm, energy)
- 🎨 Apply emotional prosody to the generated voice
- 🎯 Use improved Whisper transcription if needed

### Basic Usage (Standard Mode)
1. Upload reference audio (.wav, 2-30 seconds)
2. Enter reference text (what the speaker says in the audio)
3. Uncheck "Emotion & Prosody Enhancement" for faster processing
4. Enter text to synthesize
5. Click "Generate & Play"

### Multi-Reference (Better Quality)
Send multiple reference audios via API:
```python
import requests, base64

with open("ref1.wav", "rb") as f:
    ref1 = base64.b64encode(f.read()).decode()

with open("ref2.wav", "rb") as f:
    ref2 = base64.b64encode(f.read()).decode()

response = requests.post("http://YOUR_IP:8081/v1/tts", json={
    "text": "హాయ్, ఎలా ఉన్నావు?",
    "reference_audio": ref1,
    "reference_text": "నమస్కారం నా పేరు రవి.",
    "reference_audios": [ref2],
    "reference_texts": ["నేను హైదరాబాద్ నుండి వచ్చాను."]
})

audio_bytes = base64.b64decode(response.json()["audio"])
with open("output.wav", "wb") as f:
    f.write(audio_bytes)
```

## 🎛️ Configuration

### Environment Variables (client/.env)
```bash
TTS_SERVER=http://34.138.91.233:8081  # Your GCP server IP
FLASK_PORT=5000
FLASK_DEBUG=false
MAX_CHARS=200
```

### Tuning Parameters

**api_server.py**
- `MAX_CHARS = 250` - Max text length per chunk
- `target_sr = 24000` - Target sample rate
- `prop_decrease = 0.8` - Noise reduction strength (0.0-1.0)
- `target_level = -20` - Preprocessing normalization level (dB)

**audio_postprocessing.py**
- `threshold = -20` - Compression threshold (dB)
- `ratio = 3.0` - Compression ratio
- `crossfade_ms = 50` - Crossfade duration between chunks
- `fade_ms = 10` - Fade in/out duration
- `target_level = -16` - Final normalization level (dB)

**tts_ui.py**
- `max_chars = 200` - Chunk size for long texts

## 📊 Quality Improvements

### Enhanced Pipeline vs Basic:
- ✅ **🎭 Emotion-aware synthesis** - Detects and applies emotional prosody
- ✅ **🎵 Prosodic expressiveness** - Natural pitch, rhythm, and energy variations  
- ✅ **🎯 Improved transcription** - Whisper large-v3 for better accuracy
- ✅ 40-60% noise reduction in reference audio
- ✅ Consistent volume levels across all outputs
- ✅ No clicks/pops between chunks (crossfade)
- ✅ Better handling of numbers and punctuation
- ✅ Automatic quality validation
- ✅ Smoother dynamic range (compression)

### Performance Modes:
- **Enhanced Mode**: Full emotion detection + prosody transfer (~3-5x slower, much more expressive)
- **Standard Mode**: Original pipeline (faster, good quality but less expressive)

## 🔧 Troubleshooting

### Enhanced Features Issues

**"Enhanced features not available"**
- Run: `python setup_enhanced_tts.py`
- Check: `python test_enhanced_tts.py`
- Install missing dependencies manually

**"Emotion detection failed"**
- SpeechBrain model downloading (first use ~500MB)
- Check internet connection for model download
- Fallback: Uses neutral emotion automatically

**"Prosody transfer failed"**
- PyWorld installation issue (requires build tools)
- Linux: `sudo apt-get install build-essential`
- macOS: `xcode-select --install`
- Windows: Install Visual Studio Build Tools

**"Whisper transcription slow"**
- First run downloads large-v3 model (~1.5GB)
- Subsequent runs are much faster
- Disable enhanced mode for speed if not needed

### Standard Issues

**"Reference audio too short"**
- Use at least 2 seconds of clean speech

**"Audio has clipping"**
- Re-record reference audio at lower volume

**"Audio too quiet"**
- Increase recording volume or use a better microphone

**Robotic/distorted output**
- Reduce noise reduction strength (`prop_decrease = 0.6`)
- Check reference audio quality
- Try different reference audio
- Disable enhanced processing if issues persist

## 📝 File Structure

```
telugu-tts-pipeline/
├── server/
│   ├── api_server.py              # FastAPI server with enhanced pipeline
│   ├── audio_preprocessing.py     # Preprocessing module
│   ├── text_normalizer.py         # Telugu text normalization
│   ├── audio_postprocessing.py    # Post-processing module
│   ├── emotion_prosody_processor.py # 🆕 Enhanced emotion & prosody processing
│   └── requirements.txt           # Server dependencies (enhanced)
├── client/
│   ├── tts_ui.py                  # Flask web UI with enhanced controls
│   ├── audio_postprocessing.py    # Client-side post-processing
│   ├── static/
│   │   └── style.css              # UI styles (enhanced)
│   ├── generated/                 # Generated audio outputs (gitignored)
│   └── history.json               # Generation history (gitignored)
├── demo-voices/                   # Sample reference audios (gitignored)
│   ├── karthik.wav
│   ├── manasa.wav
│   └── ...
├── setup_enhanced_tts.py          # 🆕 Enhanced setup script
├── test_enhanced_tts.py           # 🆕 Installation test script (auto-generated)
├── .env                           # Client configuration
├── .gitignore                     # Git ignore rules
└── README.md                      # This file
```

## 🎓 Technical Details

### Complete Enhanced Pipeline Architecture

#### **Phase 1: Input Processing & Analysis**
```
Reference Audio Upload → Base64 Decode → Audio Preprocessing → Validation
                                              ↓
Text Input → Telugu Text Normalization → Chunk Splitting (if needed)
                                              ↓
                        [Enhanced Mode Decision Point]
```

#### **Phase 2A: Enhanced Mode Processing**
```
Reference Audio → Emotion Detection (SpeechBrain) → Detected Emotion + Confidence
                       ↓
Reference Audio → Prosody Extraction (Parselmouth) → Pitch/Rate/Energy Features
                       ↓
Generated Audio ← IndicF5 TTS Inference ← Original Reference + Text
                       ↓
Enhanced Audio ← Prosody Transfer (PyWorld) ← Apply Emotion Mapping
                       ↓
Final Audio ← Light Post-Processing ← Fade In/Out
```

#### **Phase 2B: Standard Mode Processing**
```
Reference Audio + Text → IndicF5 TTS Inference → Generated Audio
                                ↓
Final Audio ← Full Post-Processing ← Denoise + Compress + Limit + Fade
```

### Detailed Processing Steps

#### **Input Preprocessing (Both Modes)**
1. **Audio Preprocessing** (`AudioPreprocessor`)
   - Convert to mono
   - Resample to 24kHz
   - Trim silence from start/end
   - Noise reduction (spectral subtraction)
   - Normalize to -20dB target level
2. **Audio Validation**
   - Duration check: 2-30 seconds
   - Clipping detection: <1% samples
   - RMS level validation: >0.01
3. **Text Normalization** (`TeluguTextNormalizer`)
   - Number expansion: "123" → "ఒక వంద ఇరవై మూడు"
   - Punctuation normalization
   - Whitespace cleanup
   - Sentence ending validation

#### **Enhanced Mode: 3-Layer Processing**

**Layer 1: Emotion Detection**
```python
emotion, confidence = speechbrain_classifier.classify_file(reference_audio)
# Returns: 'happy'/'sad'/'angry'/'fearful'/'neutral'/'disgust'/'surprise'
```

**Layer 2: Prosody Extraction**
```python
sound = parselmouth.Sound(reference_audio)
pitch = sound.to_pitch()  # F0 contour
energy = sound.get_rms()  # Energy level
speaking_rate = estimate_syllable_rate(sound)  # Speech tempo
```

**Layer 3: Prosody Transfer (Post-IndicF5)**
```python
f0, sp, ap = pyworld.wav2world(generated_audio)  # Decompose
f0_modified = f0 * emotion_pitch_multiplier[detected_emotion]  # Scale pitch
sp_modified = sp * emotion_energy_multiplier[detected_emotion]  # Adjust energy
enhanced_audio = pyworld.synthesize(f0_modified, sp_modified, ap)  # Resynthesize
```

#### **Core TTS Generation (Both Modes)**
```python
result = infer_process(
    ref_audio=reference_audio_path,
    ref_text=normalized_reference_text,
    gen_text=normalized_target_text,
    model_obj=f5_model,
    vocoder=vocoder
)
```

### Enhanced Features Architecture

| Component | Technology | Purpose | Output |
|-----------|------------|---------|---------|
| **Emotion Detection** | SpeechBrain Wav2Vec2-IEMOCAP | Classify emotional state | Emotion label + confidence |
| **Prosody Analysis** | Parselmouth (Praat) | Extract prosodic features | F0, energy, speaking rate |
| **Prosody Transfer** | PyWorld Vocoder | Apply emotional modifications | Enhanced audio with emotion |
| **Improved ASR** | Whisper large-v3 | Better transcription accuracy | Corrected reference text |

### Emotion → Prosody Mapping Table

| Emotion | Pitch Multiplier | Speed Multiplier | Energy Multiplier | Characteristics |
|---------|------------------|------------------|-------------------|-----------------|
| **Happy** | 1.15 (+15%) | 1.10 (+10%) | 1.2 (High) | Brighter, faster, energetic |
| **Sad** | 0.80 (-20%) | 0.85 (-15%) | 0.7 (Low) | Lower, slower, subdued |
| **Angry** | 1.25 (+25%) | 1.05 (+5%) | 1.5 (Very High) | Higher pitch, intense |
| **Fearful** | 1.10 (+10%) | 1.20 (+20%) | 1.0 (Medium) | Slightly higher, faster |
| **Neutral** | 1.00 (0%) | 1.00 (0%) | 1.0 (Normal) | No modification |
| **Disgust** | 0.95 (-5%) | 0.90 (-10%) | 0.8 (Low) | Slightly lower, slower |
| **Surprise** | 1.20 (+20%) | 1.15 (+15%) | 1.1 (High) | Higher pitch, faster |

### Processing Performance

| Mode | Speed | Quality | Use Case |
|------|-------|---------|----------|
| **Enhanced** | 3-5x slower | High expressiveness | Emotional content, character voices |
| **Standard** | Baseline | Good quality | General TTS, speed priority |

### Chunk Processing & Merging
```
Long Text → Split into chunks (450 chars max) → Process each chunk → Merge with crossfade

Chunk 1 ----]
            [50ms crossfade overlap]
            [---- Chunk 2 ----]
                            [50ms crossfade overlap]
                            [---- Chunk 3 ----]
                                            [10ms fade out]
```

### Memory & Storage Requirements

| Component | RAM Usage | Storage | First Run Download |
|-----------|-----------|---------|-------------------|
| **IndicF5 Base** | ~4GB GPU | ~2GB | Included |
| **SpeechBrain Emotion** | ~1GB GPU | ~500MB | Auto-download |
| **Whisper Large-v3** | ~2GB GPU | ~1.5GB | Auto-download |
| **PyWorld Processing** | ~200MB CPU | ~50MB | pip install |
| **Total Enhanced** | ~7GB GPU + 200MB CPU | ~4GB | ~2GB download |

## 🔌 GCP Instance Management & Deployment

### Enhanced TTS Deployment

#### **Quick Deployment Script**
```bash
# Make deployment script executable
chmod +x deploy_to_gcp.sh

# Deploy enhanced features to GCP
./deploy_to_gcp.sh
```

#### **Manual Deployment Steps**

**1. Upload Enhanced Code**
```bash
# Upload enhanced server files
gcloud compute scp server/emotion_prosody_processor.py karthikeyakumar_nallam@coqui-xtts-server:/home/karthikeyakumar_nallam/telugu-tts-pipeline/server/ --zone=us-east1-c

gcloud compute scp server/api_server.py karthikeyakumar_nallam@coqui-xtts-server:/home/karthikeyakumar_nallam/telugu-tts-pipeline/server/ --zone=us-east1-c

gcloud compute scp setup_enhanced_tts.py karthikeyakumar_nallam@coqui-xtts-server:/home/karthikeyakumar_nallam/telugu-tts-pipeline/ --zone=us-east1-c

# Or upload entire enhanced codebase
gcloud compute scp --recurse . karthikeyakumar_nallam@coqui-xtts-server:/home/karthikeyakumar_nallam/telugu-tts-pipeline/ --zone=us-east1-c
```

**2. Install Enhanced Dependencies**
```bash
# SSH into GCP instance
gcloud compute ssh coqui-xtts-server --zone=us-east1-c

# Navigate to project directory
cd /home/karthikeyakumar_nallam/telugu-tts-pipeline

# Stop existing server
pkill -f api_server.py

# Install enhanced dependencies
python setup_enhanced_tts.py

# Test installation
python test_enhanced_tts.py
```

**3. Start Enhanced Server**
```bash
cd server

# Start server (background mode)
nohup python api_server.py > server.log 2>&1 &

# Or use screen (recommended for debugging)
screen -S enhanced-tts
python api_server.py
# Press Ctrl+A then D to detach
# Reattach: screen -r enhanced-tts
```

### Instance Control

**Stop instance:**
```bash
gcloud compute instances stop coqui-xtts-server --zone=us-east1-c
```

**Start instance:**
```bash
gcloud compute instances start coqui-xtts-server --zone=us-east1-c
```

**Check status:**
```bash
gcloud compute instances describe coqui-xtts-server --zone=us-east1-c --format="get(status)"
```

### SSH & Server Management

**SSH into instance:**
```bash
gcloud compute ssh coqui-xtts-server --zone=us-east1-c
```

**Start TTS server (after SSH):**
```bash
# Navigate to server directory
cd /path/to/telugu-tts-pipeline/server

# Start server
python api_server.py
```

**Run server in background:**
```bash
# Using nohup (survives logout)
nohup python api_server.py > server.log 2>&1 &

# Or using screen
screen -S tts
python api_server.py
# Press Ctrl+A then D to detach
# Reattach: screen -r tts
```

**Stop running server:**
```bash
pkill -f api_server.py
```

**Check enhanced server status:**
```bash
# Check if enhanced server is running
ps aux | grep api_server.py
netstat -tlnp | grep 8081

# Check enhanced features availability
curl http://localhost:8081/v1/enhanced_status

# View server logs
tail -f server/server.log

# Check GPU memory usage (enhanced features use more GPU)
nvidia-smi
```

### File Transfer (SCP)

**Upload file to server:**
```bash
gcloud compute scp karthik.wav karthikeyakumar_nallam@coqui-xtts-server:/home/karthikeyakumar_nallam/ --zone=us-east1-c
```

**Download file from server:**
```bash
gcloud compute scp karthikeyakumar_nallam@coqui-xtts-server:~/cloned.wav . --zone=us-east1-c
```

**Upload entire folder:**
```bash
gcloud compute scp --recurse demo-voices/ karthikeyakumar_nallam@coqui-xtts-server:/home/karthikeyakumar_nallam/ --zone=us-east1-c
```

### View Logs

**System logs (from local machine):**
```bash
gcloud compute instances get-serial-port-output coqui-xtts-server --zone=us-east1-c
```

**Server logs (after SSH):**
```bash
tail -f server.log
# or if using nohup
tail -f nohup.out
```

## 🚨 Production Notes

### Enhanced Features Considerations
- **GPU Memory**: Enhanced mode requires ~7GB GPU memory (vs ~4GB standard)
- **Processing Speed**: Enhanced mode is 3-5x slower than standard mode
- **Model Downloads**: First run downloads ~2GB of AI models (SpeechBrain + Whisper)
- **Disk Space**: Ensure at least 10GB free space for models and processing
- **Internet Required**: Initial model downloads need internet connectivity

### General Production Settings
- Set `FLASK_DEBUG=false` in client/.env for production
- Use HTTPS if exposing publicly
- Consider rate limiting for API endpoints
- Monitor GPU memory usage with `nvidia-smi`
- Add authentication for production deployments
- External IP may change on restart unless reserved as static IP

### Performance Optimization
- Use **Standard Mode** for high-throughput scenarios
- Use **Enhanced Mode** for quality-critical applications
- Consider caching frequently used voices with `/v1/voice/save`
- Monitor server logs for performance bottlenecks
