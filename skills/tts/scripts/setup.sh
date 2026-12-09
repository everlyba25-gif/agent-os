#!/bin/bash
# setup.sh — Install and verify prerequisites for tts skill
set -e

echo "=== Multi-language TTS setup ==="

# Check ffmpeg
if command -v ffmpeg &>/dev/null; then
    echo "✅ ffmpeg: $(ffmpeg -version | head -1)"
else
    echo "❌ ffmpeg not found. Install with: brew install ffmpeg (macOS) or apt install ffmpeg (Ubuntu)"
    exit 1
fi

# Check edge-tts
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/../../.." && pwd)"
VENV_PIP="$PROJECT_ROOT/venv/bin/pip"
VENV_PYTHON="$PROJECT_ROOT/venv/bin/python"

if [ -f "$VENV_PYTHON" ]; then
    PYTHON="$VENV_PYTHON"
    PIP="$VENV_PIP"
else
    PYTHON="python3"
    PIP="pip3"
fi

if $PYTHON -c "import edge_tts" 2>/dev/null; then
    echo "✅ edge-tts is installed ($($PYTHON -c 'import edge_tts; print(edge_tts.__version__)' 2>/dev/null || echo 'OK'))"
else
    echo "Installing edge-tts..."
    $PIP install edge-tts
fi

echo "✅ Multi-language TTS skill ready."
