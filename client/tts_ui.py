import base64, re, io, os, json, glob, subprocess
from datetime import datetime
import requests
from flask import Flask, request, send_file, jsonify
import numpy as np
import soundfile as sf
from audio_postprocessing import AudioPostProcessor

OUTPUT_DIR = os.path.join(os.path.dirname(__file__), "generated")
HISTORY_FILE = os.path.join(os.path.dirname(__file__), "history.json")
os.makedirs(OUTPUT_DIR, exist_ok=True)

app = Flask(__name__)

TTS_SERVER = os.environ.get("TTS_SERVER", "http://34.138.91.233:8081")
audio_postprocessor = AudioPostProcessor(sr=24000)

def chunk_text(text, max_chars=450):
    """Split text into chunks only if necessary"""
    if len(text) <= max_chars:
        return [text]
    
    sentences = re.split(r'(?<=[.!?।\u0964\u0965])\s+', text.strip())
    chunks, current = [], ""
    
    for s in sentences:
        test_chunk = (current + " " + s).strip() if current else s
        if len(test_chunk) <= max_chars:
            current = test_chunk
        else:
            if current:
                chunks.append(current)
            current = s
    
    if current:
        chunks.append(current)
    
    chunks = [c for c in chunks if len(c) >= 20]
    return chunks if chunks else [text]

def decode_wav(data):
    """Decode wav bytes to (audio float32, sample_rate) using soundfile"""
    audio, sr = sf.read(io.BytesIO(data), dtype='float32')
    if audio.ndim == 2:
        audio = audio.mean(axis=1)
    return audio, sr

def encode_wav(audio, sample_rate):
    """Encode float32 numpy array to wav bytes using soundfile"""
    buf = io.BytesIO()
    sf.write(buf, audio, sample_rate, format='WAV', subtype='PCM_16')
    buf.seek(0)
    return buf

def wav_to_mp3(wav_path, mp3_path, bitrate="192k"):
    """Convert WAV to MP3 using ffmpeg directly"""
    subprocess.run([
        'ffmpeg', '-i', wav_path, '-b:a', bitrate, '-y', mp3_path
    ], check=True, capture_output=True)

def tts_request(text, ref_audio_b64=None, ref_text=None, voice_id=None, enable_emotion_prosody=True, language="hi"):
    payload = {
        "text": text,
        "enable_emotion_prosody": enable_emotion_prosody,
        "language": language
    }
    if voice_id:
        payload["voice_id"] = voice_id
    else:
        payload["reference_audio"] = ref_audio_b64
        payload["reference_text"] = ref_text
    
    resp = requests.post(
        f"{TTS_SERVER}/v1/tts",
        json=payload,
        timeout=300
    )
    resp.raise_for_status()
    return resp.json()  # Return full response including metadata

def save_voice(voice_id, ref_audio_b64, ref_text):
    resp = requests.post(
        f"{TTS_SERVER}/v1/voice/save",
        json={"voice_id": voice_id, "reference_audio": ref_audio_b64, "reference_text": ref_text},
        timeout=60
    )
    resp.raise_for_status()
    return resp.json()

def list_voices():
    resp = requests.get(f"{TTS_SERVER}/v1/voice/list", timeout=10)
    resp.raise_for_status()
    return resp.json()["voices"]

def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, 'r', encoding='utf-8') as f:
            return json.load(f)
    return []

def save_history_entry(entry):
    history = load_history()
    history.insert(0, entry)
    history = history[:50]  # Keep last 50 entries
    with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
        json.dump(history, f, ensure_ascii=False, indent=2)

