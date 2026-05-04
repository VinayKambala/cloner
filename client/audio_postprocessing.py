import numpy as np
import noisereduce as nr
from scipy import signal

class AudioPostProcessor:
    def __init__(self, sr=24000):
        self.sr = sr
    
    def process(self, audio):
        """Full post-processing pipeline"""
        # Denoise
        audio = nr.reduce_noise(y=audio, sr=self.sr, prop_decrease=0.6)
        
        # Gentle compression
        audio = self._compress(audio, threshold=-20, ratio=3.0)
        
        # Soft limiting
        audio = self._soft_limit(audio, threshold=0.95)
        
        # Final normalization
        audio = self._normalize(audio, target_level=-16)
        
        return audio
    
    def merge_chunks_with_crossfade(self, audio_chunks, crossfade_ms=50):
        """Merge audio chunks with smooth crossfade"""
        if len(audio_chunks) == 1:
            return audio_chunks[0]
        
        crossfade_samples = int(self.sr * crossfade_ms / 1000)
        
        result = audio_chunks[0]
        
        for chunk in audio_chunks[1:]:
            # Ensure chunks are long enough for crossfade
            fade_len = min(crossfade_samples, len(result), len(chunk))
            
            if fade_len > 0:
                # Create fade curves
                fade_out = np.linspace(1, 0, fade_len)
                fade_in = np.linspace(0, 1, fade_len)
                
                # Apply crossfade
                result[-fade_len:] = result[-fade_len:] * fade_out + chunk[:fade_len] * fade_in
                result = np.concatenate([result, chunk[fade_len:]])
            else:
                result = np.concatenate([result, chunk])
        
        return result
    
    def add_fade_in_out(self, audio, fade_ms=10):
        """Add gentle fade in/out to prevent clicks"""
        fade_samples = int(self.sr * fade_ms / 1000)
        fade_samples = min(fade_samples, len(audio) // 4)
        
        if fade_samples > 0:
            # Fade in
            fade_in = np.linspace(0, 1, fade_samples)
            audio[:fade_samples] *= fade_in
            
            # Fade out
            fade_out = np.linspace(1, 0, fade_samples)
            audio[-fade_samples:] *= fade_out
        
        return audio
    
    def _compress(self, audio, threshold=-20, ratio=3.0):
        """Dynamic range compression"""
        threshold_linear = 10 ** (threshold / 20)
        
        # Simple RMS-based compression
        audio_abs = np.abs(audio)
        
        # Apply compression where signal exceeds threshold
        mask = audio_abs > threshold_linear
        if np.any(mask):
            # Calculate compression factor
            excess = audio_abs[mask] - threshold_linear
            compressed_excess = excess / ratio
            audio[mask] = np.sign(audio[mask]) * (threshold_linear + compressed_excess)
        
        return audio
    
    def _soft_limit(self, audio, threshold=0.95):
        """Soft limiting to prevent clipping"""
        # Tanh-based soft clipping
        scale = threshold
        audio = np.tanh(audio / scale) * scale
        return audio
    
    def _normalize(self, audio, target_level=-16):
        """Normalize to target dB level"""
        rms = np.sqrt(np.mean(audio**2))
        if rms < 1e-10:
            return audio
        
        target_rms = 10 ** (target_level / 20)
        return audio * (target_rms / rms)
