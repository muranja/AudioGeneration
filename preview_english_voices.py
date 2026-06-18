import os
import sys
from typing import List
import soundfile as sf

# Complete list of 28 American ('af', 'am') and British ('bf', 'bm') English voices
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

MODEL_FILE = "kokoro-v1.0.int8.onnx"
VOICES_FILE = "voices-v1.0.bin"
PREVIEWS_DIR = "english_previews"

class KokoroEnglishPreviewer:
    def __init__(self) -> None:
        """Initializes the preview generator and sets up output directory."""
        if not os.path.exists(MODEL_FILE) or not os.path.exists(VOICES_FILE):
            raise FileNotFoundError(
                f"Required model files '{MODEL_FILE}' or '{VOICES_FILE}' not found. "
                f"Please run synthesize_essay.py first to download them."
            )
            
        try:
            from kokoro_onnx import Kokoro
            self.kokoro = Kokoro(MODEL_FILE, VOICES_FILE)
            print("Kokoro ONNX engine initialized successfully.")
        except ImportError as err:
            raise ImportError("Please run: pip install kokoro-onnx") from err

        os.makedirs(PREVIEWS_DIR, exist_ok=True)

    def generate_previews(self) -> None:
        """Generates a separate WAV file preview for all 28 English voices."""
        print(f"Beginning generation of {len(ENGLISH_VOICES)} English voice previews...")
        print(f"Output files will be saved in directory: '{PREVIEWS_DIR}/'\n")

        for idx, voice in enumerate(ENGLISH_VOICES):
            # Parse accent and gender prefixes for natural preview text
            accent = "American" if voice.startswith("a") else "British"
            gender = "female" if "_f_" in f"_{voice[1]}_" else "male"
            name = voice.split("_")[1].capitalize()

            preview_text = (
                f"Hello, my name is {name}. This is a preview of my {accent} {gender} voice "
                f"synthesized locally on your computer using the Kokoro text to speech engine."
            )

            target_filename = os.path.join(PREVIEWS_DIR, f"{voice}.wav")
            print(f"[{idx + 1}/{len(ENGLISH_VOICES)}] Synthesizing '{voice}' voice -> {target_filename}...")
            
            try:
                # Determine language code based on accent prefix
                lang_code = "en-us" if voice.startswith("a") else "en-gb"
                samples, sample_rate = self.kokoro.create(
                    preview_text, 
                    voice=voice, 
                    speed=1.0, 
                    lang=lang_code
                )
                sf.write(target_filename, samples, sample_rate)
            except Exception as e:
                print(f"Error generating preview for {voice}: {e}", file=sys.stderr)

        print(f"\nSUCCESS: All previews generated successfully under '{PREVIEWS_DIR}/'!")

if __name__ == "__main__":
    try:
        previewer = KokoroEnglishPreviewer()
        previewer.generate_previews()
    except Exception as err:
        print(f"Initialization Error: {err}", file=sys.stderr)
        sys.exit(1)
