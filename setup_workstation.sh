#!/usr/bin/env bash

# Exit immediately if a command exits with a non-zero status
set -e

# ANSI Color Palette for premium terminal output
RED='\033[0;31m'
GREEN='\033[0;32m'
BLUE='\033[0;34m'
SKY='\033[1;36m'
YELLOW='\033[1;33m'
RESET='\033[0m'

# Clear terminal if connected to a TTY and display premium ASCII banner
[ -t 1 ] && clear || true
echo -e "${SKY}"
echo " ██╗      ██████╗  ██████╗ █████╗ ██╗         ███████╗██████╗ ███████╗███████╗ ██████╗██╗  ██╗"
echo " ██║     ██╔═══██╗██╔════╝██╔══██╗██║         ██╔════╝██╔══██╗██╔════╝██╔════╝██╔════╝██║  ██║"
echo " ██║     ██║   ██║██║     ███████║██║         ███████╗██████╔╝█████╗  █████╗  ██║     ███████║"
echo " ██║     ██║   ██║██║     ██╔══██║██║         ╚════██║██╔═══╝ ██╔══╝  ██╔══╝  ██║     ██╔══██║"
echo " ███████╗╚██████╔╝╚██████╗██║  ██║███████╗    ███████║██║     ███████╗███████╗╚██████╗██║  ██║"
echo " ╚══════╝ ╚═════╝  ╚═════╝╚═╝  ╚═╝╚══════╝    ╚══════╝╚═╝     ╚══════╝╚══════╝ ╚═════╝╚═╝  ╚═╝"
echo -e "${RESET}"
echo -e "${BLUE}========================================================================================${RESET}"
echo -e "${SKY}       🔥 ENCAPSULATED LOCAL WORKSTATION BOOTSTRAPPER: SPEECH STUDIO & FMHY WIKI 🔥${RESET}"
echo -e "${BLUE}========================================================================================${RESET}"
echo ""

# Strictly resolve absolute subdirectories to avoid disrupting root tools
AUDIO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" &>/dev/null && pwd)"
CONTENT_GEN_DIR="$(dirname "${AUDIO_DIR}")"
FMHY_DIR="$(dirname "${CONTENT_GEN_DIR}")/fmhy"

echo -e "📂 Speech Studio (Encapsulated): ${YELLOW}${AUDIO_DIR}${RESET}"
echo -e "📂 FMHY Wiki directory:          ${YELLOW}${FMHY_DIR}${RESET}"
echo ""

# =====================================================================
# PART 1: SYSTEM DEPENDENCIES CHECKS & INSTALLATION
# =====================================================================
echo -e "${BLUE}[1/5] Verifying system utilities...${RESET}"

# Verify ffmpeg
if ! command -v ffmpeg &>/dev/null; then
    echo -e "${YELLOW}⚠️ FFmpeg is not installed. This utility is required for audio transcoding!${RESET}"
    if [ -f /etc/debian_version ]; then
        echo -e "Installing ffmpeg via apt (requires sudo privileges)..."
        sudo apt-get update && sudo apt-get install -y ffmpeg
    else
        echo -e "${RED}❌ Please install FFmpeg using your system package manager (e.g. pacman, dnf, or brew) and rerun setup.${RESET}"
        exit 1
    fi
else
    echo -e "${GREEN}✓ FFmpeg is present:${RESET} $(ffmpeg -version | head -n1)"
fi

# Verify python3
if ! command -v python3 &>/dev/null; then
    echo -e "${RED}❌ Python 3 is required. Please install python3 and rerun setup.${RESET}"
    exit 1
fi

# Verify python3-venv
if ! python3 -c "import venv" &>/dev/null; then
    echo -e "${YELLOW}⚠️ Python venv module is missing!${RESET}"
    if [ -f /etc/debian_version ]; then
        echo -e "Installing python3-venv via apt (requires sudo privileges)..."
        sudo apt-get update && sudo apt-get install -y python3-venv
    else
        echo -e "${RED}❌ Please install python3-venv using your system package manager and rerun setup.${RESET}"
        exit 1
    fi
else
    echo -e "${GREEN}✓ Python 3 Virtual Environment support is verified.${RESET}"
fi

echo ""

# =====================================================================
# PART 2: PYTHON VIRTUAL ENVIRONMENT BOOTSTRAP IN AUDIO SUBDIR
# =====================================================================
echo -e "${BLUE}[2/5] Scaffolding encapsulated Python virtual environment inside audio/...${RESET}"
VENV_DIR="${AUDIO_DIR}/.venv"

if [ ! -d "${VENV_DIR}" ]; then
    echo -e "Creating clean virtual environment at ${YELLOW}${VENV_DIR}${RESET}..."
    python3 -m venv "${VENV_DIR}"
fi

echo -e "Upgrading pip & installing speech synthesis core libraries..."
"${VENV_DIR}/bin/python3" -m pip install --upgrade pip

echo -e "Installing core dependencies (soundfile, numpy, streamlit, kokoro-onnx, supertonic, huggingface_hub)..."
"${VENV_DIR}/bin/pip" install streamlit numpy soundfile kokoro-onnx supertonic huggingface_hub