HTML = """<!DOCTYPE html>
<html>
<head>
    <title>Telugu TTS</title>
    <link rel="stylesheet" href="/static/style.css">
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🎙️ Telugu TTS Service</h1>
            <p>Voice Cloning & Text-to-Speech</p>
        </div>
        <div class="main-content">
            <div class="card">
                <h2>Generate Audio</h2>

                <div class="mode-toggle">
                    <label><input type="radio" name="mode" value="new" checked onchange="toggleMode()"> New Voice</label>
                    <label><input type="radio" name="mode" value="saved" onchange="toggleMode()"> Saved Voice</label>
                </div>

                <div id="newVoiceSection">
                    <label>Reference Audio (.wav)</label>
                    <input type="file" id="audio" accept=".wav,audio/*">

                    <label>Reference Text</label>
                    <textarea id="refText" rows="2">నమస్కారం నా పేరు రవి. నేను హైదరాబాద్ నుండి వచ్చాను.</textarea>
                    
                    <label>Voice ID (optional - to save this voice)</label>
                    <input type="text" id="voiceId" placeholder="e.g., ravi_voice">
                </div>

                <div id="savedVoiceSection" style="display:none;">
                    <label>Select Saved Voice</label>
                    <select id="savedVoice">
                        <option value="">-- Select Voice --</option>
                    </select>
                    <button class="secondary" onclick="refreshVoices()">🔄 Refresh</button>
                </div>

                <label>Text to Synthesize</label>
                <textarea id="text" rows="6">హాయ్, ఎలా ఉన్నావు?</textarea>

                <div class="format-toggle">
                    <label>Output Format:</label>
                    <label><input type="radio" name="format" value="wav" checked> WAV</label>
                    <label><input type="radio" name="format" value="mp3"> MP3</label>
                </div>

                <div class="enhanced-toggle">
                    <label>
                        <input type="checkbox" id="enableEnhanced" checked> 
                        🎭 Enable Emotion & Prosody Enhancement
                    </label>
                    <div class="enhanced-info">
                        <small>Detects emotion from reference audio and applies expressive prosody to output</small>
                    </div>
                </div>

                <div class="language-select">
                    <label>Language (for improved transcription):</label>
                    <select id="language">
                        <option value="hi">Hindi</option>
                        <option value="te">Telugu</option>
                        <option value="ta">Tamil</option>
                        <option value="bn">Bengali</option>
                        <option value="en">English</option>
                    </select>
                </div>

                <button id="btn" onclick="generate()">Generate & Play</button>
                <button class="secondary" onclick="checkEnhancedStatus()">🔍 Check Enhanced Features</button>
                <div id="status"></div>
                <div id="enhancedStatus"></div>
                <progress id="progress" min="0" max="100"></progress>
                <audio id="player" controls hidden></audio>
            </div>

            <div class="card">
                <h2>📜 History</h2>
                <div class="history-controls">
                    <button class="secondary" onclick="loadHistory()">🔄 Refresh</button>
                    <button class="danger" onclick="clearHistory()">🗑️ Clear All</button>
                </div>
                <div id="historyList"></div>
            </div>
        </div>
    </div>

    <script>
        let currentMode = 'new';

        function toggleMode() {
            currentMode = document.querySelector('input[name="mode"]:checked').value;
            const newSection = document.getElementById('newVoiceSection');
            const savedSection = document.getElementById('savedVoiceSection');
            
            if (currentMode === 'new') {
                newSection.style.display = 'block';
                savedSection.style.display = 'none';
            } else {
                newSection.style.display = 'none';
                savedSection.style.display = 'block';
                refreshVoices();
            }
        }

        async function refreshVoices() {
            try {
                const res = await fetch('/list_voices');
                const data = await res.json();
                const select = document.getElementById('savedVoice');
                select.innerHTML = '<option value="">-- Select Voice --</option>';
                data.voices.forEach(v => {
                    const opt = document.createElement('option');
                    opt.value = v;
                    opt.textContent = v;
                    select.appendChild(opt);
                });
            } catch (e) {
                console.error('Failed to load voices:', e);
            }
        }

        async function loadHistory() {
            try {
                const res = await fetch('/history');
                const data = await res.json();
                const list = document.getElementById('historyList');
                
                if (data.history.length === 0) {
                    list.innerHTML = '<div class="empty-history">No history yet. Generate some audio!</div>';
                    return;
                }
                
                list.innerHTML = data.history.map(item => `
                    <div class="history-item">
                        <div class="meta">
                            📅 ${item.timestamp} | 🎤 ${item.voice_type === 'saved' ? '💾 ' + item.voice_id : '🆕 New Voice'} | 📄 ${item.format.toUpperCase()}
                        </div>
                        <div class="text"><strong>Text:</strong> ${item.text.substring(0, 150)}${item.text.length > 150 ? '...' : ''}</div>
                        <audio controls src="/audio/${item.filename}"></audio>
                        <div class="actions">
                            <button class="danger" onclick="deleteHistory('${item.filename}')">Delete</button>
                        </div>
                    </div>
                `).join('');
            } catch (e) {
                console.error('Failed to load history:', e);
            }
        }

        async function clearHistory() {
            if (!confirm('Are you sure you want to clear all history?')) return;
            try {
                await fetch('/history/clear', { method: 'POST' });
                loadHistory();
            } catch (e) {
                alert('Failed to clear history: ' + e.message);
            }
        }

        async function deleteHistory(filename) {
            if (!confirm('Delete this item?')) return;
            try {
                await fetch('/history/delete', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ filename })
                });
                loadHistory();
            } catch (e) {
                alert('Failed to delete: ' + e.message);
            }
        }

        window.onload = () => {
            loadHistory();
            toggleMode();
            checkEnhancedStatus();
        };

        async function checkEnhancedStatus() {
            try {
                const res = await fetch('/enhanced_status');
                const data = await res.json();
                const statusDiv = document.getElementById('enhancedStatus');
                
                if (data.all_features_available) {
                    statusDiv.innerHTML = '<div class="status-good">✅ All enhanced features available</div>';
                } else {
                    const missing = [];
                    if (!data.emotion_detection) missing.push('Emotion Detection');
                    if (!data.prosody_extraction) missing.push('Prosody Extraction');
                    if (!data.prosody_transfer) missing.push('Prosody Transfer');
                    if (!data.improved_asr) missing.push('Improved ASR');
                    
                    statusDiv.innerHTML = `<div class="status-warning">⚠️ Missing: ${missing.join(', ')}</div>`;
                }
            } catch (e) {
                document.getElementById('enhancedStatus').innerHTML = 
                    '<div class="status-error">❌ Cannot check enhanced features</div>';
            }
        }

        async function generate() {
            const btn = document.getElementById('btn');
            const status = document.getElementById('status');
            const progress = document.getElementById('progress');
            const format = document.querySelector('input[name="format"]:checked').value;
            
            btn.disabled = true;
            progress.style.display = 'block';
            progress.value = 0;
            status.textContent = '⏳ Generating...';

            try {
                let payload = { 
                    text: document.getElementById('text').value,
                    format: format,
                    enable_emotion_prosody: document.getElementById('enableEnhanced').checked,
                    language: document.getElementById('language').value
                };

                if (currentMode === 'new') {
                    const file = document.getElementById('audio').files[0];
                    if (!file) {
                        alert('Please upload a reference audio file.');
                        return;
                    }
                    
                    const reader = new FileReader();
                    const b64 = await new Promise((resolve) => {
                        reader.onload = () => resolve(reader.result.split(',')[1]);
                        reader.readAsDataURL(file);
                    });
                    
                    payload.reference_audio = b64;
                    payload.reference_text = document.getElementById('refText').value;
                    payload.voice_id_to_save = document.getElementById('voiceId').value || null;
                } else {
                    const voiceId = document.getElementById('savedVoice').value;
                    if (!voiceId) {
                        alert('Please select a saved voice.');
                        return;
                    }
                    payload.voice_id = voiceId;
                }

                const res = await fetch('/generate', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify(payload)
                });
                
                if (!res.ok) throw new Error(await res.text());

                const total = parseInt(res.headers.get('X-Total-Chunks') || '1');
                const blob = await res.blob();
                progress.value = 100;

                const url = URL.createObjectURL(blob);
                const player = document.getElementById('player');
                player.src = url;
                player.hidden = false;
                player.play();
                
                status.textContent = `✅ Done! (${total} chunk${total>1?'s':''} merged) - ${format.toUpperCase()}`;
                loadHistory();
            } catch (e) {
                status.textContent = '❌ Error: ' + e.message;
            } finally {
                btn.disabled = false;
                progress.style.display = 'none';
            }
        }
    </script>
</body>
</html>"""

