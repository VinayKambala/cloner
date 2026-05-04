#!/usr/bin/env python3
"""
Enhanced TTS API Usage Example
Demonstrates emotion detection and prosody transfer features
"""

import requests
import base64
import json
from pathlib import Path

# Configuration
TTS_SERVER = "http://localhost:8081"  # Change to your server URL
DEMO_AUDIO = "demo-voices/karthik.wav"  # Path to your reference audio
REFERENCE_TEXT = "నమస్కారం నా పేరు కార్తిక్. నేను హైదరాబాద్ నుండి వచ్చాను."
SYNTHESIS_TEXT = "హాయ్, ఎలా ఉన్నావు? నేను చాలా సంతోషంగా ఉన్నాను!"

def encode_audio_file(file_path):
    """Encode audio file to base64"""
    with open(file_path, "rb") as f:
        return base64.b64encode(f.read()).decode()

def save_audio_response(audio_b64, filename):
    """Save base64 audio to file"""
    audio_bytes = base64.b64decode(audio_b64)
    with open(filename, "wb") as f:
        f.write(audio_bytes)
    print(f"✅ Saved audio to: {filename}")

def check_enhanced_status():
    """Check if enhanced features are available"""
    try:
        response = requests.get(f"{TTS_SERVER}/v1/enhanced_status")
        response.raise_for_status()
        status = response.json()
        
        print("🔍 Enhanced Features Status:")
        print(f"   Emotion Detection: {'✅' if status['emotion_detection'] else '❌'}")
        print(f"   Prosody Extraction: {'✅' if status['prosody_extraction'] else '❌'}")
        print(f"   Prosody Transfer: {'✅' if status['prosody_transfer'] else '❌'}")
        print(f"   Improved ASR: {'✅' if status['improved_asr'] else '❌'}")
        print(f"   All Features: {'✅' if status['all_features_available'] else '❌'}")
        
        return status['all_features_available']
        
    except Exception as e:
        print(f"❌ Failed to check enhanced status: {e}")
        return False

def generate_enhanced_tts():
    """Generate TTS with enhanced emotion and prosody processing"""
    
    # Check if demo audio exists
    if not Path(DEMO_AUDIO).exists():
        print(f"❌ Demo audio not found: {DEMO_AUDIO}")
        print("Please provide a valid reference audio file")
        return
    
    # Encode reference audio
    ref_audio_b64 = encode_audio_file(DEMO_AUDIO)
    
    # Enhanced TTS request
    payload = {
        "text": SYNTHESIS_TEXT,
        "reference_audio": ref_audio_b64,
        "reference_text": REFERENCE_TEXT,
        "enable_emotion_prosody": True,
        "language": "te"  # Telugu
    }
    
    print("🎭 Generating enhanced TTS...")
    print(f"   Reference: {DEMO_AUDIO}")
    print(f"   Text: {SYNTHESIS_TEXT}")
    
    try:
        response = requests.post(
            f"{TTS_SERVER}/v1/tts",
            json=payload,
            timeout=300
        )
        response.raise_for_status()
        result = response.json()
        
        # Save generated audio
        save_audio_response(result["audio"], "enhanced_output.wav")
        
        # Display emotion and prosody information
        if result.get("emotion_info"):
            emotion_info = result["emotion_info"]
            print(f"\n🎭 Emotion Analysis:")
            print(f"   Detected: {emotion_info['detected_emotion']}")
            print(f"   Confidence: {emotion_info['confidence']:.2f}")
            if emotion_info.get('improved_transcript'):
                print(f"   Improved Transcript: {emotion_info['improved_transcript']}")
        
        if result.get("prosody_info"):
            prosody_info = result["prosody_info"]
            print(f"\n🎵 Prosody Features:")
            print(f"   Average Pitch: {prosody_info['avg_pitch']:.1f} Hz")
            print(f"   Speaking Rate: {prosody_info['speaking_rate']:.2f}")
            print(f"   Energy: {prosody_info['energy']:.3f}")
        
        print(f"\n✅ Enhanced TTS generation complete!")
        
    except Exception as e:
        print(f"❌ Enhanced TTS generation failed: {e}")

