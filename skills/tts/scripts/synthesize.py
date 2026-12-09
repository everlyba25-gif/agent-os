#!/usr/bin/env python3
"""
synthesize.py — Multi-language Text-to-Speech using Edge-TTS.
Produces audio files (.mp3 or .wav) from text, text files (.txt, .md), or JSON segments.

Supports:
- Multi-language with automatic voice selection (vi, en, ja, zh, fr, de, es, ko, etc.)
- Plain text / Markdown chunking for natural narration
- Timestamped segments alignment for video dubbing
- Rate, volume, and gender customization
"""

import argparse
import asyncio
import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import threading
import time
import wave
from pathlib import Path

# Path utility import
try:
    from _path_utils import ensure_output_dir, get_project_root, get_temp_dir, read_document_text
except ImportError:
    try:
        from skills.tts.scripts._path_utils import ensure_output_dir, get_project_root, get_temp_dir, read_document_text
    except ImportError:
        def read_document_text(p):
            with open(p, "r", encoding="utf-8", errors="replace") as f:
                return f.read()

        def get_project_root():
            return os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))

        def get_temp_dir():
            return os.path.join(get_project_root(), "temp")

        def ensure_output_dir(p):
            os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
            return p

# Load environment configuration (.env)
try:
    from dotenv import load_dotenv
    _env_file = os.path.join(get_project_root(), ".env")
    if os.path.isfile(_env_file):
        load_dotenv(_env_file, override=False)
    else:
        load_dotenv()
except Exception:
    pass

# Curated default neural voices
DEFAULT_VOICES = {
    "vi": {"female": "vi-VN-HoaiMyNeural", "male": "vi-VN-NamMinhNeural"},
    "vi-vn": {"female": "vi-VN-HoaiMyNeural", "male": "vi-VN-NamMinhNeural"},
    "en": {"female": "en-US-JennyNeural", "male": "en-US-GuyNeural"},
    "en-us": {"female": "en-US-JennyNeural", "male": "en-US-GuyNeural"},
    "en-gb": {"female": "en-GB-SoniaNeural", "male": "en-GB-RyanNeural"},
    "fr": {"female": "fr-FR-DeniseNeural", "male": "fr-FR-HenriNeural"},
    "fr-fr": {"female": "fr-FR-DeniseNeural", "male": "fr-FR-HenriNeural"},
    "es": {"female": "es-ES-ElviraNeural", "male": "es-ES-AlvaroNeural"},
    "es-es": {"female": "es-ES-ElviraNeural", "male": "es-ES-AlvaroNeural"},
    "ja": {"female": "ja-JP-NanamiNeural", "male": "ja-JP-KeitaNeural"},
    "ja-jp": {"female": "ja-JP-NanamiNeural", "male": "ja-JP-KeitaNeural"},
    "zh": {"female": "zh-CN-XiaoxiaoNeural", "male": "zh-CN-YunxiNeural"},
    "zh-cn": {"female": "zh-CN-XiaoxiaoNeural", "male": "zh-CN-YunxiNeural"},
    "de": {"female": "de-DE-KatjaNeural", "male": "de-DE-ConradNeural"},
    "de-de": {"female": "de-DE-KatjaNeural", "male": "de-DE-ConradNeural"},
    "ko": {"female": "ko-KR-SunHiNeural", "male": "ko-KR-InJoonNeural"},
    "ko-kr": {"female": "ko-KR-SunHiNeural", "male": "ko-KR-InJoonNeural"},
    "ru": {"female": "ru-RU-SvetlanaNeural", "male": "ru-RU-DmitryNeural"},
    "ru-ru": {"female": "ru-RU-SvetlanaNeural", "male": "ru-RU-DmitryNeural"},
    "pt": {"female": "pt-BR-FranciscaNeural", "male": "pt-BR-AntonioNeural"},
    "pt-br": {"female": "pt-BR-FranciscaNeural", "male": "pt-BR-AntonioNeural"},
    "it": {"female": "it-IT-ElsaNeural", "male": "it-IT-DiegoNeural"},
    "it-it": {"female": "it-IT-ElsaNeural", "male": "it-IT-DiegoNeural"},
}


async def resolve_voice(language: str, gender: str = "female", requested_voice: str = None) -> str:
    """Resolve the best Edge-TTS voice based on voice override or language + gender."""
    if requested_voice:
        return requested_voice

    lang_key = (language or "vi").strip().lower()
    gender_key = (gender or "female").strip().lower()
    if gender_key not in ("female", "male"):
        gender_key = "female"

    if lang_key in DEFAULT_VOICES:
        return DEFAULT_VOICES[lang_key].get(gender_key, DEFAULT_VOICES[lang_key]["female"])

    # Fallback: search dynamically in edge_tts voices
    try:
        import edge_tts
        voices = await edge_tts.list_voices()
        matching = [
            v["ShortName"] for v in voices
            if v["Locale"].lower().startswith(lang_key)
            and (gender_key == "female" and "Female" in v.get("Gender", ""))
        ]
        if not matching:
            matching = [v["ShortName"] for v in voices if v["Locale"].lower().startswith(lang_key)]
        if matching:
            return matching[0]
    except Exception:
        pass

    # Default fallback
    return "en-US-JennyNeural" if lang_key.startswith("en") else "vi-VN-HoaiMyNeural"


def is_macos_say_available() -> bool:
    """Check if macOS native 'say' command is available."""
    return sys.platform == "darwin" and shutil.which("say") is not None


def is_system_speech_available() -> bool:
    """Check if native OS speech synthesizer is available (macOS say, Windows PowerShell, Linux espeak)."""
    if sys.platform == "darwin":
        return shutil.which("say") is not None
    elif sys.platform == "win32":
        return True
    elif sys.platform.startswith("linux"):
        return shutil.which("spd-say") is not None or shutil.which("espeak-ng") is not None or shutil.which("espeak") is not None
    return False


