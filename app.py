from __future__ import annotations
import os
import sys
import time
import subprocess
from typing import List, Tuple
import streamlit as st
import numpy as np
import soundfile as sf
import io
import base64

def generate_chime_b64() -> str:
    """Generates a premium double bell completion chime mathematically as a Base64-encoded WAV buffer."""
    sample_rate = 22050
    duration = 1.0  # 1 second total duration
    t = np.linspace(0, duration, int(sample_rate * duration), endpoint=False)
    
    # First bell chime: A5 (880 Hz), starts at t=0, decays exponentially
    bell1 = np.sin(2 * np.pi * 880 * t) * np.exp(-7 * t)
    
    # Second bell chime: E6 (1320 Hz), starts at t=0.15 seconds, decays exponentially
    bell2 = np.zeros_like(t)
    delay_samples = int(0.15 * sample_rate)
    t_delayed = t[:-delay_samples]
    bell2[delay_samples:] = np.sin(2 * np.pi * 1320 * t_delayed) * np.exp(-5 * t_delayed)
    
    # Mix and normalize to a pleasant, gentle volume
    audio = bell1 + 0.6 * bell2
    audio = audio / np.max(np.abs(audio)) * 0.35
    
    # Write to WAV buffer in memory
    buffer = io.BytesIO()
    sf.write(buffer, audio, sample_rate, format='WAV', subtype='PCM_16')
    buffer.seek(0)
    
    return base64.b64encode(buffer.read()).decode('utf-8')

def split_text_into_chunks(text: str, max_chunk_len: int = 40000) -> List[str]:
    """Splits a large block of text into smaller chunks along sentence boundaries to satisfy engine limits."""
    import re
    if not text or not text.strip():
        return []
        
    paragraphs = text.split("\n")
    sentences = []
    
    for para in paragraphs:
        if not para.strip():
            continue
        # Split by punctuation (. ? !) followed by whitespace or string end
        para_sentences = re.split(r'(?<=[.?!])\s+', para)
        for s in para_sentences:
            if s.strip():
                sentences.append(s.strip())
                
    chunks = []
    current_chunk = []
    current_len = 0
    
    for sentence in sentences:
        sentence_len = len(sentence)
        if sentence_len > max_chunk_len:
            # Flush current chunk
            if current_chunk:
                chunks.append(" ".join(current_chunk))
                current_chunk = []
                current_len = 0
            # Force chop massive sentence by character bounds
            for i in range(0, sentence_len, max_chunk_len):
                sub_sent = sentence[i:i+max_chunk_len]
                if sub_sent.strip():
                    chunks.append(sub_sent.strip())
        elif current_len + sentence_len + 1 > max_chunk_len:
            chunks.append(" ".join(current_chunk))
            current_chunk = [sentence]
            current_len = sentence_len
        else:
            current_chunk.append(sentence)
            current_len += sentence_len + 1
            
    if current_chunk:
        chunks.append(" ".join(current_chunk))
        
    return chunks

def robust_decode(bytes_data: bytes) -> str:
    """Attempts to decode bytes into a string using common encodings with defensive fallbacks."""
    for encoding in ['utf-8', 'latin-1', 'cp1252', 'utf-16']:
        try:
            return bytes_data.decode(encoding)
        except UnicodeDecodeError:
            continue
    # Fallback to utf-8 with replacement of invalid characters
    return bytes_data.decode('utf-8', errors='replace')

