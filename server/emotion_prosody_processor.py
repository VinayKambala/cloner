"""
Enhanced TTS Pipeline with Emotion Detection and Prosody Transfer
Implements the 3-layer approach for emotionally expressive voice cloning
"""

import numpy as np
import soundfile as sf
import tempfile
import os
import warnings
warnings.filterwarnings("ignore")

try:
    from speechbrain.inference.interfaces import foreign_class
    SPEECHBRAIN_AVAILABLE = True
except ImportError:
    SPEECHBRAIN_AVAILABLE = False
    print("⚠️ SpeechBrain not available. Install with: pip install speechbrain")

try:
    import parselmouth
    PARSELMOUTH_AVAILABLE = True
except ImportError:
    PARSELMOUTH_AVAILABLE = False
    print("⚠️ Parselmouth not available. Install with: pip install praat-parselmouth")

try:
    import pyworld as pw
    PYWORLD_AVAILABLE = True
except ImportError:
    PYWORLD_AVAILABLE = False
    print("⚠️ PyWorld not available. Install with: pip install pyworld")

try:
    import whisper
    WHISPER_AVAILABLE = True
except ImportError:
    WHISPER_AVAILABLE = False
    print("⚠️ Whisper not available. Install with: pip install openai-whisper")


class EmotionProsodyProcessor:
    """
    Enhanced TTS processor with emotion detection and prosody transfer
    """
    
    def __init__(self, sample_rate=24000):
        self.sr = sample_rate
        self.emotion_classifier = None
        self.whisper_model = None
        
        # Emotion → Prosody Mapping Table
        self.emotion_mappings = {
            'happy': {'pitch_mult': 1.15, 'speed_mult': 1.10, 'energy_mult': 1.2},
            'sad': {'pitch_mult': 0.80, 'speed_mult': 0.85, 'energy_mult': 0.7},
            'angry': {'pitch_mult': 1.25, 'speed_mult': 1.05, 'energy_mult': 1.5},
            'fearful': {'pitch_mult': 1.10, 'speed_mult': 1.20, 'energy_mult': 1.0},
            'neutral': {'pitch_mult': 1.00, 'speed_mult': 1.00, 'energy_mult': 1.0},
            'disgust': {'pitch_mult': 0.95, 'speed_mult': 0.90, 'energy_mult': 0.8},
            'surprise': {'pitch_mult': 1.20, 'speed_mult': 1.15, 'energy_mult': 1.1}
        }
        
        self._initialize_models()
    
    def _initialize_models(self):
        """Initialize emotion detection and ASR models"""
        try:
            if SPEECHBRAIN_AVAILABLE:
                print("🔄 Loading emotion classifier...")
                self.emotion_classifier = foreign_class(
                    source="speechbrain/emotion-recognition-wav2vec2-IEMOCAP",
                    pymodule_file="custom_interface.py",
                    classname="CustomEncoderWav2Vec2Classifier"
                )
                print("✅ Emotion classifier loaded")
        except Exception as e:
            print(f"⚠️ Failed to load emotion classifier: {e}")
            self.emotion_classifier = None
        
        try:
            if WHISPER_AVAILABLE:
                print("🔄 Loading Whisper ASR model...")
                self.whisper_model = whisper.load_model("large-v3")
                print("✅ Whisper model loaded")
        except Exception as e:
            print(f"⚠️ Failed to load Whisper model: {e}")
            self.whisper_model = None
    
    def detect_emotion(self, audio_path):
        """
        Layer 1: Emotion Detection
        Returns detected emotion and confidence score
        """
        if not self.emotion_classifier:
            print("⚠️ Emotion classifier not available, defaulting to neutral")
            return 'neutral', 0.5
        
        try:
            emotion, score, _, _ = self.emotion_classifier.classify_file(audio_path)
            
            # Map IEMOCAP emotions to our standard set
            emotion_map = {
                'hap': 'happy',
                'sad': 'sad', 
                'ang': 'angry',
                'fea': 'fearful',
                'neu': 'neutral',
                'dis': 'disgust',
                'sur': 'surprise'
            }
            
            detected_emotion = emotion_map.get(emotion, 'neutral')
            confidence = float(score) if hasattr(score, '__float__') else 0.5
            
            print(f"🎭 Detected emotion: {detected_emotion} (confidence: {confidence:.2f})")
            return detected_emotion, confidence
            
        except Exception as e:
            print(f"⚠️ Emotion detection failed: {e}")
            return 'neutral', 0.5
    
    def extract_prosody(self, audio_path):
        """
        Layer 2: Prosody Extraction
        Extract pitch, speaking rate, and energy from reference audio
        """
        prosody_features = {
            'avg_pitch': 150.0,  # Default values
            'pitch_std': 20.0,
            'speaking_rate': 1.0,
            'energy': 0.1
        }
        
        if not PARSELMOUTH_AVAILABLE:
            print("⚠️ Parselmouth not available, using default prosody")
            return prosody_features
        
        try:
            sound = parselmouth.Sound(audio_path)
            
            # Extract pitch
            pitch = sound.to_pitch()
            pitch_values = pitch.selected_array['frequency']
            pitch_values = pitch_values[pitch_values > 0]  # Remove unvoiced frames
            
            if len(pitch_values) > 0:
                prosody_features['avg_pitch'] = float(np.nanmean(pitch_values))
                prosody_features['pitch_std'] = float(np.nanstd(pitch_values))
            
            # Extract energy (RMS)
            prosody_features['energy'] = float(sound.get_rms())
            
            # Estimate speaking rate (rough approximation)
            duration = sound.get_total_duration()
            # Simple syllable estimation based on energy peaks
            intensity = sound.to_intensity()
            intensity_values = intensity.values.T.flatten()
            peaks = len([i for i in range(1, len(intensity_values)-1) 
                        if intensity_values[i] > intensity_values[i-1] 
                        and intensity_values[i] > intensity_values[i+1]
                        and intensity_values[i] > np.mean(intensity_values)])
            
            prosody_features['speaking_rate'] = peaks / duration if duration > 0 else 1.0
            
            print(f"🎵 Extracted prosody: pitch={prosody_features['avg_pitch']:.1f}Hz, "
                  f"rate={prosody_features['speaking_rate']:.2f}, "
                  f"energy={prosody_features['energy']:.3f}")
            
        except Exception as e:
            print(f"⚠️ Prosody extraction failed: {e}")
        
        return prosody_features
    
    def apply_prosody_transfer(self, audio, detected_emotion, reference_prosody):
        """
        Layer 3: Prosody Transfer
        Apply emotional prosody modifications to the generated audio
        """
        if not PYWORLD_AVAILABLE:
            print("⚠️ PyWorld not available, skipping prosody transfer")
            return audio
        
        try:
            # Get emotion mapping
            emotion_params = self.emotion_mappings.get(detected_emotion, self.emotion_mappings['neutral'])
            
            # Convert to double precision for PyWorld
            audio_double = audio.astype(np.float64)
            
            # Decompose audio using WORLD vocoder
            f0, sp, ap = pw.wav2world(audio_double, self.sr)
            
            # Apply pitch modification
            pitch_mult = emotion_params['pitch_mult']
            f0_modified = f0 * pitch_mult
            
            # Apply energy modification (through spectral envelope)
            energy_mult = emotion_params['energy_mult']
            sp_modified = sp * energy_mult
            
            # Apply speed modification (through time stretching)
            speed_mult = emotion_params['speed_mult']
            if speed_mult != 1.0:
                # Simple time stretching by resampling f0 and sp
                new_length = int(len(f0) / speed_mult)
                if new_length > 0:
                    f0_modified = np.interp(
                        np.linspace(0, len(f0_modified)-1, new_length),
                        np.arange(len(f0_modified)),
                        f0_modified
                    )
                    sp_modified = np.array([
                        np.interp(
                            np.linspace(0, len(sp_modified)-1, new_length),
                            np.arange(len(sp_modified)),
                            sp_modified[:, i]
                        ) for i in range(sp_modified.shape[1])
                    ]).T
                    ap = np.array([
                        np.interp(
                            np.linspace(0, len(ap)-1, new_length),
                            np.arange(len(ap)),
                            ap[:, i]
                        ) for i in range(ap.shape[1])
                    ]).T
            
            # Synthesize modified audio
            modified_audio = pw.synthesize(f0_modified, sp_modified, ap, self.sr)
            
            # Convert back to float32 and normalize
            modified_audio = modified_audio.astype(np.float32)
            modified_audio = np.clip(modified_audio, -1.0, 1.0)
            
            print(f"🎨 Applied {detected_emotion} prosody: "
                  f"pitch×{pitch_mult:.2f}, speed×{speed_mult:.2f}, energy×{energy_mult:.2f}")
            
            return modified_audio
            
        except Exception as e:
            print(f"⚠️ Prosody transfer failed: {e}")
            return audio
    
    def improve_transcription(self, audio_path, language="hi"):
        """
        Improved ASR using Whisper for better transcription accuracy
        """
        if not self.whisper_model:
            print("⚠️ Whisper not available, cannot improve transcription")
            return None
        
        try:
            result = self.whisper_model.transcribe(audio_path, language=language)
            transcription = result["text"].strip()
            print(f"🎯 Whisper transcription: {transcription}")
            return transcription
        except Exception as e:
            print(f"⚠️ Whisper transcription failed: {e}")
            return None
    
    def process_enhanced_tts(self, reference_audio_path, generated_audio, language="hi"):
        """
        Complete enhanced TTS pipeline:
        1. Detect emotion from reference
        2. Extract prosody from reference  
        3. Apply prosody transfer to generated audio
        """
        print("🚀 Starting enhanced TTS processing...")
        
        # Layer 1: Emotion Detection
        detected_emotion, confidence = self.detect_emotion(reference_audio_path)
        
        # Layer 2: Prosody Extraction
        reference_prosody = self.extract_prosody(reference_audio_path)
        
        # Layer 3: Prosody Transfer
        enhanced_audio = self.apply_prosody_transfer(
            generated_audio, detected_emotion, reference_prosody
        )
        
        # Optional: Improved transcription
        improved_transcript = self.improve_transcription(reference_audio_path, language)
        
        result = {
            'enhanced_audio': enhanced_audio,
            'detected_emotion': detected_emotion,
            'emotion_confidence': confidence,
            'prosody_features': reference_prosody,
            'improved_transcript': improved_transcript
        }
        
        print("✅ Enhanced TTS processing complete!")
        return result


def install_dependencies():
    """
    Helper function to install required dependencies
    """
    dependencies = [
        "speechbrain",
        "praat-parselmouth", 
        "pyworld",
        "openai-whisper"
    ]
    
    print("📦 Installing enhanced TTS dependencies...")
    import subprocess
    import sys
    
    for dep in dependencies:
        try:
            print(f"Installing {dep}...")
            subprocess.check_call([sys.executable, "-m", "pip", "install", dep])
            print(f"✅ {dep} installed successfully")
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install {dep}: {e}")
    
    print("🎉 Installation complete! Please restart the server.")


if __name__ == "__main__":
    # Test the processor
    processor = EmotionProsodyProcessor()
    
    # Example usage
    test_audio = np.random.randn(24000).astype(np.float32) * 0.1  # 1 second of noise
    
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f:
        sf.write(f.name, test_audio, 24000)
        
        result = processor.process_enhanced_tts(f.name, test_audio)
        print("Test result:", {k: type(v).__name__ for k, v in result.items()})
        
        os.unlink(f.name)