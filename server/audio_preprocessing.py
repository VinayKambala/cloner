import numpy as np
import soundfile as sf
from scipy import signal
from scipy.io import wavfile
import noisereduce as nr
import io

class AudioPreprocessor:
    def __init__(self, target_sr=24000):
        self.target_sr = target_sr
    
    def preprocess(self, audio_bytes):
        """Full preprocessing pipeline"""
        # Load audio
        audio, sr = sf.read(io.BytesIO(audio_bytes))
        
        # Convert stereo to mono
        if len(audio.shape) > 1:
            audio = np.mean(audio, axis=1)
        
        # Resample if needed
        if sr != self.target_sr:
            audio = self._resample(audio, sr, self.target_sr)
            sr = self.target_sr
        
        # Trim silence
        audio = self._trim_silence(audio, sr)
        
        # Noise reduction
        audio = nr.reduce_noise(y=audio, sr=sr, prop_decrease=0.8)
        
        # Normalize
        audio = self._normalize(audio)
        
        # Check for clipping
        if np.max(np.abs(audio)) > 0.99:
            audio = audio * 0.95 / np.max(np.abs(audio))
        
        return audio, sr
    
    def validate(self, audio, sr):
        """Quality checks"""
        duration = len(audio) / sr
        
        if duration < 2.0:
            raise ValueError(f"Reference audio too short: {duration:.1f}s (min 2s)")
        
        if duration > 60.0:  # Increased from 30s to 60s
            raise ValueError(f"Reference audio too long: {duration:.1f}s (max 60s)")
        
        # Check for clipping
        clipping_ratio = np.sum(np.abs(audio) > 0.99) / len(audio)
        if clipping_ratio > 0.01:
            raise ValueError(f"Audio has clipping: {clipping_ratio*100:.1f}% of samples")
        
        # Check RMS level
        rms = np.sqrt(np.mean(audio**2))
        if rms < 0.01:
            raise ValueError("Audio too quiet (RMS < 0.01)")
        
        return True
    
    def _resample(self, audio, orig_sr, target_sr):
        """Resample audio"""
        num_samples = int(len(audio) * target_sr / orig_sr)
        return signal.resample(audio, num_samples)
    
    def _trim_silence(self, audio, sr, threshold_db=-40):
        """Trim silence from start and end"""
        # Convert to dB
        audio_db = 20 * np.log10(np.abs(audio) + 1e-10)
        
        # Find non-silent regions
        mask = audio_db > threshold_db
        
        if not np.any(mask):
            return audio
        
        # Find first and last non-silent sample
        indices = np.where(mask)[0]
        start_idx = max(0, indices[0] - int(0.1 * sr))  # 100ms padding
        end_idx = min(len(audio), indices[-1] + int(0.1 * sr))
        
        return audio[start_idx:end_idx]
    
    def _normalize(self, audio, target_level=-20):
        """Normalize audio to target dB level"""
        rms = np.sqrt(np.mean(audio**2))
        if rms < 1e-10:
            return audio
        
        target_rms = 10 ** (target_level / 20)
        return audio * (target_rms / rms)
    
    def to_bytes(self, audio, sr):
        """Convert numpy array back to WAV bytes"""
        buf = io.BytesIO()
        sf.write(buf, audio, sr, format='WAV')
        buf.seek(0)
        return buf.read()