@app.route("/")
def index():
    return HTML

@app.route("/list_voices")
def get_voices():
    try:
        voices = list_voices()
        return {"voices": voices}
    except Exception as e:
        return {"voices": [], "error": str(e)}

@app.route("/history")
def get_history():
    return jsonify({"history": load_history()})

@app.route("/history/clear", methods=["POST"])
def clear_history():
    if os.path.exists(HISTORY_FILE):
        os.remove(HISTORY_FILE)
    for f in glob.glob(os.path.join(OUTPUT_DIR, "*")):
        os.remove(f)
    return jsonify({"success": True})

@app.route("/history/delete", methods=["POST"])
def delete_history_item():
    filename = request.get_json()["filename"]
    history = load_history()
    history = [h for h in history if h["filename"] != filename]
    with open(HISTORY_FILE, 'w', encoding='utf-8') as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    
    filepath = os.path.join(OUTPUT_DIR, filename)
    if os.path.exists(filepath):
        os.remove(filepath)
    return jsonify({"success": True})

@app.route("/audio/<filename>")
def serve_audio(filename):
    return send_file(os.path.join(OUTPUT_DIR, filename))

@app.route("/enhanced_status")
def get_enhanced_status():
    try:
        resp = requests.get(f"{TTS_SERVER}/v1/enhanced_status", timeout=10)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        return {
            "emotion_detection": False,
            "prosody_extraction": False,
            "prosody_transfer": False,
            "improved_asr": False,
            "all_features_available": False,
            "error": str(e)
        }

