#!/bin/bash
# setup.sh — Install and verify prerequisites for whisper-stt skill
set -e

echo "=== whisper-stt setup ==="

# Check ffmpeg
if command -v ffmpeg &>/dev/null; then
    echo "✅ ffmpeg: $(ffmpeg -version | head -1)"
else
    echo "❌ ffmpeg not found. Install with:"
    echo "   macOS:  brew install ffmpeg"
    echo "   Ubuntu: sudo apt install ffmpeg"
    exit 1
fi

# Check/install faster-whisper
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../.." && pwd)"
VENV_PIP="$PROJECT_ROOT/venv/bin/pip"
VENV_PYTHON="$PROJECT_ROOT/venv/bin/python"

if [ -f "$VENV_PYTHON" ]; then
    PYTHON="$VENV_PYTHON"
    PIP="$VENV_PIP"
else
    PYTHON="python3"
    PIP="pip3"
fi

echo ""
echo "Checking faster-whisper..."

if $PYTHON -c "from faster_whisper import WhisperModel; print('✅ faster-whisper is installed')" 2>/dev/null; then
    echo "  Version: $($PYTHON -c 'import faster_whisper; print(faster_whisper.__version__)' 2>/dev/null || echo 'unknown')"
else
    echo "❌ faster-whisper not found. Installing..."
    $PIP install faster-whisper
    
    if $PYTHON -c "from faster_whisper import WhisperModel" 2>/dev/null; then
        echo "✅ faster-whisper installed successfully"
    else
        echo "❌ Installation failed. Try manually: pip install faster-whisper"
        exit 1
    fi
fi

echo ""
echo "All prerequisites met. Skill ready to use."
echo ""
echo "Tip: First run will download the Whisper model (~74MB for 'base')."
echo "     Models are cached in ~/.cache/huggingface/"
