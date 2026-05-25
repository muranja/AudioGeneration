# 🎙️ Local Speech Studio

A state-of-the-art, multi-engine text-to-speech (TTS) desktop workstation running entirely locally and offline on your computer. 

Featuring an elegant Slate Dark Blue high-contrast user interface, the system gives you full control over local voice synthesis, custom output directories, multi-format audio transcoding (WAV, MP3, FLAC, OGG, M4A), and dynamic voice styling.

---

## ✨ Features

### 1. 🎙️ Kokoro-82M Engine (ONNX)
* **Single Voice Mode**: Choose from 28 high-fidelity English voices (both male and female styles).
* **Voice Blender (Mixer)**: Dynamically interpolate and blend the style vectors of two separate voices mathematically:
  $$\text{style}_{\text{mixed}} = \text{style}_A \cdot (1.0 - \text{ratio}) + \text{style}_B \cdot \text{ratio}$$
* **Highly Optimized CPU Inference**: Runs on a PyTorch-free, lightweight INT8 quantized ONNX Runtime, generating 5x faster than real-time.

### 2. 🎭 Supertonic-99M Multilingual Engine (ONNX)
* **31 Synthesis Languages**: Comprehensive support for English, French, Spanish, German, Japanese, Korean, Arabic, and more (with auto-detect language agnostic capabilities).
* **Inline Emotional & Physical Tags**: Insert natural physical pauses and dynamic expressions inside your speech using inline XML tags:
  * `<laugh>` - inserts natural, high-fidelity laughter sounds
  * `<breath>` - inserts realistic, physics-based breathing pauses
  * `<sigh>` - inserts dynamic human sighing
* **Quality Steps Control**: Slider configuration ranging from `5` to `12` steps, allowing custom trade-offs between draft compilation speeds and absolute full-fidelity master waveforms.

### 3. 📂 Encapsulated Architecture
* **Pristine Isolation**: All virtual environments (`.venv/`), libraries, model checkpoints, and generated audio assets are stored entirely inside the `audio/` sub-directory, leaving your main system pristine.
* **Transcoding Pipelines**: Background FFmpeg wrappers automatically convert output waveforms into compressed formats (`.mp3`, `.flac`, `.ogg`, `.m4a`), cleaning up intermediate file fragments instantly.
* **Native Desktop Launcher**: Integrates seamlessly with your GNOME applications menu, running borderless in Chrome App-Window mode.

---

## 🚀 Quick Setup & Installation

We designed a fully automated workstation bootstrapper (`setup_workstation.sh`) that installs dependencies, compiles environments, downloads models, and configures launchers in under 2 minutes.

### 1. System Requirements
The bootstrapper automatically checks and sets up system libraries. Ensure you have standard Python 3:
* **Ubuntu/Debian**:
  ```bash
  sudo apt-get update && sudo apt-get install -y python3 python3-venv ffmpeg
  ```

### 2. Run the Bootstrapper
Navigate to the repository folder and run the setup script:
```bash
cd audio/
chmod +x setup_workstation.sh
./setup_workstation.sh
```

### 3. Launching the Studio
You can now start **Local Speech Studio** directly from your Ubuntu applications launcher dashboard, or start it manually in your terminal:
```bash
./launch_studio.sh
```

---

## 🎭 Expression Tags Laboratory
When using **Supertonic-99M (ONNX)**, you can write prose in the input text area and break up sentences naturally:
> *"Hello! <breath> This is an on-device test of my local synthesis studio. <sigh> Let's make sure it sounds natural, <laugh> shall we?"*

---

## 📂 File Directory Structure
```
audio/
├── .venv/                  # Encapsulated Python environment
├── .gitignore              # Git patterns excluding checkpoints and audio
├── app.py                  # Core Streamlit workstation client
├── icon.png                # Custom application squircle icon
├── launch_studio.sh        # Background server launcher script
├── LICENSE                 # Apache License 2.0
├── README.md               # Documentation guide
└── setup_workstation.sh    # Unified environment & model installer
```

---

## 📄 License

Distributed under the **Apache License 2.0**. See the [LICENSE](LICENSE) file for complete warranty, liability, and usage disclosures.
