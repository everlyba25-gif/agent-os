"""
Status Update Callback Handler Module for Chatbot Agents
==========================================================
Captures tool execution steps, reasoning thoughts, and streaming tokens in real time.
Provides human-friendly step descriptions, contextual reflection, token & word counting,
and immediate cancellation checking.
"""

import time
import json
import re
from typing import Optional, Any
from langchain_core.callbacks import BaseCallbackHandler
from src.api.chat.state_manager import agent_status


class StatusUpdateCallbackHandler(BaseCallbackHandler):
    """Callback handler that safely records agent thinking, tool executions, and tokens."""

    def __init__(self, session_id: str, user_message: str = "", profile_name: str = "default"):
        self.session_id = session_id
        self.user_message = (user_message or "").strip()
        self.profile_name = profile_name
        self.turn_count = 0
        self.start_time = time.time()
        self.token_count = 0
        self.last_tool = None

        # Build clean initial objective summary
        init_summary = ""
        if self.user_message:
            first_line = self.user_message.split("\n")[0].strip()
            # Clean common command prefixes
            for pfx in ("hãy ", "bạn hãy ", "hãy giúp tôi ", "viết ", "hãy viết "):
                if first_line.lower().startswith(pfx):
                    first_line = first_line[len(pfx):].strip()
            if len(first_line) > 85:
                first_line = first_line[:82] + "..."
            init_summary = f"🎯 Tiếp nhận yêu cầu: {first_line}"
        else:
            init_summary = "🎯 Tiếp nhận yêu cầu và khởi tạo phiên xử lý..."

        if session_id not in agent_status:
            agent_status[session_id] = {
                "status": "idle",
                "steps": [],
                "partial_response": "",
                "cancelled": False
            }

        agent_status[session_id]["status"] = "thinking"
        agent_status[session_id]["steps"] = [init_summary]
        agent_status[session_id]["current_step"] = init_summary
        agent_status[session_id]["partial_response"] = ""
        agent_status[session_id]["cancelled"] = False
        agent_status[session_id]["token_count"] = 0
        agent_status[session_id]["word_count"] = 0
        agent_status[session_id]["started_at"] = self.start_time
        agent_status[session_id]["elapsed_seconds"] = 0

    def _check_cancel(self):
        if self.session_id in agent_status and agent_status[self.session_id].get("cancelled"):
            raise Exception("CANCELLED_BY_USER")

    def on_llm_start(self, serialized: Any, prompts: Any, **kwargs: Any):
        self._check_cancel()
        self.turn_count += 1

        if self.last_tool:
            if self.last_tool in ("read_file", "read_resource"):
                msg = "🧠 Đã nạp dữ liệu tham chiếu, đang tổng hợp và lập luận..."
            elif self.last_tool in ("write_file", "edit_file"):
                msg = "🔍 Đang hoàn thiện các phân đoạn và kiểm tra tài liệu..."
            elif "search" in self.last_tool.lower():
                msg = "🧠 Đang phân tích kết quả tìm kiếm và đối chiếu dữ liệu..."
            else:
                msg = f"🧠 Đang xử lý kết quả từ công cụ `{self.last_tool}`..."
            self.last_tool = None
        else:
            if self.turn_count == 1:
                msg = "🧠 Đang phân tích ngữ cảnh, tra cứu hồ sơ và lập kế hoạch thực hiện..."
            elif self.turn_count == 2:
                msg = "✍️ Đang sáng tác và biên soạn nội dung chi tiết theo cấu trúc..."
            else:
                msg = f"✍️ Đang tiếp tục hoàn thiện phân đoạn chuyên sâu (lượt {self.turn_count})..."

        if self.session_id in agent_status:
            current_steps = agent_status[self.session_id].get("steps", [])
            if not current_steps or current_steps[-1] != msg:
                current_steps.append(msg)
                agent_status[self.session_id]["steps"] = current_steps
            agent_status[self.session_id]["current_step"] = msg

    def on_llm_new_token(self, token: str, **kwargs: Any):
        self._check_cancel()
        if token and self.session_id in agent_status:
            agent_status[self.session_id]["partial_response"] += token
            self.token_count += 1
            agent_status[self.session_id]["token_count"] = self.token_count
            now = time.time()
            agent_status[self.session_id]["elapsed_seconds"] = round(now - self.start_time, 1)

            # Estimate words roughly every 25 tokens
            if self.token_count % 25 == 0:
                text = agent_status[self.session_id]["partial_response"]
                clean_text = re.sub(r'<think(?:ing)?>[\s\S]*?</think(?:ing)?>', '', text, flags=re.IGNORECASE).strip()
                agent_status[self.session_id]["word_count"] = len(clean_text.split())

    def on_llm_end(self, response: Any, **kwargs: Any):
        self._check_cancel()
        if self.token_count > 0 and self.session_id in agent_status:
            text = agent_status[self.session_id].get("partial_response", "")
            clean_text = re.sub(r'<think(?:ing)?>[\s\S]*?</think(?:ing)?>', '', text, flags=re.IGNORECASE).strip()
            words = len(clean_text.split())
            agent_status[self.session_id]["word_count"] = words
            if words > 50:
                msg = f"✅ Đã hoàn thành bản thảo (~{words:,} từ)"
                current_steps = agent_status[self.session_id].get("steps", [])
                if not current_steps or not current_steps[-1].startswith("✅ Đã hoàn thành"):
                    current_steps.append(msg)
                    agent_status[self.session_id]["steps"] = current_steps
                    agent_status[self.session_id]["current_step"] = msg

    def on_tool_start(self, serialized: Any, input_str: Any, **kwargs: Any):
        self._check_cancel()
        tool_name = serialized.get("name", "Unknown") if serialized else "Unknown"
        self.last_tool = tool_name

        # Parse friendly parameters
        param_desc = ""
        try:
            if isinstance(input_str, dict):
                p_dict = input_str
            else:
                p_dict = json.loads(str(input_str))

            if "Path" in p_dict or "path" in p_dict:
                p_path = p_dict.get("Path") or p_dict.get("path")
                param_desc = str(p_path).split("/")[-1]
            elif "query" in p_dict:
                param_desc = str(p_dict.get("query"))[:40]
            elif "CommandLine" in p_dict:
                param_desc = str(p_dict.get("CommandLine"))[:40]
        except Exception:
            param_desc = str(input_str)[:50] if input_str else ""

        if tool_name in ("read_file", "read_resource"):
            msg = f"📖 Đang đọc tài liệu: `{param_desc or 'tệp tin'}`..."
        elif tool_name in ("write_file", "edit_file"):
            msg = f"💾 Đang ghi nội dung vào file: `{param_desc or 'tệp tin'}`..."
        elif "search" in tool_name.lower():
            msg = f"🔍 Đang tìm kiếm: `{param_desc}`..."
        elif "merge" in tool_name.lower():
            msg = "📚 Đang ghép và hợp nhất các chương sách..."
        elif "epub" in tool_name.lower() or "export" in tool_name.lower():
            msg = "📦 Đang xuất bản tài liệu số (EPUB/PDF)..."
        elif tool_name in ("run_command", "bash", "terminal"):
            msg = f"⚡ Đang thực thi lệnh hệ thống: `{param_desc}`..."
        else:
            msg = f"🔧 Đang chạy công cụ: `{tool_name}`{f' ({param_desc})' if param_desc else ''}..."

        if self.session_id in agent_status:
            current_steps = agent_status[self.session_id].get("steps", [])
            current_steps.append(msg)
            agent_status[self.session_id]["steps"] = current_steps
            agent_status[self.session_id]["current_step"] = msg

    def on_agent_action(self, action: Any, **kwargs: Any):
        self._check_cancel()
        pass

    def on_tool_end(self, output: Any, **kwargs: Any):
        self._check_cancel()
        output_str = str(output or "").strip()
        length = len(output_str)

        if self.last_tool in ("read_file", "read_resource"):
            size_kb = f"{length / 1024:.1f} KB" if length >= 1024 else f"{length} bytes"
            msg = f"✅ Đã nạp xong nội dung file ({size_kb})"
        elif self.last_tool in ("write_file", "edit_file"):
            msg = "✅ Đã lưu trữ file thành công và an toàn"
        elif "search" in str(self.last_tool).lower():
            msg = "✅ Đã tìm thấy các kết quả phù hợp"
        else:
            brief = output_str[:80] + ("..." if len(output_str) > 80 else "")
            msg = f"✅ Hoàn tất bước `{self.last_tool or 'công cụ'}` ({brief})"

        if self.session_id in agent_status:
            current_steps = agent_status[self.session_id].get("steps", [])
            current_steps.append(msg)
            agent_status[self.session_id]["steps"] = current_steps
            agent_status[self.session_id]["current_step"] = msg

    def on_tool_error(self, error: Any, **kwargs: Any):
        self._check_cancel()
        err_msg = str(error)[:80]
        msg = f"⚠️ Cảnh báo công cụ: {err_msg}"
        if self.session_id in agent_status:
            current_steps = agent_status[self.session_id].get("steps", [])
            current_steps.append(msg)
            agent_status[self.session_id]["steps"] = current_steps
            agent_status[self.session_id]["current_step"] = msg

    def on_llm_error(self, error: Any, **kwargs: Any):
        self._check_cancel()
        err_msg = str(error)[:80]
        msg = f"⚠️ Lỗi kết nối mô hình: {err_msg}"
        if self.session_id in agent_status:
            current_steps = agent_status[self.session_id].get("steps", [])
            current_steps.append(msg)
            agent_status[self.session_id]["steps"] = current_steps
            agent_status[self.session_id]["current_step"] = msg