def preprocess_tts_text(
    text: str, 
    strip_markdown: bool = True, 
    normalize_whitespace: bool = True, 
    expand_abbreviations: bool = False,
    preserve_valid_tags: bool = True
) -> str:
    """Preprocesses and sanitizes input text to optimize it for high-fidelity TTS rendering."""
    import re
    if not text:
        return ""
        
    processed = text
    
    # 1. Expand Abbreviations & Symbols if selected
    if expand_abbreviations:
        abbreviations = {
            r'\bDr\.\b': 'Doctor',
            r'\bMr\.\b': 'Mister',
            r'\bMrs\.\b': 'Missus',
            r'\bMs\.\b': 'Miss',
            r'\bSt\.\b': 'Street',
            r'\bAve\.\b': 'Avenue',
            r'\bRd\.\b': 'Road',
            r'\bCo\.\b': 'Company',
            r'\bCorp\.\b': 'Corporation',
            r'\bvs\.\b': 'versus',
            r'\betc\.\b': 'et cetera',
            r'\b&\b': 'and',
            r'\b%\b': 'percent',
        }
        for pattern, replacement in abbreviations.items():
            processed = re.sub(pattern, replacement, processed, flags=re.IGNORECASE)
            
    # 2. Strip Markdown Syntax if selected
    if strip_markdown:
        # Strip headers (e.g. # Header -> Header)
        processed = re.sub(r'^#+\s+', '', processed, flags=re.MULTILINE)
        # Strip bold/italic markers (*word*, **word**, _word_, __word__)
        processed = re.sub(r'\*\*([^*]+)\*\*', r'\1', processed)
        processed = re.sub(r'\*([^*]+)\*', r'\1', processed)
        processed = re.sub(r'__([^_]+)__', r'\1', processed)
        processed = re.sub(r'_([^_]+)_', r'\1', processed)
        # Strip inline code blocks (`code` -> code)
        processed = re.sub(r'`([^`]+)`', r'\1', processed)
        # Strip markdown links ([text](url) -> text)
        processed = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'\1', processed)
        # Strip bullets/list markers (*, -, +, 1.) at the start of lines
        processed = re.sub(r'^\s*[-*+]\s+', '', processed, flags=re.MULTILINE)
        processed = re.sub(r'^\s*\d+\.\s+', '', processed, flags=re.MULTILINE)
        
    # 3. Clean arbitrary XML/HTML tags while selectively keeping valid emotional tags if specified
    if preserve_valid_tags:
        # We temporarily replace valid tags with unique hashes, strip other XML tags, then restore them
        valid_tags = ["<laugh>", "<breath>", "<sigh>"]
        temp_markers = {}
        for idx, tag in enumerate(valid_tags):
            marker = f"__VALID_TAG_{idx}__"
            temp_markers[marker] = tag
            # Case insensitive replace
            processed = re.sub(re.escape(tag), marker, processed, flags=re.IGNORECASE)
            
        # Strip all other XML/HTML tags
        processed = re.sub(r'<[^>]+>', '', processed)
        
        # Restore valid tags
        for marker, tag in temp_markers.items():
            processed = processed.replace(marker, tag)
    else:
        # Strip all XML/HTML tags completely
        processed = re.sub(r'<[^>]+>', '', processed)
        
    # 4. Normalize Whitespace & Paragraphs if selected
    if normalize_whitespace:
        # Squash consecutive spaces
        processed = re.sub(r'[ \t]+', ' ', processed)
        # Squash consecutive newlines into single spacing
        processed = re.sub(r'\n+', '\n', processed)
        processed = processed.strip()
        
    return processed

# Labeled index of all 28 supported English voices
ENGLISH_VOICES: List[str] = [
    # American Female (11)
    "af_alloy", "af_aoede", "af_bella", "af_heart", "af_jessica", 
    "af_kore", "af_nicole", "af_nova", "af_river", "af_sarah", "af_sky",
    
    # American Male (9)
    "am_adam", "am_echo", "am_eric", "am_fenrir", 
    "am_liam", "am_michael", "am_onyx", "am_puck", "am_santa",
    
    # British Female (4)
    "bf_alice", "bf_emma", "bf_isabella", "bf_lily",
    
    # British Male (4)
    "bm_daniel", "bm_fable", "bm_george", "bm_lewis"
]

# Paths relative to the active folder
AUDIO_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_FILE = os.path.join(AUDIO_DIR, "kokoro-v1.0.int8.onnx")
VOICES_FILE = os.path.join(AUDIO_DIR, "voices-v1.0.bin")
CACHE_FILE = os.path.join(AUDIO_DIR, ".last_used_dir.txt")

def get_last_used_dir() -> str:
    """Reads the persistently stored last-used output directory or returns the default AUDIO_DIR."""
    try:
        if os.path.exists(CACHE_FILE):
            with open(CACHE_FILE, "r") as f:
                path = f.read().strip()
                if os.path.isdir(path):
                    return path
    except Exception:
        pass
    return AUDIO_DIR

