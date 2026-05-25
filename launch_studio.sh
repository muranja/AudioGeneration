#!/usr/bin/env bash

# Strictly resolve absolute directories dynamically relative to this script
AUDIO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" &>/dev/null && pwd)"
VENV_STREAMLIT="${AUDIO_DIR}/.venv/bin/streamlit"
APP_FILE="${AUDIO_DIR}/app.py"
PORT=8501
LOG_FILE="/tmp/kokoro_studio.log"

# Function to check if Streamlit port is active
is_port_active() {
    python3 -c "import socket; s = socket.socket(); s.settimeout(0.5); exit(0 if s.connect_ex(('127.0.0.1', ${PORT})) == 0 else 1)" &>/dev/null
}

# Start Streamlit if it's not already running
if ! is_port_active; then
    echo "Starting Kokoro TTS Studio server..."
    nohup "${VENV_STREAMLIT}" run "${APP_FILE}" --server.headless true --server.port ${PORT} > "${LOG_FILE}" 2>&1 &
    
    # Poll port activation (up to 15 seconds)
    for i in {1..30}; do
        if is_port_active; then
            echo "Server activated successfully."
            break
        fi
        sleep 0.5
    done
else
    echo "Kokoro TTS Studio server is already active."
fi

# Detect installed web browser with app-window support
if command -v google-chrome &>/dev/null; then
    echo "Launching in Google Chrome (App Window Mode)..."
    google-chrome --app="http://localhost:${PORT}" &
elif command -v chromium-browser &>/dev/null; then
    echo "Launching in Chromium (App Window Mode)..."
    chromium-browser --app="http://localhost:${PORT}" &
else
    echo "Launching in default system browser..."
    xdg-open "http://localhost:${PORT}" &
fi