def macos_resolve_voice(language: str, gender: str = "female") -> str:
    """Resolve available macOS speech voice for the requested language."""
    lang = (language or "vi").strip().lower()
    if lang.startswith("vi"):
        return "Linh"
    elif lang.startswith("en"):
        return "Samantha" if gender == "female" else "Alex"
    elif lang.startswith("ja"):
        return "Kyoko" if gender == "female" else "Otoya"
    elif lang.startswith("fr"):
        return "Aurelie" if gender == "female" else "Thomas"
    elif lang.startswith("zh"):
        return "Tingting"
    return "Linh" if lang.startswith("vi") else "Samantha"


def system_resolve_voice(language: str, gender: str = "female") -> str:
    """Resolve available OS native speech voice based on the current platform."""
    if sys.platform == "darwin":
        return macos_resolve_voice(language, gender)
    elif sys.platform == "win32":
        lang = (language or "vi").strip().lower()
        if lang.startswith("vi"):
            return "An" if gender == "female" else "Nam"
        return "Zira" if gender == "female" else "David"
    else:
        lang = (language or "vi").strip().lower()
        return "vi" if lang.startswith("vi") else "en"


def macos_tts_segment(text: str, voice: str, output_path: str) -> bool:
    """Generate audio locally using macOS built-in speech engine (100% offline)."""
    if not is_macos_say_available():
        return False

    clean_text = text.strip()
    if not clean_text:
        return False

    aiff_tmp = output_path + f".{os.getpid()}_{time.time_ns()}.aiff"
    cmd = ["say", "-v", voice, "-o", aiff_tmp, clean_text]
    try:
        res = subprocess.run(cmd, capture_output=True, text=True)
        if res.returncode == 0 and os.path.exists(aiff_tmp) and os.path.getsize(aiff_tmp) > 0:
            if output_path.lower().endswith(".mp3"):
                conv_cmd = ["ffmpeg", "-y", "-i", aiff_tmp, "-codec:a", "libmp3lame", "-b:a", "192k", output_path]
            else:
                conv_cmd = ["ffmpeg", "-y", "-i", aiff_tmp, "-acodec", "pcm_s16le", "-ar", "24000", "-ac", "1", output_path]
            subprocess.run(conv_cmd, capture_output=True, text=True)
            return os.path.exists(output_path) and os.path.getsize(output_path) > 0
    except Exception as e:
        print(f"    → Warning: macOS local TTS failed: {e}", file=sys.stderr, flush=True)
    finally:
        if os.path.exists(aiff_tmp):
            try:
                os.remove(aiff_tmp)
            except Exception:
                pass
    return False


def system_tts_segment(text: str, voice: str, output_path: str) -> bool:
    """
    Generate audio locally using OS native speech synthesizer (cross-platform OS fallback).
    - macOS: 'say'
    - Windows: PowerShell System.Speech.Synthesis
    - Linux: 'espeak-ng' or 'spd-say'
    """
    clean_text = text.strip()
    if not clean_text:
        return False

    # 1. macOS
    if sys.platform == "darwin":
        return macos_tts_segment(clean_text, voice or macos_resolve_voice("vi"), output_path)

    # 2. Windows
    if sys.platform == "win32":
        wav_tmp = output_path + f".{os.getpid()}_{time.time_ns()}.wav"
        safe_t = clean_text.replace("'", "''")
        ps = f"Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.SetOutputToWaveFile('{wav_tmp}'); $s.Speak('{safe_t}'); $s.Dispose();"
        try:
            res = subprocess.run(["powershell", "-NoProfile", "-Command", ps], capture_output=True, text=True)
            if res.returncode == 0 and os.path.exists(wav_tmp) and os.path.getsize(wav_tmp) > 0:
                if output_path.lower().endswith(".mp3"):
                    subprocess.run(["ffmpeg", "-y", "-i", wav_tmp, "-codec:a", "libmp3lame", "-b:a", "192k", output_path], capture_output=True)
                else:
                    shutil.copyfile(wav_tmp, output_path)
                return os.path.exists(output_path) and os.path.getsize(output_path) > 0
        except Exception as e:
            print(f"    → Warning: Windows system TTS failed: {e}", file=sys.stderr, flush=True)
        finally:
            if os.path.exists(wav_tmp):
                try:
                    os.remove(wav_tmp)
                except Exception:
                    pass
        return False

    # 3. Linux
    if sys.platform.startswith("linux"):
        for bin_name in ["espeak-ng", "espeak"]:
            if shutil.which(bin_name) is not None:
                wav_tmp = output_path + f".{os.getpid()}_{time.time_ns()}.wav"
                cmd = [bin_name, "-v", voice or "vi", "-w", wav_tmp, clean_text]
                try:
                    res = subprocess.run(cmd, capture_output=True, text=True)
                    if res.returncode == 0 and os.path.exists(wav_tmp) and os.path.getsize(wav_tmp) > 0:
                        if output_path.lower().endswith(".mp3"):
                            subprocess.run(["ffmpeg", "-y", "-i", wav_tmp, "-codec:a", "libmp3lame", "-b:a", "192k", output_path], capture_output=True)
                        else:
                            shutil.copyfile(wav_tmp, output_path)
                        return os.path.exists(output_path) and os.path.getsize(output_path) > 0
                except Exception as e:
                    print(f"    → Warning: Linux system TTS failed: {e}", file=sys.stderr, flush=True)
                finally:
                    if os.path.exists(wav_tmp):
                        try:
                            os.remove(wav_tmp)
                        except Exception:
                            pass

    return False


# ---------------------------------------------------------------------------
# Piper TTS (Cross-Platform Local AI Neural Model: Linux, macOS, Windows)
# ---------------------------------------------------------------------------

_PIPER_VOICE_CACHE = {}


def is_piper_available() -> bool:
    """Check if piper-tts python package or binary is available."""
    try:
        import piper  # noqa: F401
        return True
    except ImportError:
        return shutil.which("piper") is not None


