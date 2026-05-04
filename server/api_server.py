from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
import base64
import tempfile
import os
import numpy as np
import soundfile as sf
import uvicorn
import traceback
import torch
from transformers import AutoModel
from f5_tts.infer.utils_infer import infer_process
from audio_preprocessing import AudioPreprocessor
from text_normalizer import TeluguTextNormalizer
from audio_postprocessing import AudioPostProcessor
from emotion_prosody_processor import EmotionProsodyProcessor

app = FastAPI(title="IndicF5 TTS API")

# -----------------------------
# 🔥 DEVICE
# -----------------------------
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
print("Using device:", device)

# -----------------------------
# 🔥 LOAD MODEL
# -----------------------------
print("Loading IndicF5 model...")
model = AutoModel.from_pretrained(
    "ai4bharat/IndicF5",
    trust_remote_code=True
)

f5_model = model.ema_model.to(device)
vocoder = model.vocoder.to(device)

f5_model.eval()
vocoder.eval()

print("Model ready!")

# -----------------------------
# 🎨 PIPELINE COMPONENTS
# -----------------------------
audio_preprocessor = AudioPreprocessor(target_sr=24000)
text_normalizer = TeluguTextNormalizer()
audio_postprocessor = AudioPostProcessor(sr=24000)
emotion_prosody_processor = EmotionProsodyProcessor(sample_rate=24000)

# Voice storage
VOICES_DIR = "saved_voices"
os.makedirs(VOICES_DIR, exist_ok=True)
voice_cache = {}  # In-memory cache: {voice_id: (ref_path, ref_text)}

# -----------------------------
# 📦 SCHEMA
# -----------------------------
MAX_CHARS = 500  # Increased from 250 to reduce chunking

class TTSRequest(BaseModel):
    text: str
    reference_audio: str = None  # base64 encoded (optional if voice_id provided)
    reference_text: str = None
    voice_id: str = None  # Use saved voice instead of reference_audio
    reference_audios: list[str] = []  # Multiple references for better cloning
    reference_texts: list[str] = []
    enable_emotion_prosody: bool = True  # Enable enhanced emotion/prosody processing
    language: str = "hi"  # Language for Whisper transcription (hi/ta/te/bn)

class SaveVoiceRequest(BaseModel):
    voice_id: str
    reference_audio: str  # base64 encoded
    reference_text: str

class SaveVoiceResponse(BaseModel):
    voice_id: str
    message: str

class TTSResponse(BaseModel):
    audio: str
    sample_rate: int
    emotion_info: dict = None  # Enhanced: emotion detection results
    prosody_info: dict = None  # Enhanced: prosody analysis results

