import os
import sys
import json
import subprocess
import pytest
from unittest.mock import MagicMock

@pytest.mark.requires_ffmpeg
def test_e2e_dubbing_pipeline_with_sample_subtitles(tmp_path):
    """
    Verifies the end-to-end stages of the optimized dubbing pipeline:
    1. Subtitles JSON ingestion (simulating download_youtube preview output)
    2. Fast Router YES decision routing straight to translation
    3. Piper ONNX local TTS synthesis for timestamped segments
    """
    # 1. Prepare sample segments mimicking IBM video (https://youtu.be/rXFV1ivDe6c)
    sample_data = {
        "language": "en",
        "source": "youtube_subtitles",
        "segments": [
            {
                "id": 0,
                "start": 0.44,
                "end": 3.3,
                "text": "Are vector databases still needed?"
            },
            {
                "id": 1,
                "start": 3.66,
                "end": 14.48,
                "text": "I ask because there's a good deal of discussion online about folks replacing them with a text search tool from 1973 called grep."
            },
            {
                "id": 2,
                "start": 15.46,
                "end": 20.87,
                "text": "And people are claiming they're getting better results because the grep solution is a good deal simpler"
            }
        ]
    }
    
    en_sub_path = tmp_path / "dubbing_transcript_en.json"
    en_sub_path.write_text(json.dumps(sample_data, ensure_ascii=False), encoding="utf-8")
    assert en_sub_path.exists()

    # 2. Router evaluation
    from src.agents.workflows.router import call_fast_router_llm
    mock_llm = MagicMock()
    mock_resp = MagicMock()
    mock_resp.content = '{"decision": "YES", "reason": "Existing subtitles JSON found"}'
    mock_llm.invoke.return_value = mock_resp

    router_res = call_fast_router_llm(
        llm=mock_llm,
        condition="Did the download-source task successfully find and prepare existing subtitles JSON?",
        upstream_ctx=f"[SUBTITLES_STATUS] RETRIEVED (3 segments) -> {en_sub_path}",
        task_label="check-subtitles"
    )
    assert router_res["decision"] == "YES"

    # 3. Simulate translation agent output
    vi_translated = {
        "language": "vi",
        "source": "dubbing_translation",
        "segments": [
            {
                "id": 0,
                "start": 0.44,
                "end": 3.3,
                "text": "Liệu cơ sở dữ liệu vector có còn thực sự cần thiết?"
            },
            {
                "id": 1,
                "start": 3.66,
                "end": 14.48,
                "text": "Tôi hỏi điều này vì trên mạng đang bàn luận sôi nổi về việc thay thế chúng bằng công cụ tìm kiếm văn bản grep từ năm 1973."
            },
            {
                "id": 2,
                "start": 15.46,
                "end": 20.87,
                "text": "Và nhiều người cho rằng họ đạt kết quả tốt hơn vì giải pháp grep đơn giản hơn rất nhiều."
            }
        ]
    }
    vi_sub_path = tmp_path / "dubbing_transcript_vi.json"
    vi_sub_path.write_text(json.dumps(vi_translated, ensure_ascii=False), encoding="utf-8")
    assert vi_sub_path.exists()

    # 4. Piper Local ONNX TTS synthesis
    out_name = "e2e_dubbed_test.mp3"
    cmd = [
        sys.executable, "skills/tts/scripts/synthesize.py",
        "--engine", "piper",
        "--language", "vi",
        "--input", str(vi_sub_path),
        "--output", out_name
    ]
    res = subprocess.run(cmd, capture_output=True, text=True)
    assert res.returncode == 0, f"Piper synthesis failed:\nSTDOUT: {res.stdout}\nSTDERR: {res.stderr}"

    expected_out = f"temp/workflows/workflow_tts-file-reader-workflow/{out_name}"
    assert os.path.exists(expected_out)
    size = os.path.getsize(expected_out)
    assert size > 5000, f"Expected audio file to be > 5KB, got {size} bytes"

    # Cleanup
    if os.path.exists(expected_out):
        os.remove(expected_out)