def get_piper_models_dir() -> str:
    """Get the directory where Piper ONNX models are stored."""
    project_root = get_project_root()
    local_models = os.path.join(project_root, "skills", "tts", "models", "piper")
    if os.path.isdir(local_models):
        return local_models
    fallback_user = os.path.expanduser("~/.local/share/piper")
    if os.path.isdir(fallback_user):
        return fallback_user
    return local_models


def resolve_piper_model(language: str, voice_override: str = "") -> tuple:
    """
    Resolve Piper ONNX model and config paths. Cross-platform (Linux/macOS/Windows).
    Returns (model_path, config_path).
    """
    models_dir = get_piper_models_dir()
    lang = (language or "vi").strip().lower()

    # 1. Direct file path
    if voice_override and os.path.isfile(voice_override):
        onnx = voice_override if voice_override.endswith(".onnx") else voice_override.replace(".json", "")
        cfg = onnx + ".json"
        return onnx, cfg

    # 2. Specific named model in models_dir
    if voice_override:
        cand_name = voice_override if voice_override.endswith(".onnx") else f"{voice_override}.onnx"
        cand_onnx = os.path.join(models_dir, cand_name)
        cand_json = cand_onnx + ".json"
        if os.path.isfile(cand_onnx):
            return cand_onnx, cand_json

    # 3. Default models by language
    if lang.startswith("vi"):
        # Prioritize vais1000-medium (higher fidelity), then 25hours_single-low, then vivos-x_low
        preferred = ["vi_VN-vais1000-medium", "vi_VN-25hours_single-low", "vi_VN-vivos-x_low"]
        for p in preferred:
            m = os.path.join(models_dir, f"{p}.onnx")
            j = os.path.join(models_dir, f"{p}.onnx.json")
            if os.path.isfile(m):
                return m, j

    if lang.startswith("en"):
        preferred = ["en_US-lessac-medium", "en_US-amy-low"]
        for p in preferred:
            m = os.path.join(models_dir, f"{p}.onnx")
            j = os.path.join(models_dir, f"{p}.onnx.json")
            if os.path.isfile(m):
                return m, j

    # 4. Search directory for any matching onnx
    if os.path.isdir(models_dir):
        for f in sorted(os.listdir(models_dir)):
            if f.endswith(".onnx") and (lang[:2] in f.lower() or not lang):
                m = os.path.join(models_dir, f)
                return m, m + ".json"

    return "", ""


_piper_synth_lock = threading.Lock()


def get_cached_piper_voice(model_path: str, config_path: str = None):
    """Load and cache PiperVoice instance in memory with capped ONNX CPU threads to yield system resources."""
    if model_path not in _PIPER_VOICE_CACHE:
        try:
            import json
            import onnxruntime
            from piper import PiperVoice, PiperConfig
            cfg = config_path if config_path and os.path.isfile(config_path) else f"{model_path}.json"
            if os.path.isfile(cfg):
                with open(cfg, "r", encoding="utf-8") as f:
                    cfg_dict = json.load(f)
                opts = onnxruntime.SessionOptions()
                # Yield CPU resources: restrict ONNX threads per worker to 1
                opts.intra_op_num_threads = 1
                opts.inter_op_num_threads = 1
                sess = onnxruntime.InferenceSession(
                    model_path,
                    sess_options=opts,
                    providers=["CPUExecutionProvider"]
                )
                _PIPER_VOICE_CACHE[model_path] = PiperVoice(
                    config=PiperConfig.from_dict(cfg_dict),
                    session=sess
                )
            else:
                _PIPER_VOICE_CACHE[model_path] = PiperVoice.load(model_path, None)
        except Exception:
            from piper import PiperVoice
            cfg = config_path if config_path and os.path.isfile(config_path) else f"{model_path}.json"
            _PIPER_VOICE_CACHE[model_path] = PiperVoice.load(model_path, cfg if os.path.isfile(cfg) else None)
    return _PIPER_VOICE_CACHE[model_path]


def piper_tts_segment(text: str, model_path: str, config_path: str, output_path: str) -> bool:
    """
    Generate audio locally using Piper TTS (cross-platform, Linux/macOS/Windows, 100% offline).
    Thread-safe and resource-throttled.
    """
    clean_text = text.strip()
    if not clean_text or not model_path or not os.path.isfile(model_path):
        return False

    wav_tmp = output_path + f".{os.getpid()}_{time.time_ns()}.wav"
    try:
        voice = get_cached_piper_voice(model_path, config_path)
        with _piper_synth_lock:
            with wave.open(wav_tmp, "wb") as wav_file:
                voice.synthesize_wav(clean_text, wav_file)

        if os.path.exists(wav_tmp) and os.path.getsize(wav_tmp) > 0:
            if output_path.lower().endswith(".mp3"):
                conv_cmd = ["ffmpeg", "-y", "-i", wav_tmp, "-codec:a", "libmp3lame", "-b:a", "192k", output_path]
                subprocess.run(conv_cmd, capture_output=True, text=True)
            else:
                shutil.copyfile(wav_tmp, output_path)
            return os.path.exists(output_path) and os.path.getsize(output_path) > 0
    except Exception as e:
        print(f"    → Warning: Piper TTS failed: {e}", file=sys.stderr, flush=True)
    finally:
        if os.path.exists(wav_tmp):
            try:
                os.remove(wav_tmp)
            except Exception:
                pass
    return False


