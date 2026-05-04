#!/bin/bash
# Enhanced TTS GCP Deployment Script

set -e

# Configuration
GCP_INSTANCE="coqui-xtts-server"
GCP_ZONE="us-east1-c"
GCP_USER="karthikeyakumar_nallam"
REMOTE_PATH="/home/$GCP_USER/telugu-tts-pipeline"

echo "🚀 Deploying Enhanced TTS to GCP..."

# 1. Upload enhanced files
echo "📤 Uploading enhanced server files..."
gcloud compute scp server/emotion_prosody_processor.py $GCP_USER@$GCP_INSTANCE:$REMOTE_PATH/server/ --zone=$GCP_ZONE
gcloud compute scp server/api_server.py $GCP_USER@$GCP_INSTANCE:$REMOTE_PATH/server/ --zone=$GCP_ZONE
gcloud compute scp server/requirements.txt $GCP_USER@$GCP_INSTANCE:$REMOTE_PATH/server/ --zone=$GCP_ZONE
gcloud compute scp setup_enhanced_tts.py $GCP_USER@$GCP_INSTANCE:$REMOTE_PATH/ --zone=$GCP_ZONE

echo "✅ Files uploaded successfully"

# 2. Install dependencies and restart server
echo "🔧 Installing dependencies and restarting server..."
gcloud compute ssh $GCP_USER@$GCP_INSTANCE --zone=$GCP_ZONE --command="
    cd $REMOTE_PATH && 
    echo '🛑 Stopping existing server...' &&
    pkill -f api_server.py || true &&
    sleep 2 &&
    echo '📦 Installing enhanced dependencies...' &&
    python setup_enhanced_tts.py &&
    echo '🧪 Testing installation...' &&
    python test_enhanced_tts.py &&
    echo '🚀 Starting enhanced server...' &&
    cd server &&
    nohup python api_server.py > server.log 2>&1 &
    sleep 3 &&
    echo '✅ Enhanced TTS server deployed and running!'
"

echo "🎉 Deployment complete!"
echo "🔍 Check server status:"
echo "   gcloud compute ssh $GCP_USER@$GCP_INSTANCE --zone=$GCP_ZONE"
echo "   tail -f $REMOTE_PATH/server/server.log"