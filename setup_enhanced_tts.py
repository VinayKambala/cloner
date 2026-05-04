#!/usr/bin/env python3
"""
Enhanced TTS Setup Script
Installs all dependencies for emotion detection and prosody transfer
"""

import subprocess
import sys
import os
import platform

def run_command(cmd, description):
    """Run a command and handle errors"""
    print(f"🔄 {description}...")
    try:
        result = subprocess.run(cmd, shell=True, check=True, capture_output=True, text=True)
        print(f"✅ {description} completed successfully")
        return True
    except subprocess.CalledProcessError as e:
        print(f"❌ {description} failed:")
        print(f"   Command: {cmd}")
        print(f"   Error: {e.stderr}")
        return False

def check_python_version():
    """Check if Python version is compatible"""
    version = sys.version_info
    if version.major < 3 or (version.major == 3 and version.minor < 8):
        print("❌ Python 3.8+ is required for enhanced TTS features")
        return False
    print(f"✅ Python {version.major}.{version.minor}.{version.micro} is compatible")
    return True

def install_system_dependencies():
    """Install system-level dependencies"""
    system = platform.system().lower()
    
    if system == "linux":
        print("🐧 Detected Linux - installing system dependencies...")
        commands = [
            ("sudo apt-get update", "Updating package list"),
            ("sudo apt-get install -y build-essential", "Installing build tools"),
            ("sudo apt-get install -y libsndfile1-dev", "Installing libsndfile"),
            ("sudo apt-get install -y ffmpeg", "Installing FFmpeg"),
        ]
        
        for cmd, desc in commands:
            if not run_command(cmd, desc):
                print("⚠️ Some system dependencies may not be installed. Continuing...")
                
    elif system == "darwin":  # macOS
        print("🍎 Detected macOS - installing system dependencies...")
        commands = [
            ("brew install libsndfile", "Installing libsndfile via Homebrew"),
            ("brew install ffmpeg", "Installing FFmpeg via Homebrew"),
        ]
        
        for cmd, desc in commands:
            if not run_command(cmd, desc):
                print("⚠️ Some system dependencies may not be installed. Continuing...")
                
    elif system == "windows":
        print("🪟 Detected Windows - please ensure you have:")
        print("   - Visual Studio Build Tools or Visual Studio Community")
        print("   - FFmpeg installed and in PATH")
        print("   - Git installed")
        
    else:
        print(f"⚠️ Unknown system: {system}. Manual dependency installation may be required.")

def install_python_packages():
    """Install Python packages for enhanced TTS"""
    packages = [
        ("torch", "PyTorch (deep learning framework)"),
        ("torchaudio", "PyTorch Audio"),
        ("transformers", "Hugging Face Transformers"),
        ("speechbrain", "SpeechBrain (emotion recognition)"),
        ("praat-parselmouth", "Parselmouth (prosody analysis)"),
        ("pyworld", "PyWorld (vocoder for prosody transfer)"),
        ("openai-whisper", "OpenAI Whisper (improved ASR)"),
        ("soundfile", "SoundFile (audio I/O)"),
        ("scipy", "SciPy (scientific computing)"),
        ("numpy", "NumPy (numerical computing)"),
        ("fastapi", "FastAPI (web framework)"),
        ("uvicorn", "Uvicorn (ASGI server)"),
        ("requests", "Requests (HTTP client)"),
        ("flask", "Flask (web framework)"),
    ]
    
    print("📦 Installing Python packages...")
    
    failed_packages = []
    for package, description in packages:
        cmd = f"{sys.executable} -m pip install {package}"
        if not run_command(cmd, f"Installing {package} ({description})"):
            failed_packages.append(package)
    
    if failed_packages:
        print(f"\n⚠️ Failed to install: {', '.join(failed_packages)}")
        print("You may need to install these manually or check for system dependencies.")
    else:
        print("\n🎉 All Python packages installed successfully!")

def download_models():
    """Download required models"""
    print("🤖 Downloading AI models...")
    
    # This will be done automatically when the models are first used
    print("✅ Models will be downloaded automatically on first use")
    print("   - SpeechBrain emotion model (~500MB)")
    print("   - Whisper large-v3 model (~1.5GB)")
    print("   - IndicF5 model (downloaded separately)")

def create_test_script():
    """Create a test script to verify installation"""
    test_script = '''#!/usr/bin/env python3
"""
Test script for Enhanced TTS installation
"""

def test_imports():
    """Test if all required packages can be imported"""
    tests = [
        ("torch", "PyTorch"),
        ("transformers", "Transformers"),
        ("soundfile", "SoundFile"),
        ("scipy", "SciPy"),
        ("numpy", "NumPy"),
    ]
    
    optional_tests = [
        ("speechbrain", "SpeechBrain (emotion detection)"),
        ("parselmouth", "Parselmouth (prosody analysis)"),
        ("pyworld", "PyWorld (prosody transfer)"),
        ("whisper", "Whisper (improved ASR)"),
    ]
    
    print("🧪 Testing core imports...")
    for module, name in tests:
        try:
            __import__(module)
            print(f"✅ {name}")
        except ImportError as e:
            print(f"❌ {name}: {e}")
            return False
    
    print("\\n🧪 Testing enhanced feature imports...")
    enhanced_available = 0
    for module, name in optional_tests:
        try:
            __import__(module)
            print(f"✅ {name}")
            enhanced_available += 1
        except ImportError as e:
            print(f"⚠️ {name}: {e}")
    
    print(f"\\n📊 Enhanced features available: {enhanced_available}/{len(optional_tests)}")
    
    if enhanced_available == len(optional_tests):
        print("🎉 All enhanced features are available!")
    elif enhanced_available > 0:
        print("⚠️ Some enhanced features are available. Check missing dependencies above.")
    else:
        print("❌ No enhanced features available. Please install missing dependencies.")
    
    return True

if __name__ == "__main__":
    print("🔍 Testing Enhanced TTS Installation\\n")
    test_imports()
'''
    
    with open("test_enhanced_tts.py", "w") as f:
        f.write(test_script)
    
    print("✅ Created test_enhanced_tts.py - run this to verify your installation")

def main():
    """Main setup function"""
    print("🎭 Enhanced TTS Setup Script")
    print("=" * 50)
    
    # Check Python version
    if not check_python_version():
        sys.exit(1)
    
    # Install system dependencies
    install_system_dependencies()
    
    # Install Python packages
    install_python_packages()
    
    # Download models info
    download_models()
    
    # Create test script
    create_test_script()
    
    print("\n" + "=" * 50)
    print("🎉 Enhanced TTS setup complete!")
    print("\nNext steps:")
    print("1. Run: python test_enhanced_tts.py")
    print("2. Start your TTS server: python server/api_server.py")
    print("3. Start your client: python client/tts_ui.py")
    print("4. Check enhanced features status in the web UI")
    print("\n📚 Enhanced features include:")
    print("   🎭 Emotion detection from reference audio")
    print("   🎵 Prosody extraction and transfer")
    print("   🎯 Improved transcription with Whisper")
    print("   🎨 Emotionally expressive voice synthesis")

if __name__ == "__main__":
    main()