def resolve_tts_engine(requested_engine: str = "auto", language: str = "vi") -> str:
    """
    Resolve effective TTS engine based on:
    1. CLI argument (if explicitly provided and not 'auto' or template placeholder)
    2. Environment variable TTS_ENGINE from .env or os.environ ('auto', 'local'/'piper', 'system'/'os', 'edge'/'online')
    3. Auto-detection:
       - If Piper local model exists for the requested language -> 'piper' (ultra-fast, 100% offline)
       - Else -> 'edge' (cloud neural, with runtime fallback to OS native voice)
    """
    raw = (requested_engine or "").strip().lower()
    if raw.startswith("{") or raw in ("none", "default", "", "auto"):
        raw = "auto"

    # If caller explicitly passed a concrete engine via CLI argument
    if raw in ("piper", "local"):
        return "piper"
    if raw in ("system", "os", "macos"):
        return "system"
    if raw in ("edge", "online", "cloud"):
        return "edge"

    # If 'auto', inspect environment configuration
    env_engine = os.environ.get("TTS_ENGINE", "auto").strip().lower()
    if env_engine in ("piper", "local"):
        return "piper"
    if env_engine in ("system", "os", "macos"):
        return "system"
    if env_engine in ("edge", "online", "cloud"):
        return "edge"

    # Smart Auto-Detection:
    # Check if a local Piper model exists for this language
    piper_m, _ = resolve_piper_model(language)
    if is_piper_available() and piper_m and os.path.isfile(piper_m):
        return "piper"

    # Fallback to Edge-TTS (online cloud neural)
    return "edge"


async def tts_segment(text: str, voice: str, rate: str, volume: str, output_path: str,
                      timeout: float = 90.0, engine: str = "edge",
                      piper_model: str = "", piper_config: str = "") -> bool:
    """Generate TTS audio for a single text segment. Supports edge (online) and piper/macos (offline)."""
    clean_text = text.strip()
    if not clean_text:
        return False

    # 1. Direct Piper Local Engine (Cross-platform Linux/macOS/Windows)
    if engine in ("piper", "local"):
        if is_piper_available() and piper_model and os.path.isfile(piper_model):
            if piper_tts_segment(clean_text, piper_model, piper_config, output_path):
                return True
            print("    → Warning: Piper TTS failed for segment; trying fallback engines...", file=sys.stderr, flush=True)

        if is_system_speech_available():
            local_voice = voice if voice and "Neural" not in voice else system_resolve_voice(voice)
            if system_tts_segment(clean_text, local_voice, output_path):
                return True

        # Fallback to online Edge-TTS
        try:
            import edge_tts
            online_voice = voice if "Neural" in str(voice) else ("vi-VN-HoaiMyNeural" if "vi" in str(voice).lower() else "en-US-JennyNeural")
            communicate = edge_tts.Communicate(clean_text, online_voice, rate=rate, volume=volume)
            await asyncio.wait_for(communicate.save(output_path), timeout=timeout)
            if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                return True
        except Exception:
            pass
        return False

    # 2. Direct System OS Speech Engine (macOS say, Windows PowerShell, Linux espeak)
    if engine in ("system", "os", "macos"):
        local_voice = voice if voice and "Neural" not in voice else system_resolve_voice(voice)
        if system_tts_segment(clean_text, local_voice, output_path):
            return True
        if is_piper_available() and piper_model and os.path.isfile(piper_model):
            if piper_tts_segment(clean_text, piper_model, piper_config, output_path):
                return True
        try:
            import edge_tts
            online_voice = voice if "Neural" in str(voice) else ("vi-VN-HoaiMyNeural" if "vi" in str(voice).lower() else "en-US-JennyNeural")
            communicate = edge_tts.Communicate(clean_text, online_voice, rate=rate, volume=volume)
            await asyncio.wait_for(communicate.save(output_path), timeout=timeout)
            if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                return True
        except Exception:
            pass
        return False

    # 3. Edge-TTS (Online Neural) with automatic offline fallback hierarchy
    try:
        import edge_tts
    except ImportError:
        edge_tts = None

    if edge_tts is not None:
        voices_to_try = [voice]
        if "HoaiMy" in voice and "vi-VN-NamMinhNeural" not in voices_to_try:
            voices_to_try.append("vi-VN-NamMinhNeural")
        elif "NamMinh" in voice and "vi-VN-HoaiMyNeural" not in voices_to_try:
            voices_to_try.append("vi-VN-HoaiMyNeural")
        elif "Jenny" in voice and "en-US-GuyNeural" not in voices_to_try:
            voices_to_try.append("en-US-GuyNeural")
        elif "Guy" in voice and "en-US-JennyNeural" not in voices_to_try:
            voices_to_try.append("en-US-JennyNeural")

        for current_voice in voices_to_try:
            for attempt in range(3):
                # Clean up partial or corrupted output file before attempting
                if os.path.exists(output_path):
                    try:
                        os.remove(output_path)
                    except Exception:
                        pass

                try:
                    communicate = edge_tts.Communicate(clean_text, current_voice, rate=rate, volume=volume)
                    await asyncio.wait_for(communicate.save(output_path), timeout=timeout)
                    if os.path.exists(output_path) and os.path.getsize(output_path) > 0:
                        return True
                except asyncio.TimeoutError:
                    backoff = 2.0 * (attempt + 1)
                    print(f"    → Warning: Timeout ({timeout:.0f}s) synthesizing with '{current_voice}' (attempt {attempt + 1}/3). Retrying in {backoff:.1f}s...", file=sys.stderr, flush=True)
                    await asyncio.sleep(backoff)
                except Exception as e:
                    backoff = 2.0 * (attempt + 1)
                    print(f"    → Warning: TTS attempt {attempt + 1}/3 failed for '{current_voice}': {e}. Retrying in {backoff:.1f}s...", file=sys.stderr, flush=True)
                    await asyncio.sleep(backoff)
    else:
        print("    → Notice: edge-tts is not installed; trying offline fallback engines...", file=sys.stderr, flush=True)

    # 4. Automatic offline fallback hierarchy if Edge-TTS failed:
    # Fallback 1: Piper TTS (cross-platform offline neural AI)
    if is_piper_available() and piper_model and os.path.isfile(piper_model):
        print(f"    → Notice: Online Edge-TTS failed; automatically falling back to cross-platform Piper TTS ('{os.path.basename(piper_model)}')...", file=sys.stderr, flush=True)
        return piper_tts_segment(clean_text, piper_model, piper_config, output_path)

    # Fallback 2: System OS Speech Engine
    if is_system_speech_available():
        fallback_local = system_resolve_voice("vi" if "vi" in voice.lower() else "en")
        print(f"    → Notice: Online Edge-TTS failed; falling back to System OS engine ('{fallback_local}')...", file=sys.stderr, flush=True)
        return system_tts_segment(clean_text, fallback_local, output_path)

    return False


