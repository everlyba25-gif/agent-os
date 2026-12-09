#!/bin/bash
# setup.sh — Check prerequisites for video-audio-tools skill
set -e

echo "=== video-audio-tools setup check ==="

# Check ffmpeg
if command -v ffmpeg &>/dev/null; then
    echo "✅ ffmpeg: $(ffmpeg -version | head -1)"
else
    echo "❌ ffmpeg not found. Install with:"
    echo "   macOS:  brew install ffmpeg"
    echo "   Ubuntu: sudo apt install ffmpeg"
    exit 1
fi

# Check ffprobe
if command -v ffprobe &>/dev/null; then
    echo "✅ ffprobe: $(ffprobe -version | head -1)"
else
    echo "❌ ffprobe not found (usually bundled with ffmpeg)"
    exit 1
fi

echo ""
echo "All prerequisites met. Skill ready to use."