# -----------------------------
# 💾 SAVE VOICE
# -----------------------------
@app.post("/v1/voice/save", response_model=SaveVoiceResponse)
async def save_voice(request: SaveVoiceRequest):
    try:
        audio_bytes = base64.b64decode(request.reference_audio)
        audio, sr = audio_preprocessor.preprocess(audio_bytes)
        audio_preprocessor.validate(audio, sr)
        
        # Save audio to disk
        voice_path = os.path.join(VOICES_DIR, f"{request.voice_id}.wav")
        sf.write(voice_path, audio, sr)
        
        # Save reference text metadata
        meta_path = os.path.join(VOICES_DIR, f"{request.voice_id}.txt")
        with open(meta_path, "w") as f:
            f.write(text_normalizer.normalize(request.reference_text))
        
        # Cache in memory
        voice_cache[request.voice_id] = (
            voice_path,
            text_normalizer.normalize(request.reference_text)
        )
        
        return {
            "voice_id": request.voice_id,
            "message": f"Voice saved successfully as {request.voice_id}"
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

# -----------------------------
# 📋 LIST VOICES
# -----------------------------
@app.get("/v1/voice/list")
async def list_voices():
    voices = [f.replace(".wav", "") for f in os.listdir(VOICES_DIR) if f.endswith(".wav")]
    return {"voices": voices}

# -----------------------------
# 🎤 ENDPOINT
# -----------------------------
@app.post("/v1/tts", response_model=TTSResponse)
async def tts(request: TTSRequest):
    ref_paths = []
    out_path = None

    try:
        normalized_text = text_normalizer.normalize(request.text)
        
        if len(normalized_text) > MAX_CHARS:
            raise HTTPException(status_code=400, detail=f"Text too long ({len(normalized_text)} chars). Max is {MAX_CHARS}. Split into chunks.")
        
        # Use saved voice or process new reference audio
        if request.voice_id:
            if request.voice_id in voice_cache:
                ref_path, ref_text = voice_cache[request.voice_id]
            else:
                # Load from disk
                voice_path = os.path.join(VOICES_DIR, f"{request.voice_id}.wav")
                if not os.path.exists(voice_path):
                    raise HTTPException(status_code=404, detail=f"Voice '{request.voice_id}' not found")
                
                # Load reference text from metadata file
                meta_path = os.path.join(VOICES_DIR, f"{request.voice_id}.txt")
                if os.path.exists(meta_path):
                    with open(meta_path, "r") as f:
                        ref_text = f.read().strip()
                else:
                    raise HTTPException(status_code=404, detail=f"Reference text for '{request.voice_id}' not found")
                
                voice_cache[request.voice_id] = (voice_path, ref_text)
                ref_path = voice_path
        else:
            if not request.reference_audio or not request.reference_text:
                raise HTTPException(status_code=400, detail="Either voice_id or (reference_audio + reference_text) required")
            
            # Process reference audio
            audio_bytes = base64.b64decode(request.reference_audio)
            audio, sr = audio_preprocessor.preprocess(audio_bytes)
            audio_preprocessor.validate(audio, sr)
            
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
                sf.write(f.name, audio, sr)
                ref_paths.append(f.name)
                ref_path = f.name
                ref_text = text_normalizer.normalize(request.reference_text)
        
        # Inference
        with torch.inference_mode():
            result = infer_process(
                ref_audio=ref_path,
                ref_text=ref_text,
                gen_text=normalized_text,
                model_obj=f5_model,
                vocoder=vocoder,
            )

        if isinstance(result, tuple):
            audio = result[0]
            sr = result[1]
        else:
            raise ValueError("Unexpected infer output")

        if isinstance(audio, torch.Tensor):
            audio = audio.cpu().numpy()
        
        # 🎭 ENHANCED PROCESSING: Emotion Detection & Prosody Transfer
        emotion_info = {}
        prosody_info = {}
        
        if request.enable_emotion_prosody:
            try:
                print("🎨 Applying enhanced emotion & prosody processing...")
                enhanced_result = emotion_prosody_processor.process_enhanced_tts(
                    reference_audio_path=ref_path,
                    generated_audio=audio,
                    language=request.language
                )
                
                # Use enhanced audio
                audio = enhanced_result['enhanced_audio']
                
                # Store metadata for response
                emotion_info = {
                    'detected_emotion': enhanced_result['detected_emotion'],
                    'confidence': enhanced_result['emotion_confidence'],
                    'improved_transcript': enhanced_result['improved_transcript']
                }
                
                prosody_info = enhanced_result['prosody_features']
                
                print(f"✅ Enhanced processing complete - Emotion: {emotion_info['detected_emotion']}")
                
            except Exception as e:
                print(f"⚠️ Enhanced processing failed, using standard output: {e}")
                # Continue with standard processing if enhanced fails
        
        # Standard post-processing (lighter since we may have already enhanced)
        if not request.enable_emotion_prosody:
            audio = audio_postprocessor.process(audio)
        
        audio = audio_postprocessor.add_fade_in_out(audio)

        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
            sf.write(f.name, audio, samplerate=sr)
            out_path = f.name

        with open(out_path, "rb") as f:
            audio_b64 = base64.b64encode(f.read()).decode()

        return {
            "audio": audio_b64,
            "sample_rate": sr,
            "emotion_info": emotion_info if emotion_info else None,
            "prosody_info": prosody_info if prosody_info else None
        }

    except Exception as e:
        print("ERROR:", traceback.format_exc())
        raise HTTPException(status_code=500, detail=str(e))

    finally:
        for ref_path in ref_paths:
            if os.path.exists(ref_path):
                os.unlink(ref_path)
        if out_path and os.path.exists(out_path):
            os.unlink(out_path)

# -----------------------------
# 🔧 ENHANCED FEATURES MANAGEMENT
# -----------------------------
@app.post("/v1/install_enhanced_deps")
async def install_enhanced_dependencies():
    """Install dependencies for emotion detection and prosody processing"""
    try:
        from emotion_prosody_processor import install_dependencies
        install_dependencies()
        return {"message": "Enhanced dependencies installation initiated. Please restart the server."}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Installation failed: {str(e)}")

@app.get("/v1/enhanced_status")
async def get_enhanced_status():
    """Check availability of enhanced features"""
    try:
        from emotion_prosody_processor import (
            SPEECHBRAIN_AVAILABLE, PARSELMOUTH_AVAILABLE, 
            PYWORLD_AVAILABLE, WHISPER_AVAILABLE
        )
        
        return {
            "emotion_detection": SPEECHBRAIN_AVAILABLE,
            "prosody_extraction": PARSELMOUTH_AVAILABLE,
            "prosody_transfer": PYWORLD_AVAILABLE,
            "improved_asr": WHISPER_AVAILABLE,
            "all_features_available": all([
                SPEECHBRAIN_AVAILABLE, PARSELMOUTH_AVAILABLE, 
                PYWORLD_AVAILABLE, WHISPER_AVAILABLE
            ])
        }
    except Exception as e:
        return {
            "emotion_detection": False,
            "prosody_extraction": False,
            "prosody_transfer": False,
            "improved_asr": False,
            "all_features_available": False,
            "error": str(e)
        }

# -----------------------------
# ❤️ HEALTH
# -----------------------------
@app.get("/health")
async def health():
    return {"status": "ok"}

# -----------------------------
# 🚀 RUN
# -----------------------------
if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8081)