def get_audio_duration(file_path: str) -> float:
    """Get duration of an audio file in seconds using ffprobe."""
    cmd = [
        "ffprobe", "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        file_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        return 0.0
    try:
        data = json.loads(result.stdout)
        return float(data.get("format", {}).get("duration", 0))
    except (json.JSONDecodeError, ValueError):
        return 0.0


def generate_silence_wav(duration_seconds: float, output_path: str, sample_rate: int = 24000):
    """Generate a WAV file of silence with the specified duration."""
    num_samples = int(sample_rate * duration_seconds)
    if num_samples <= 0:
        num_samples = 1

    with wave.open(output_path, 'w') as wav_file:
        wav_file.setnchannels(1)            # mono
        wav_file.setsampwidth(2)            # 16-bit
        wav_file.setframerate(sample_rate)
        silence_data = struct.pack(f'<{num_samples}h', *([0] * num_samples))
        wav_file.writeframes(silence_data)


def convert_to_wav(input_path: str, output_path: str, sample_rate: int = 24000):
    """Convert any audio file to WAV format using ffmpeg."""
    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-acodec", "pcm_s16le",
        "-ar", str(sample_rate),
        "-ac", "1",
        output_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0


def adjust_speed(input_path: str, output_path: str, speed_factor: float):
    """Adjust audio playback speed using ffmpeg atempo filter."""
    filters = []
    remaining = speed_factor
    while remaining > 2.0:
        filters.append("atempo=2.0")
        remaining /= 2.0
    while remaining < 0.5:
        filters.append("atempo=0.5")
        remaining /= 0.5
    filters.append(f"atempo={remaining:.4f}")

    filter_chain = ",".join(filters)
    cmd = [
        "ffmpeg", "-y",
        "-i", input_path,
        "-filter:a", filter_chain,
        "-acodec", "pcm_s16le",
        "-ar", "24000",
        "-ac", "1",
        output_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    return result.returncode == 0


def concat_wav_files(file_list: list, output_path: str):
    """Concatenate WAV files using ffmpeg concat demuxer."""
    list_path = output_path + ".concat.txt"
    with open(list_path, "w", encoding="utf-8") as f:
        for fp in file_list:
            safe_path = os.path.abspath(fp).replace("'", "'\\''")
            f.write(f"file '{safe_path}'\n")

    cmd = [
        "ffmpeg", "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", list_path,
        "-acodec", "pcm_s16le",
        "-ar", "24000",
        "-ac", "1",
        output_path
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if os.path.exists(list_path):
        os.remove(list_path)
    return result.returncode == 0


def clean_markdown_text(raw_text: str) -> str:
    """Clean markdown artifacts to produce clean spoken text."""
    # Remove code blocks
    text = re.sub(r'```[\s\S]*?```', '', raw_text)
    # Remove inline code
    text = re.sub(r'`([^`]+)`', r'\1', text)
    # Replace markdown links [label](url) with label
    text = re.sub(r'\[([^\]]+)\]\([^\)]+\)', r'\1', text)
    # Remove images ![alt](url)
    text = re.sub(r'!\[([^\]]*)\]\([^\)]+\)', '', text)
    # Remove horizontal rules (---, ***, ___)
    text = re.sub(r'^[-\*_]{3,}\s*$', '', text, flags=re.MULTILINE)
    # Remove headers (# ## ###)
    text = re.sub(r'^#{1,6}\s+', '', text, flags=re.MULTILINE)
    # Remove blockquotes (>)
    text = re.sub(r'^>\s+', '', text, flags=re.MULTILINE)
    # Remove bold / italic
    text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    text = re.sub(r'\*([^*]+)\*', r'\1', text)
    text = re.sub(r'__([^_]+)__', r'\1', text)
    text = re.sub(r'_([^_]+)_', r'\1', text)
    # Replace em-dashes and en-dashes with comma for natural speech pauses
    text = text.replace("—", ", ").replace("–", ", ")
    # Remove bullet markers
    text = re.sub(r'^[\*\-\+]\s+', '', text, flags=re.MULTILINE)
    text = re.sub(r'^\d+\.\s+', '', text, flags=re.MULTILINE)
    # Normalize extra whitespaces
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()


def chunk_text(text: str, max_chars: int = 500) -> list:
    """Split long text into coherent paragraphs/sentences under max_chars."""
    paragraphs = text.split("\n\n")
    chunks = []
    current_chunk = []
    current_len = 0

    for p in paragraphs:
        p_clean = p.strip()
        if not p_clean:
            continue

        if len(p_clean) > max_chars:
            # Paragraph is too long, split by sentences
            sentences = re.split(r'(?<=[.!?。！？\n])\s+', p_clean)
            for s in sentences:
                s_strip = s.strip()
                if not s_strip:
                    continue
                if current_len + len(s_strip) > max_chars and current_chunk:
                    chunks.append(" ".join(current_chunk))
                    current_chunk = [s_strip]
                    current_len = len(s_strip)
                else:
                    current_chunk.append(s_strip)
                    current_len += len(s_strip)
        else:
            if current_len + len(p_clean) > max_chars and current_chunk:
                chunks.append(" ".join(current_chunk))
                current_chunk = [p_clean]
                current_len = len(p_clean)
            else:
                current_chunk.append(p_clean)
                current_len += len(p_clean)

    if current_chunk:
        chunks.append(" ".join(current_chunk))

    return chunks if chunks else [text]


def parse_time(t) -> float:
    if isinstance(t, (int, float)):
        return float(t)
    parts = str(t).split(':')
    seconds = 0.0
    for p in parts:
        seconds = seconds * 60 + float(p)
    return seconds


async def synthesize_aligned_segments(segments: list, voice: str, rate: str, volume: str,
                                      output_path: str, temp_dir: str, engine: str = "edge",
                                      piper_model: str = "", piper_config: str = ""):
    """
    Synthesize timestamped segments with timing alignment for video dubbing.
    Processes segments concurrently with bounded workers (CPU-capped) to yield resources to other tasks.
    """
    cpu_cores = os.cpu_count() or 2
    # Bounded worker pool: at most 4 workers, and never more than 50% of CPU cores
    max_workers = max(1, min(4, cpu_cores // 2))
    sem = asyncio.Semaphore(max_workers)

    async def process_segment(idx: int, seg: dict):
        seg_start = parse_time(seg.get("start", 0))
        seg_end = parse_time(seg.get("end", seg_start + 3.0))
        seg_text = seg.get("text", "").strip()
        seg_window = max(0.0, seg_end - seg_start)

        if not seg_text:
            return idx, seg_start, seg_end, seg_window, None, 0.0

        async with sem:
            tts_raw = os.path.join(temp_dir, f"tts_seg_{idx}.wav" if engine in ("piper", "local") else f"tts_seg_{idx}.mp3")
            tts_wav = os.path.join(temp_dir, f"tts_seg_{idx}.wav")

            success = await tts_segment(seg_text, voice, rate, volume, tts_raw, engine=engine,
                                        piper_model=piper_model, piper_config=piper_config)
            if not success:
                await asyncio.to_thread(generate_silence_wav, seg_window, tts_wav)
                return idx, seg_start, seg_end, seg_window, tts_wav, seg_window

            if tts_raw != tts_wav:
                conv_ok = await asyncio.to_thread(convert_to_wav, tts_raw, tts_wav)
                if not conv_ok:
                    await asyncio.to_thread(generate_silence_wav, seg_window, tts_wav)
                    return idx, seg_start, seg_end, seg_window, tts_wav, seg_window

            tts_duration = await asyncio.to_thread(get_audio_duration, tts_wav)

            if tts_duration > seg_window * 1.05 and seg_window > 0:
                speed_factor = min(1.5, tts_duration / seg_window)
                adjusted_wav = os.path.join(temp_dir, f"tts_seg_{idx}_adj.wav")
                adj_ok = await asyncio.to_thread(adjust_speed, tts_wav, adjusted_wav, speed_factor)
                if adj_ok:
                    adj_dur = await asyncio.to_thread(get_audio_duration, adjusted_wav)
                    return idx, seg_start, seg_end, seg_window, adjusted_wav, adj_dur
                else:
                    return idx, seg_start, seg_end, seg_window, tts_wav, tts_duration
            else:
                return idx, seg_start, seg_end, seg_window, tts_wav, tts_duration

    print(f"Synthesizing {len(segments)} segments (Parallel concurrency: {max_workers} workers, Resource-capped)...", flush=True)
    tasks = [process_segment(idx, seg) for idx, seg in enumerate(segments)]
    results = await asyncio.gather(*tasks)

    # Sort results by segment index to assemble in exact chronological sequence
    results.sort(key=lambda r: r[0])

    audio_parts = []
    current_time = 0.0

    for idx, seg_start, seg_end, seg_window, seg_audio, seg_dur in results:
        if not seg_audio:
            continue

        gap = seg_start - current_time
        if gap > 0.05:
            silence_path = os.path.join(temp_dir, f"silence_gap_{idx}.wav")
            generate_silence_wav(gap, silence_path)
            audio_parts.append(silence_path)
            current_time = seg_start

        audio_parts.append(seg_audio)

        if seg_dur < seg_window * 0.95 and seg_window > 0:
            pad_duration = seg_window - seg_dur
            if pad_duration > 0.05:
                pad_path = os.path.join(temp_dir, f"silence_pad_{idx}.wav")
                generate_silence_wav(pad_duration, pad_path)
                audio_parts.append(pad_path)
            current_time = seg_end
        else:
            current_time = seg_start + seg_dur

    _finalize_output(audio_parts, output_path, temp_dir)


async def synthesize_continuous_chunks(chunks: list, voice: str, rate: str, volume: str,
                                       output_path: str, temp_dir: str, delay: float = 0.5,
                                       engine: str = "edge", piper_model: str = "",
                                       piper_config: str = "", max_workers: int = 0):
    """Synthesize text chunks concurrently (order-preserved) with natural paragraph pauses."""
    total_chunks = len(chunks)

    # 1 chunk optimization: write directly to mp3/wav if only 1 piece
    if total_chunks == 1 and len(chunks[0]) < 800 and output_path.lower().endswith(".mp3"):
        success = await tts_segment(chunks[0], voice, rate, volume, output_path, timeout=90.0,
                                    engine=engine, piper_model=piper_model, piper_config=piper_config)
        if not success:
            print("Error: Failed to synthesize audio.", file=sys.stderr, flush=True)
            sys.exit(1)
        return

    if max_workers <= 0:
        cpu_cores = os.cpu_count() or 2
        if engine in ("piper", "local", "system", "os", "macos"):
            max_workers = max(1, min(4, cpu_cores // 2))
        else:
            max_workers = 2

    sem = asyncio.Semaphore(max_workers)
    print(f"Synthesizing {total_chunks} chunk(s) (Parallel concurrency: {max_workers} workers)...\n", flush=True)

    async def _process_chunk(idx: int, text: str):
        chunk_clean = (text or "").strip()
        if not chunk_clean:
            return idx, None

        async with sem:
            preview = chunk_clean[:50].replace('\n', ' ')
            print(f"  [{idx + 1}/{total_chunks}] ({len(chunk_clean)} chars): \"{preview}...\"", flush=True)
            chunk_mp3 = os.path.join(temp_dir, f"chunk_{idx:04d}.mp3")
            chunk_wav = os.path.join(temp_dir, f"chunk_{idx:04d}.wav")

            success = await tts_segment(chunk_clean, voice, rate, volume, chunk_mp3, timeout=90.0,
                                        engine=engine, piper_model=piper_model, piper_config=piper_config)
            if not success:
                print(f"  ❌ Warning: Skipping failed chunk {idx + 1}/{total_chunks}", file=sys.stderr, flush=True)
                return idx, None

            wav_ok = await asyncio.to_thread(convert_to_wav, chunk_mp3, chunk_wav)
            if delay > 0 and engine == "edge":
                await asyncio.sleep(delay)
            return idx, (chunk_wav if wav_ok else None)

    results = await asyncio.gather(*(_process_chunk(idx, text) for idx, text in enumerate(chunks)))
    results.sort(key=lambda item: item[0])

    valid_wavs = [wav_path for _, wav_path in results if wav_path]
    audio_parts = []
    for pos, wav_path in enumerate(valid_wavs):
        audio_parts.append(wav_path)
        if pos < len(valid_wavs) - 1:
            pause_wav = os.path.join(temp_dir, f"pause_{pos:04d}.wav")
            generate_silence_wav(0.35, pause_wav)
            audio_parts.append(pause_wav)

    _finalize_output(audio_parts, output_path, temp_dir)


def _finalize_output(audio_parts: list, output_path: str, temp_dir: str):
    """Concatenate audio pieces and export as MP3 or WAV."""
    if not audio_parts:
        print("Error: No audio segments were generated.", file=sys.stderr)
        sys.exit(1)

    print(f"\nFinalizing {len(audio_parts)} audio part(s)...")

    if output_path.lower().endswith(".mp3"):
        temp_wav_out = os.path.join(temp_dir, "final_concat.wav")
        if not concat_wav_files(audio_parts, temp_wav_out):
            print("Error: Failed to concatenate audio parts.", file=sys.stderr)
            sys.exit(1)
        cmd = ["ffmpeg", "-y", "-i", temp_wav_out, "-codec:a", "libmp3lame", "-b:a", "192k", output_path]
        subprocess.run(cmd, capture_output=True, text=True)
    else:
        if not concat_wav_files(audio_parts, output_path):
            print("Error: Failed to concatenate audio parts.", file=sys.stderr)
            sys.exit(1)


def main():
    if hasattr(os, 'nice'):
        try:
            os.nice(10)
        except Exception:
            pass

    parser = argparse.ArgumentParser(description="Multi-language Text-to-Speech using Edge-TTS")
    parser.add_argument("--input", "-i", default="", help="Input text/markdown/json file path")
    parser.add_argument("--text", "-t", default="", help="Direct text string to speak")
    parser.add_argument("--output", "-o", default="output.mp3", help="Output audio file (.mp3 or .wav)")
    parser.add_argument("--language", "-l", default="vi", help="Language code (vi, en, ja, zh, fr, de, ko, es, etc.)")
    parser.add_argument("--voice", "-v", default="", help="Override specific Edge-TTS voice name")
    parser.add_argument("--gender", default="female", choices=["female", "male"], help="Voice gender (female/male)")
    parser.add_argument("--rate", default="+0%", help="Speech rate adjustment, e.g. '+10%%', '-5%%'")
    parser.add_argument("--volume", default="+0%", help="Volume adjustment, e.g. '+20%%'")
    parser.add_argument("--max-chars", "--chunk-size", dest="max_chars", type=int, default=500, help="Maximum characters per chunk (default: 500)")
    parser.add_argument("--delay", type=float, default=0.5, help="Delay in seconds between chunks to avoid rate limits (default: 0.5s)")
    parser.add_argument("--engine", default="auto",
                        help="TTS engine: 'auto' (smart config/local/online detection), 'piper' (Local AI Model), 'system'/'os' (OS Built-in), 'edge' (Cloud Neural)")
    parser.add_argument("--skip-existing", action="store_true", help="Skip synthesis if output audio already exists and is non-empty")
    args = parser.parse_args()

    raw_lang = (args.language or "").strip().lower()
    if raw_lang.startswith("{") or not raw_lang:
        args.language = "vi"
    else:
        args.language = raw_lang

    raw_output = (args.output or "").strip()
    if raw_output.startswith("{") or not raw_output:
        args.output = "output.mp3"
    else:
        args.output = raw_output

    if args.voice and args.voice.startswith("{"):
        args.voice = ""

    # Automatically resolve engine based on CLI, configuration (.env), or smart auto-detection
    args.engine = resolve_tts_engine(args.engine, args.language)

    # Verify edge-tts availability and gracefully fall back to offline engines if missing
    if args.engine == "edge":
        try:
            import edge_tts
        except ImportError:
            piper_m, _ = resolve_piper_model(args.language)
            if is_piper_available() and piper_m and os.path.isfile(piper_m):
                print("Warning: edge-tts is not installed; falling back to Piper local TTS.", file=sys.stderr)
                args.engine = "piper"
            elif is_system_speech_available():
                print("Warning: edge-tts is not installed; falling back to System OS TTS.", file=sys.stderr)
                args.engine = "system"
            else:
                print("Error: edge-tts is not installed and no offline TTS fallback is available.", file=sys.stderr)
                print("Install with: pip install edge-tts", file=sys.stderr)
                sys.exit(1)

    # Ensure safe output directory in temp
    safe_output = ensure_output_dir(args.output)

    if args.skip_existing and os.path.isfile(safe_output) and os.path.getsize(safe_output) > 0:
        print(f"SKIPPED (cached): {safe_output} already exists.")
        sys.exit(0)

    # Determine input mode
    input_text = ""
    json_data = None

    if args.text.strip():
        input_text = args.text.strip()
    elif args.input.strip():
        raw_in = args.input.strip()
        project_root = get_project_root()
        temp_dir = get_temp_dir()

        candidates = [
            os.path.abspath(raw_in),
            os.path.join(project_root, raw_in),
            os.path.join(temp_dir, raw_in),
            os.path.join(temp_dir, os.path.basename(raw_in)),
            os.getcwd(),
            os.path.join(os.getcwd(), raw_in),
            os.path.join(os.getcwd(), os.path.basename(raw_in)),
        ]
        input_path = None
        for cand in candidates:
            if os.path.isfile(cand):
                input_path = cand
                break

        # Defensive fallback: search subdirectories of current directory and temp
        if not input_path:
            filename = os.path.basename(raw_in)
            for search_root in [os.getcwd(), temp_dir]:
                for root, dirs, files in os.walk(search_root):
                    if filename in files:
                        input_path = os.path.join(root, filename)
                        break
                if input_path:
                    break

        if not input_path:
            print(f"Error: Input file '{args.input}' not found.", file=sys.stderr)
            sys.exit(1)

        if input_path.endswith(".json"):
            try:
                with open(input_path, "r", encoding="utf-8") as f:
                    json_data = json.load(f)
            except Exception as e:
                print(f"Error: Failed to parse input JSON: {e}", file=sys.stderr)
                sys.exit(1)
        else:
            input_text = read_document_text(input_path)
    else:
        print("Error: Either --input or --text must be provided.", file=sys.stderr)
        sys.exit(1)

    # Resolve Piper model if available (for primary engine or offline fallback)
    piper_model, piper_config = resolve_piper_model(args.language, args.voice if args.engine in ("piper", "local") else "")

    # Resolve Voice & Engine label
    if args.engine in ("piper", "local") and piper_model:
        resolved_voice = os.path.basename(piper_model)
        engine_label = f"Piper TTS (Local AI Model: {resolved_voice})"
    elif args.engine in ("system", "os", "macos") or (args.engine == "local" and is_system_speech_available()):
        resolved_voice = args.voice if args.voice and "Neural" not in args.voice else system_resolve_voice(args.language, args.gender)
        engine_label = f"OS Native Speech ({resolved_voice})"
    else:
        resolved_voice = asyncio.run(resolve_voice(args.language, args.gender, args.voice))
        engine_label = f"Edge-TTS (Online Cloud Neural: {resolved_voice})"

    print(f"TTS Engine — {engine_label}")
    print(f"  Language: {args.language}")
    print(f"  Voice:    {resolved_voice}")
    print(f"  Gender:   {args.gender}")
    print(f"  Rate:     {args.rate}")
    print(f"  Output:   {safe_output}")
    print("-" * 50)

    with tempfile.TemporaryDirectory(prefix="tts_run_") as temp_dir:
        # Check if json_data has timestamped segments
        if json_data:
            if isinstance(json_data, dict) and "segments" in json_data:
                segments = json_data["segments"]
            elif isinstance(json_data, list):
                segments = json_data
            else:
                segments = []

            # Check if segments have start/end keys
            has_timestamps = any(isinstance(s, dict) and "start" in s and "end" in s for s in segments)
            if has_timestamps:
                print(f"Mode: Aligned Segments ({len(segments)} segments)")
                asyncio.run(synthesize_aligned_segments(
                    segments=segments,
                    voice=resolved_voice,
                    rate=args.rate,
                    volume=args.volume,
                    output_path=safe_output,
                    temp_dir=temp_dir,
                    engine=args.engine,
                    piper_model=piper_model,
                    piper_config=piper_config
                ))
            else:
                # Plain segments list: extract text strings
                chunks = []
                for s in segments:
                    if isinstance(s, dict):
                        chunks.append(s.get("text", ""))
                    elif isinstance(s, str):
                        chunks.append(s)
                print(f"Mode: Sequential JSON segments ({len(chunks)} chunks)")
                asyncio.run(synthesize_continuous_chunks(
                    chunks=chunks,
                    voice=resolved_voice,
                    rate=args.rate,
                    volume=args.volume,
                    output_path=safe_output,
                    temp_dir=temp_dir,
                    delay=args.delay,
                    engine=args.engine,
                    piper_model=piper_model,
                    piper_config=piper_config
                ))
        else:
            # Plain text / Markdown file or direct text
            cleaned = clean_markdown_text(input_text)
            chunks = chunk_text(cleaned, max_chars=args.max_chars)
            print(f"Mode: Continuous Text ({len(chunks)} chunk(s), {len(cleaned)} total chars, max {args.max_chars} chars/chunk)", flush=True)
            asyncio.run(synthesize_continuous_chunks(
                chunks=chunks,
                voice=resolved_voice,
                rate=args.rate,
                volume=args.volume,
                output_path=safe_output,
                temp_dir=temp_dir,
                delay=args.delay,
                engine=args.engine,
                piper_model=piper_model,
                piper_config=piper_config
            ))

    if os.path.exists(safe_output) and os.path.getsize(safe_output) > 0:
        # If output is saved in an isolated run directory, also update workflow root copy for convenient access
        if "/runs/" in safe_output.replace("\\", "/"):
            try:
                parts = safe_output.replace("\\", "/").split("/runs/")
                wf_root_dir = parts[0]
                wf_target = os.path.join(wf_root_dir, os.path.basename(safe_output))
                if os.path.abspath(wf_target) != os.path.abspath(safe_output):
                    shutil.copyfile(safe_output, wf_target)
            except Exception:
                pass

        size_mb = os.path.getsize(safe_output) / (1024 * 1024)
        duration = get_audio_duration(safe_output)
        print(f"\n✅ Success: Audio created at {safe_output} ({size_mb:.2f} MB, {duration:.2f}s)")
    else:
        print(f"\n❌ Error: Output file was not created.", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