def generate_standard_tts():
    """Generate TTS with standard processing (for comparison)"""
    
    if not Path(DEMO_AUDIO).exists():
        print(f"❌ Demo audio not found: {DEMO_AUDIO}")
        return
    
    ref_audio_b64 = encode_audio_file(DEMO_AUDIO)
    
    # Standard TTS request
    payload = {
        "text": SYNTHESIS_TEXT,
        "reference_audio": ref_audio_b64,
        "reference_text": REFERENCE_TEXT,
        "enable_emotion_prosody": False  # Disable enhanced processing
    }
    
    print("🎤 Generating standard TTS...")
    
    try:
        response = requests.post(
            f"{TTS_SERVER}/v1/tts",
            json=payload,
            timeout=300
        )
        response.raise_for_status()
        result = response.json()
        
        save_audio_response(result["audio"], "standard_output.wav")
        print("✅ Standard TTS generation complete!")
        
    except Exception as e:
        print(f"❌ Standard TTS generation failed: {e}")

def save_voice_example():
    """Example of saving a voice for reuse"""
    
    if not Path(DEMO_AUDIO).exists():
        print(f"❌ Demo audio not found: {DEMO_AUDIO}")
        return
    
    ref_audio_b64 = encode_audio_file(DEMO_AUDIO)
    
    payload = {
        "voice_id": "karthik_voice",
        "reference_audio": ref_audio_b64,
        "reference_text": REFERENCE_TEXT
    }
    
    print("💾 Saving voice...")
    
    try:
        response = requests.post(
            f"{TTS_SERVER}/v1/voice/save",
            json=payload,
            timeout=60
        )
        response.raise_for_status()
        result = response.json()
        
        print(f"✅ {result['message']}")
        
        # Now use the saved voice
        tts_payload = {
            "text": "ఇది సేవ్ చేసిన వాయిస్ ఉపయోగించి జనరేట్ చేసిన ఆడియో.",
            "voice_id": "karthik_voice",
            "enable_emotion_prosody": True
        }
        
        print("🎤 Using saved voice...")
        response = requests.post(
            f"{TTS_SERVER}/v1/tts",
            json=tts_payload,
            timeout=300
        )
        response.raise_for_status()
        result = response.json()
        
        save_audio_response(result["audio"], "saved_voice_output.wav")
        print("✅ Saved voice TTS complete!")
        
    except Exception as e:
        print(f"❌ Voice saving failed: {e}")

def main():
    """Main example function"""
    print("🎭 Enhanced TTS API Example")
    print("=" * 50)
    
    # Check server status
    try:
        response = requests.get(f"{TTS_SERVER}/health")
        response.raise_for_status()
        print("✅ TTS server is running")
    except Exception as e:
        print(f"❌ TTS server not accessible: {e}")
        print(f"Make sure the server is running at: {TTS_SERVER}")
        return
    
    # Check enhanced features
    enhanced_available = check_enhanced_status()
    
    print("\n" + "=" * 50)
    
    if enhanced_available:
        print("🎉 All enhanced features available!")
        
        # Generate enhanced TTS
        print("\n1. Enhanced TTS (with emotion & prosody):")
        generate_enhanced_tts()
        
        # Generate standard TTS for comparison
        print("\n2. Standard TTS (for comparison):")
        generate_standard_tts()
        
        # Save voice example
        print("\n3. Voice saving example:")
        save_voice_example()
        
        print("\n🎵 Compare the outputs:")
        print("   - enhanced_output.wav (with emotion & prosody)")
        print("   - standard_output.wav (standard processing)")
        print("   - saved_voice_output.wav (using saved voice)")
        
    else:
        print("⚠️ Enhanced features not fully available")
        print("Run: python setup_enhanced_tts.py")
        print("\nGenerating with standard processing...")
        generate_standard_tts()

if __name__ == "__main__":
    main()