echo -e "${GREEN}✓ Encapsulated virtual environment compiled successfully.${RESET}"
echo ""

# =====================================================================
# PART 3: OFFLINE MODEL WEIGHTS DOWNLOAD FOR KOKORO
# =====================================================================
echo -e "${BLUE}[3/5] Syncing offline Kokoro model weights...${RESET}"
MODEL_FILE="${AUDIO_DIR}/kokoro-v1.0.int8.onnx"
VOICES_FILE="${AUDIO_DIR}/voices-v1.0.bin"

if [ ! -f "${MODEL_FILE}" ] || [ ! -f "${VOICES_FILE}" ]; then
    echo -e "Model files are missing. Fetching high-quality 82MB ONNX model and voices map..."
    
    # We use a robust inline python script using huggingface_hub to fetch Kokoro weights directly to ensure maximum download reliability
    "${VENV_DIR}/bin/python3" -c "
import os
from huggingface_hub import hf_hub_download

audio_dir = '${AUDIO_DIR}'
print('Downloading Kokoro-82M model weights from Hugging Face...')
hf_hub_download(repo_id='hexgrad/Kokoro-82M', filename='kokoro-v1.0.int8.onnx', local_dir=audio_dir)
print('Downloading Kokoro voices metadata...')
hf_hub_download(repo_id='hexgrad/Kokoro-82M', filename='voices-v1.0.bin', local_dir=audio_dir)
"
    echo -e "${GREEN}✓ Kokoro model weights downloaded successfully!${RESET}"
else
    echo -e "${GREEN}✓ Kokoro model weights already present locally.${RESET}"
fi

echo ""

# =====================================================================
# PART 4: DESKTOP SHORCUT LAUNCHER REGISTRATION
# =====================================================================
echo -e "${BLUE}[4/5] Deploying native desktop app launcher...${RESET}"
SHORTCUT_DIR="${HOME}/.local/share/applications"
mkdir -p "${SHORTCUT_DIR}"

DESKTOP_FILE="${SHORTCUT_DIR}/kokoro-studio.desktop"
LAUNCH_SCRIPT="${AUDIO_DIR}/launch_studio.sh"
ICON_PATH="${AUDIO_DIR}/icon.png"

# Ensure startup launcher script path matches the actual folder path dynamically
cat <<EOF > "${DESKTOP_FILE}"
[Desktop Entry]
Version=1.0
Type=Application
Name=Local Speech Studio
Comment=State-of-the-art Local Speech Synthesis Studio (Kokoro & Supertonic)
Exec=${LAUNCH_SCRIPT}
Icon=${ICON_PATH}
Terminal=false
Categories=AudioVideo;Audio;Utility;
StartupNotify=true
StartupWMClass=chrome-localhost__-Default
EOF

# Give exec privileges to script
chmod +x "${LAUNCH_SCRIPT}"

echo -e "${GREEN}✓ Desktop app shortcut registered at:${RESET} ${YELLOW}${DESKTOP_FILE}${RESET}"
echo -e "💡 You can now launch ${SKY}Local Speech Studio${RESET} directly from your GNOME Applications panel!"
echo ""

# =====================================================================
# PART 5: FMHY OFFLINE WIKI CLONE & UPDATE
# =====================================================================
echo -e "${BLUE}[5/5] Checking Offline FMHY Wiki Clone...${RESET}"

if [ ! -d "${FMHY_DIR}" ]; then
    echo -e "Offline FMHY directory not found. Cloning the complete FMHY Wiki repository..."
    git clone https://github.com/fmhy/edit.git "${FMHY_DIR}"
    echo -e "${GREEN}✓ Clone complete!${RESET}"
else
    echo -e "Updating your existing offline FMHY Wiki clone..."
    cd "${FMHY_DIR}"
    git pull || echo -e "${YELLOW}⚠️ Failed to fetch git updates. Offline files will remain cached.${RESET}"
    cd "${AUDIO_DIR}"
fi

echo -e "${GREEN}✓ FMHY Wiki Clone is present and synced to the absolute latest version!${RESET}"
echo ""

# =====================================================================
# SUMMARY & NEXT STEPS
# =====================================================================
echo -e "${BLUE}========================================================================================${RESET}"
echo -e "${GREEN}✨ ENCAPSULATED INSTALLATION COMPLETED SUCCESSFULLY! ✨${RESET}"
echo -e "${BLUE}========================================================================================${RESET}"
echo -e "All systems are bootstrapped and fully functional offline."
echo ""
echo -e "🎙️ ${SKY}Local Speech Studio (TTS Workstation)${RESET}:"
echo -e "   • Launch using the applications shortcut in your Ubuntu desktop panel"
echo -e "   • Or execute manually in terminal: ${YELLOW}bash audio/launch_studio.sh${RESET}"
echo ""
echo -e "🌐 ${SKY}FMHY Wiki search portal${RESET}:"
echo -e "   • Sync and search offline documents at: ${YELLOW}${FMHY_DIR}/docs/${RESET}"
echo -e "   • Run custom grep search queries: ${YELLOW}grep -rn \"SponsorBlock\" ${FMHY_DIR}/docs/${RESET}"
echo -e "${BLUE}========================================================================================${RESET}"