# Set Page Config
st.set_page_config(
    page_title="Kokoro TTS Studio",
    page_icon="🎙️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom Sleek CSS Styles
st.markdown("""
<style>
    /* Background style - Dark Blue */
    .stApp {
        background-color: #0f172a !important;
    }
    
    /* Headers - Vibrant electric blue */
    h1, h2, h3, h4, h5, h6, .stMarkdown h1, .stMarkdown h2, .stMarkdown h3 {
        color: #38bdf8 !important;
        font-family: 'Outfit', sans-serif !important;
        font-weight: 700 !important;
    }
    
    /* Input Labels and Plain text - Solid White */
    label, p, span, .stWidgetLabel>div, .stMarkdown p, .stMarkdown li, div[data-testid="stMarkdownContainer"] p {
        color: #ffffff !important;
        font-weight: 500 !important;
    }
    
    /* Generate button - Vibrant Solid Red */
    .stButton>button {
        background-color: #ff0000 !important;
        background: linear-gradient(135deg, #ff0000 0%, #cc0000 100%) !important;
        color: #ffffff !important;
        border: 2px solid #ff3333 !important;
        padding: 10px 24px !important;
        font-weight: bold !important;
        border-radius: 8px !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 4px 15px rgba(255, 0, 0, 0.4) !important;
    }
    .stButton>button:hover {
        transform: scale(1.03) !important;
        background: #ff3333 !important;
        box-shadow: 0 6px 20px rgba(255, 51, 51, 0.6) !important;
    }
    
    /* Metric boxes formatting - Blue values, white labels */
    div[data-testid="stMetricValue"] {
        color: #0088ff !important;
        font-size: 2.2rem !important;
        font-weight: 700 !important;
    }
    div[data-testid="stMetricLabel"] {
        color: #ffffff !important;
    }
    
    /* Divider lines - Solid Red */
    hr {
        border-color: #ff0000 !important;
        border-width: 2px !important;
    }
</style>
""", unsafe_allow_html=True)

# Helper function to cache model loading for Kokoro
@st.cache_resource
def load_kokoro_engine() -> Tuple[bool, str, 'Kokoro' | None]:
    if not os.path.exists(MODEL_FILE) or not os.path.exists(VOICES_FILE):
        return False, f"Model files not found at: {MODEL_FILE} or {VOICES_FILE}. Ensure you ran synthesize_essay.py first to download them.", None
    
    try:
        from kokoro_onnx import Kokoro
        kokoro_instance = Kokoro(MODEL_FILE, VOICES_FILE)
        return True, "Success", kokoro_instance
    except Exception as e:
        return False, f"Import/Loading Error: {str(e)}", None

# Helper function to cache model loading for Supertonic
@st.cache_resource
def load_supertonic_engine() -> Tuple[bool, str, any]:
    try:
        from supertonic import TTS
        # auto_download=True dynamically fetches ONNX checkpoints and presets on first boot
        tts_instance = TTS(auto_download=True)
        return True, "Success", tts_instance
    except Exception as e:
        return False, f"Import/Loading Error: {str(e)}", None

# Sidebar / Title Section
st.title("🎙️ Local Speech Studio")
st.write("A state-of-the-art multi-engine text-to-speech platform running entirely locally and offline. Choose between Kokoro-82M or Supertonic-99M!")

# Layout Columns
col_text, col_settings = st.columns([3, 2], gap="large")

with col_text:
    st.subheader("📝 Speech Text Input Source")
    
    # Selection of input method
    input_method = st.radio(
        "Choose Speech Input Source:",
        options=["📝 Direct Text Entry", "📁 Upload Document / Enter File Path"],
        horizontal=True,
        help="Select whether to type text directly or load it from a local file / upload a document."
    )
    
    loaded_text = ""
    if input_method == "📝 Direct Text Entry":
        text_input = st.text_area(
            "Enter the text you want to synthesize:",
            value="Hello! This is a test of the local text to speech engine. <breath> I can add realistic pauses <laugh> and show natural emotion <sigh> completely on-device!",
            height=240,
            placeholder="Type or paste your text here..."
        )
    else:
        # File uploader and file path inputs
        col_up_1, col_up_2 = st.columns(2)
        with col_up_1:
            uploaded_file = st.file_uploader("Upload Text Document (.txt, .md):", type=["txt", "md"])
        with col_up_2:
            local_file_path = st.text_input("Or enter absolute local file path:", placeholder="/home/vin/book.txt")
            
        if uploaded_file is not None:
            try:
                loaded_text = robust_decode(uploaded_file.read())
            except Exception as e:
                st.error(f"❌ Error reading uploaded file: {e}")
        elif local_file_path.strip():
            file_path_val = local_file_path.strip()
            if os.path.exists(file_path_val) and os.path.isfile(file_path_val):
                try:
                    with open(file_path_val, "rb") as f:
                        loaded_text = robust_decode(f.read())
                except Exception as e:
                    st.error(f"❌ Error reading file at {file_path_val}: {e}")
            else:
                st.warning("⚠️ Entered file path does not exist or is not a file.")
                
        text_input = st.text_area(
            "Loaded Document Content (You can modify this before synthesis):",
            value=loaded_text,
            height=240,
            placeholder="Upload a file or enter a valid file path above to load text content..."
        )
        
    # Text Preprocessing & Formatting expander
    with st.expander("🧹 Text Preprocessing & Formatting Options (Favorable to TTS Engine)", expanded=True):
        st.markdown("<small style='color:#94a3b8;'>Configure filters to optimize text reading performance, remove markdown noise, and prevent G2P tokenizer crashes.</small>", unsafe_allow_html=True)
        col_f1, col_f2 = st.columns(2)
        with col_f1:
            opt_strip_md = st.checkbox("Strip Markdown Syntax", value=True, help="Removes headers (#), lists, bullets, bold (**), italics, links, and code blocks so the engine doesn't read symbols literally.")
            opt_norm_space = st.checkbox("Normalize Whitespace & Paragraphs", value=True, help="Trims extra spaces and replaces multiple consecutive blank lines with single paragraph separations.")
        with col_f2:
            opt_expand_abbr = st.checkbox("Expand Common Abbreviations", value=False, help="Expands common abbreviations (e.g. Dr. -> Doctor, Mr. -> Mister, etc.) to improve pacing and pronunciation.")
            opt_preserve_tags = st.checkbox("Preserve Valid Emotional Tags", value=True, help="Preserves valid Supertonic emotional tags (<laugh>, <breath>, <sigh>) while stripping other arbitrary HTML/XML tags.")
    
    st.subheader("📂 Output Storage & Format Configuration")
    
    # Storage Directory selector
    output_dir = st.text_input(
        "Destination Directory:", 
        value=get_last_used_dir(),
        help="The full system directory path where the audio files will be stored."
    )
    
    col_file, col_format = st.columns([2, 1])
    with col_file:
        base_filename = st.text_input(
            "Base File Name (without extension):", 
            value="synthesized_speech",
            help="The output filename without any extension."
        )
    with col_format:
        target_format = st.selectbox(
            "Audio Format:",
            options=["WAV (.wav)", "MP3 (.mp3)", "FLAC (.flac)", "OGG (.ogg)", "M4A (.m4a)"],
            index=4,
            help="The format of the generated file. High-quality master WAV is compiled and then converted using FFmpeg."
        )

with col_settings:
    st.subheader("⚙️ Voice & Engine Configuration")
    
    engine = st.selectbox(
        "Select Model Engine:",
        options=["Kokoro-82M (ONNX)", "Supertonic-99M (ONNX)"],
        help="Kokoro-82M is English-focused and supports style blending. Supertonic-99M is multilingual (31 languages) and supports inline tags (<laugh>, <breath>, <sigh>)!"
    )
    
    if engine == "Kokoro-82M (ONNX)":
        mode = st.radio(
            "Synthesis Mode:",
            options=["Single Voice", "Voice Blender (Mixer)"],
            help="Single Voice uses standard pre-trained voice styles. Voice Blender mathematically interpolates two styles together!"
        )
        
        if mode == "Single Voice":
            selected_voice = st.selectbox(
                "Select Voice Style:",
                options=ENGLISH_VOICES,
                index=ENGLISH_VOICES.index("af_heart") if "af_heart" in ENGLISH_VOICES else 0
            )
        else:
            st.info("🧪 **Voice Blender Laboratory**\nMix two voice embeddings together. You can blend an American female voice with a British male voice to create a unique third voice!")
            col_v1, col_v2 = st.columns(2)
            with col_v1:
                voice_a = st.selectbox("Voice A (Source):", options=ENGLISH_VOICES, index=0)
            with col_v2:
                voice_b = st.selectbox("Voice B (Target):", options=ENGLISH_VOICES, index=11)
                
            ratio = st.slider(
                "Blend Ratio (Weight of Voice B):",
                min_value=0.0,
                max_value=1.0,
                value=0.5,
                step=0.05,
                help="0.0 means 100% Voice A. 1.0 means 100% Voice B. 0.5 means a perfect 50/50 mathematical blend!"
            )
            
        speed = st.slider("Speech Speed Rate:", min_value=0.5, max_value=2.0, value=1.0, step=0.1)
        
    else:
        # Supertonic controls
        selected_voice = st.selectbox(
            "Select Voice Style Preset:",
            options=["M1", "M2", "M3", "M4", "M5", "F1", "F2", "F3", "F4", "F5"],
            index=0,
            help="M1-M5 represent Male styles. F1-F5 represent Female styles."
        )
        
        SUPERTONIC_LANGUAGES = {
            "na": "Language Agnostic (Auto-Detect)",
            "en": "English (en)",
            "es": "Spanish (es)",
            "fr": "French (fr)",
            "de": "German (de)",
            "ja": "Japanese (ja)",
            "ko": "Korean (ko)",
            "ar": "Arabic (ar)",
            "bg": "Bulgarian (bg)",
            "hr": "Croatian (hr)",
            "cs": "Czech (cs)",
            "da": "Danish (da)",
            "nl": "Dutch (nl)",
            "et": "Estonian (et)",
            "fi": "Finnish (fi)",
            "el": "Greek (el)",
            "hi": "Hindi (hi)",
            "hu": "Hungarian (hu)",
            "id": "Indonesian (id)",
            "it": "Italian (it)",
            "lv": "Latvian (lv)",
            "lt": "Lithuanian (lt)",
            "pl": "Polish (pl)",
            "pt": "Portuguese (pt)",
            "ro": "Romanian (ro)",
            "ru": "Russian (ru)",
            "sk": "Slovak (sk)",
            "sl": "Slovenian (sl)",
            "sv": "Swedish (sv)",
            "tr": "Turkish (tr)",
            "uk": "Ukrainian (uk)",
            "vi": "Vietnamese (vi)"
        }
        
        selected_lang_name = st.selectbox(
            "Select Synthesis Language:",
            options=list(SUPERTONIC_LANGUAGES.values()),
            index=1, # Default to English
            help="Select the exact target language, or 'Language Agnostic' to let Supertonic analyze and synthesize language-independently."
        )
        selected_lang = [k for k, v in SUPERTONIC_LANGUAGES.items() if v == selected_lang_name][0]
        
        total_steps = st.slider(
            "Quality (Total Steps):",
            min_value=5,
            max_value=12,
            value=8,
            help="Fewer steps are faster. More steps result in higher audio resolution and synthesis quality (Default is 8)."
        )
        
        speed = st.slider(
            "Speech Speed Rate:",
            min_value=0.7,
            max_value=2.0,
            value=1.0,
            step=0.05
        )
        
        st.info("🎭 **Expression Tags Laboratory**\nSupertonic parses emotional and physical inline tags inside your text!\n*   `<laugh>` - inserts realistic laughing pauses\n*   `<breath>` - inserts realistic breathing sounds\n*   `<sigh>` - inserts natural sighing sounds")

# Action Buttons
st.markdown("---")
btn_col_1, btn_col_2 = st.columns([1, 4])

with btn_col_1:
    generate_btn = st.button("🚀 Generate Audio", use_container_width=True)

with btn_col_2:
    status_placeholder = st.empty()

# Handle Audio Generation
if generate_btn:
    if not text_input.strip():
        status_placeholder.warning("⚠️ Input text cannot be empty!")
    elif not output_dir.strip():
        status_placeholder.warning("⚠️ Target directory path cannot be empty!")
    elif not base_filename.strip():
        status_placeholder.warning("⚠️ Output file name cannot be empty!")
    else:
        # Preprocess text before synthesis according to active options
        processed_text = preprocess_tts_text(
            text_input,
            strip_markdown=opt_strip_md,
            normalize_whitespace=opt_norm_space,
            expand_abbreviations=opt_expand_abbr,
            preserve_valid_tags=opt_preserve_tags
        )
        
        if not processed_text.strip():
            status_placeholder.warning("⚠️ The preprocessed text is empty! Please verify your text content and filters.")
            st.stop()
        # Create output directory if it does not exist
        try:
            os.makedirs(output_dir, exist_ok=True)
        except Exception as dir_err:
            status_placeholder.error(f"❌ Failed to create target directory: {dir_err}")
            st.stop()
            
        status_placeholder.info("⏳ Initializing synthesizer...")
        
        # Parse the chosen format extension
        ext = target_format.split("(")[-1].replace(")", "").strip()
        
        # Paths configurations
        master_wav_path = os.path.join(output_dir, f"{base_filename}_master.wav")
        final_output_path = os.path.join(output_dir, f"{base_filename}{ext}")
        
        # Track execution time
        start_time = time.time()
        
        try:
            if engine == "Kokoro-82M (ONNX)":
                kokoro_success, kokoro_msg, kokoro_instance = load_kokoro_engine()
                if not kokoro_success:
                    status_placeholder.error(kokoro_msg)
                    st.stop()
                    
                # Handle Single vs Mixed Voice Style
                if mode == "Single Voice":
                    voice_style = selected_voice
                    # Route accent prefix
                    lang_code = "en-us" if selected_voice.startswith("a") else "en-gb"
                else:
                    # Retrieve individual style numpy arrays
                    style_a = kokoro_instance.get_voice_style(voice_a)
                    style_b = kokoro_instance.get_voice_style(voice_b)
                    # Linear interpolation blending
                    voice_style = (style_a * (1.0 - ratio)) + (style_b * ratio)
                    # Primary accent determines default G2P
                    lang_code = "en-us" if voice_a.startswith("a") else "en-gb"
                
                # Split text into manageable chunks safely to handle long inputs / books
                text_chunks = split_text_into_chunks(processed_text, max_chunk_len=25000)
                num_chunks = len(text_chunks)
                all_samples = []
                sample_rate = 24000
                
                for idx, chunk in enumerate(text_chunks):
                    status_placeholder.info(f"🎙️ **Kokoro Engine Synthesis**\nGenerating speech chunk **{idx + 1} of {num_chunks}** ({len(chunk)} characters)...")
                    chunk_samples, chunk_sr = kokoro_instance.create(
                        chunk, 
                        voice=voice_style, 
                        speed=speed, 
                        lang=lang_code
                    )
                    if chunk_samples is not None:
                        all_samples.append(chunk_samples)
                        sample_rate = chunk_sr
                
                if not all_samples:
                    raise ValueError("Kokoro synthesis returned empty waveform. Please verify your input text content.")
                
                # Seamlessly concatenate wave segments
                samples = np.concatenate(all_samples)
                
                # Save master WAV
                sf.write(master_wav_path, samples, sample_rate)
                audio_duration = len(samples) / sample_rate
                
            else:
                # Supertonic-99M Synthesis Path
                status_placeholder.info("📥 **Initializing Supertonic...**\n(On first boot, this will download approximately 400MB of high-fidelity ONNX model assets and preset voices from Hugging Face Hub. Please wait patiently...)")
                
                supertonic_success, supertonic_msg, supertonic_instance = load_supertonic_engine()
                if not supertonic_success:
                    status_placeholder.error(f"❌ Failed to load Supertonic: {supertonic_msg}")
                    st.stop()
                    
                status_placeholder.info("🎙️ Loading voice preset style...")
                style = supertonic_instance.get_voice_style(voice_name=selected_voice)
                
                # Split text into manageable chunks safely to handle long inputs / books within engine limits
                text_chunks = split_text_into_chunks(processed_text, max_chunk_len=40000)
                num_chunks = len(text_chunks)
                all_samples_2d = []
                audio_duration = 0.0
                
                for idx, chunk in enumerate(text_chunks):
                    status_placeholder.info(f"🎙️ **Supertonic Engine Synthesis**\nGenerating speech chunk **{idx + 1} of {num_chunks}** ({len(chunk)} characters)...")
                    chunk_samples_2d, chunk_dur_arr = supertonic_instance.synthesize(
                        text=chunk,
                        lang=selected_lang,
                        voice_style=style,
                        total_steps=total_steps,
                        speed=speed
                    )
                    if chunk_samples_2d is not None:
                        all_samples_2d.append(chunk_samples_2d)
                        audio_duration += float(chunk_dur_arr[0])
                
                if not all_samples_2d:
                    raise ValueError("Supertonic synthesis returned empty waveform. Please verify your input text content.")
                
                # Seamlessly concatenate wave segments along the sample dimension (axis=1)
                samples_2d = np.concatenate(all_samples_2d, axis=1)
                samples = samples_2d.squeeze()
                sample_rate = 44100
                supertonic_instance.save_audio(samples_2d, master_wav_path)
            
            # Audio conversion triggers using FFmpeg
            if ext != ".wav":
                status_placeholder.info(f"🔄 Converting audio to {ext.upper()} using FFmpeg...")
                
                # Setup FFmpeg command lines
                if ext == ".mp3":
                    cmd = ["ffmpeg", "-y", "-i", master_wav_path, "-codec:a", "libmp3lame", "-q:a", "2", final_output_path]
                elif ext == ".flac":
                    cmd = ["ffmpeg", "-y", "-i", master_wav_path, "-codec:a", "flac", final_output_path]
                elif ext == ".ogg":
                    cmd = ["ffmpeg", "-y", "-i", master_wav_path, "-codec:a", "libvorbis", "-q:a", "4", final_output_path]
                elif ext == ".m4a":
                    cmd = ["ffmpeg", "-y", "-i", master_wav_path, "-codec:a", "aac", "-b:a", "192k", final_output_path]
                else:
                    cmd = ["ffmpeg", "-y", "-i", master_wav_path, final_output_path]
                
                # Execute Conversion
                result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=True)
                
                # Clean up temporary master WAV
                if os.path.exists(master_wav_path):
                    os.remove(master_wav_path)
            else:
                # If WAV is selected, move the master WAV directly
                if os.path.exists(final_output_path):
                    os.remove(final_output_path)
                os.rename(master_wav_path, final_output_path)
                
            elapsed_time = time.time() - start_time
            realtime_factor = audio_duration / elapsed_time if elapsed_time > 0 else 0
            
            status_placeholder.success(f"✨ **Success!** Speech synthesized and stored in **{elapsed_time:.2f} seconds**.")
            
            # Save the last used directory path persistently
            try:
                with open(CACHE_FILE, "w") as f:
                    f.write(output_dir.strip())
            except Exception:
                pass
            
            # Inject a hidden autoplay audio tag to play a premium chime sound client-side
            try:
                chime_b64 = generate_chime_b64()
                st.markdown(
                    f'<audio autoplay style="display:none;"><source src="data:audio/wav;base64,{chime_b64}" type="audio/wav"></audio>',
                    unsafe_allow_html=True
                )
            except Exception:
                pass  # Fail silently to guarantee core synthesis pipeline safety
            
            # Display player
            st.subheader("🔊 Synthesized Speech Output")
            audio_bytes = open(final_output_path, "rb").read()
            
            # Determine appropriate player MIME type
            mime_type = f"audio/{ext.replace('.', '')}"
            if ext == ".m4a":
                mime_type = "audio/mp4"
            st.audio(audio_bytes, format=mime_type)
            
            # Details / Metrics
            m_col1, m_col2, m_col3 = st.columns(3)
            with m_col1:
                st.metric("Synthesized Audio Duration", f"{audio_duration:.2f}s")
            with m_col2:
                st.metric("Computation Wait Time", f"{elapsed_time:.2f}s")
            with m_col3:
                st.metric("Inference Engine Performance", f"{realtime_factor:.1f}x Real-time")
                
            st.markdown(f"💾 **Output File Location**: `{final_output_path}`")
            
        except Exception as e:
            status_placeholder.error(f"❌ Synthesis Error: {str(e)}")
            st.exception(e)
