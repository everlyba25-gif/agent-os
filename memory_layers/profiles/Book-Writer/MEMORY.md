This file contains persistent facts about the system, environment, and ongoing state.
§
Project Name: Agent-First AI OS
§
Stack: FastAPI, LangChain, SQLite FTS5, Prompt Toolkit.
§
Default Language: Vietnamese
§
ARTIFACT: temp/workflows/workflow_video-dubbing-online/preview_player.html — Dubbing preview HTML with synced muted YouTube/local video + Vietnamese WAV audio. See recent reply for full source.
§
Created preview_player.html for workflow video-dubbing-online at temp/workflows/workflow_video-dubbing-online/preview_player.html
§
Cron_17 (Engineer Supervisor fleet watcher) — repo agent-os: không có git remote, 2 nhánh feature diverged (cron-upgrade +742, dots-always-on-workforce +920). CI đỏ do lỗi collection trùng tên tests/test_v1_gateway_routing.py (tests/ vs tests/api/) + 2 test prompt_builder hỏng. Working tree xoá 14.696 file (khôi phục được). Trạng thái đóng băng ≥3 kỳ.
§
[cron_17 Fleet Watcher] Vòng 1792609227 (2026-10-22 02:02): repo agent-os, HEAD 89a7ba870@feature/dots-always-on-workforce, KHÔNG có remote → không mở được PR. CI verdict RED_COLLECTION (pytest collect lỗi import-mismatch do 1 cặp test trùng basename: tests/test_v1_gateway_routing.py vs tests/api/test_v1_gateway_routing.py). flake8 local thiếu module (rc=1 nhưng bất định). Risk 91/100 (CAO). Trạng thái TĨNH so với vòng 1792607446 (HEAD/worktree/risk/verdict đều không đổi).