@app.route("/install_enhanced", methods=["POST"])
def install_enhanced():
    try:
        resp = requests.post(f"{TTS_SERVER}/v1/install_enhanced_deps", timeout=300)
        resp.raise_for_status()
        return resp.json()
    except Exception as e:
        return {"error": str(e)}, 500
def generate():
    try:
        data = request.get_json()
        chunks = chunk_text(data["text"])
        output_format = data.get("format", "wav")
        
        voice_id = data.get("voice_id")
        ref_audio = data.get("reference_audio")
        ref_text = data.get("reference_text")
        voice_id_to_save = data.get("voice_id_to_save")
        enable_emotion_prosody = data.get("enable_emotion_prosody", True)
        language = data.get("language", "hi")
        
        if voice_id_to_save and ref_audio and ref_text:
            try:
                result = save_voice(voice_id_to_save, ref_audio, ref_text)
                print(f"✅ {result['message']}")
                voice_id = voice_id_to_save
            except Exception as e:
                print(f"⚠️ Failed to save voice: {e}")
        
        print(f"Processing {len(chunks)} chunk(s)...")

        audio_chunks = []
        sample_rate = None
        emotion_results = []
        prosody_results = []

        for i, chunk in enumerate(chunks):
            print(f"Chunk {i+1}/{len(chunks)}: {chunk[:80]}... (len={len(chunk)})")
            tts_response = tts_request(chunk, ref_audio, ref_text, voice_id, enable_emotion_prosody, language)
            
            # Extract audio and metadata
            wav_bytes = base64.b64decode(tts_response["audio"])
            audio_np, sr = decode_wav(wav_bytes)
            
            # Store emotion/prosody info if available
            if tts_response.get("emotion_info"):
                emotion_results.append(tts_response["emotion_info"])
            if tts_response.get("prosody_info"):
                prosody_results.append(tts_response["prosody_info"])
            
            print(f"  Decoded: {len(audio_np)} samples @ {sr}Hz, range [{audio_np.min():.3f}, {audio_np.max():.3f}]")
            if sample_rate is None:
                sample_rate = sr
            audio_chunks.append(audio_np)

        if len(audio_chunks) == 1:
            merged_audio = audio_chunks[0]
        else:
            merged_audio = audio_postprocessor.merge_chunks_with_crossfade(audio_chunks, crossfade_ms=50)
        
        merged_audio = audio_postprocessor.add_fade_in_out(merged_audio, fade_ms=10)
        merged_audio = np.clip(merged_audio, -1.0, 1.0)
        print(f"Final audio: {len(merged_audio)} samples, range [{merged_audio.min():.3f}, {merged_audio.max():.3f}]")

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        wav_path = os.path.join(OUTPUT_DIR, f"output_{timestamp}.wav")
        sf.write(wav_path, merged_audio, sample_rate, subtype='PCM_16')
        print(f"✅ Saved WAV: {wav_path}")

        final_filename = f"output_{timestamp}.{output_format}"
        if output_format == "mp3":
            mp3_path = os.path.join(OUTPUT_DIR, final_filename)
            wav_to_mp3(wav_path, mp3_path)
            print(f"✅ Converted to MP3: {mp3_path}")
            response = send_file(mp3_path, mimetype="audio/mpeg", download_name=final_filename)
        else:
            buf = encode_wav(merged_audio, sample_rate)
            response = send_file(buf, mimetype="audio/wav", download_name=final_filename)
        
        # Save to history
        history_entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "text": data["text"],
            "voice_type": "saved" if voice_id else "new",
            "voice_id": voice_id or "N/A",
            "format": output_format,
            "filename": final_filename,
            "enhanced_processing": enable_emotion_prosody,
            "language": language,
            "emotion_results": emotion_results if emotion_results else None,
            "prosody_results": prosody_results if prosody_results else None
        }
        save_history_entry(history_entry)
        
        response.headers["X-Total-Chunks"] = str(len(chunks))
        return response
    
    except Exception as e:
        print(f"❌ Error: {e}")
        import traceback
        traceback.print_exc()
        raise

if __name__ == "__main__":
    debug = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    app.run(debug=debug, port=5000)
