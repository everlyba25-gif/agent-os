import os
import unittest
from datetime import datetime
from pathlib import Path

from src.agents.harness import _enforce_temp_path, execution_subfolder
from src.utils.file_naming import get_date_subfolder, get_unique_filename


class TestFilePathEnforcement(unittest.TestCase):
    def setUp(self):
        self.date_folder = datetime.now().strftime("%d-%m-%Y")
        self.project_root = Path(__file__).resolve().parent.parent

    def test_chatbot_profile_path(self):
        token = execution_subfolder.set("")
        try:
            resolved = _enforce_temp_path("test_report.md", profile_name="Researcher")
            expected_dir = self.project_root / "temp" / "chats" / "researcher"
            self.assertTrue(resolved.startswith(str(expected_dir)))
            self.assertTrue(resolved.endswith("test_report.md"))
        finally:
            execution_subfolder.reset(token)

    def test_cron_job_path(self):
        cron_subfolder = f"crons/cron-42"
        token = execution_subfolder.set(cron_subfolder)
        try:
            resolved = _enforce_temp_path("digest.md")
            expected_dir = self.project_root / "temp" / "crons" / "cron_42"
            self.assertTrue(resolved.startswith(str(expected_dir)))
            self.assertTrue(resolved.endswith("digest.md"))
        finally:
            execution_subfolder.reset(token)

    def test_workflow_path(self):
        wf_subfolder = f"workflows/workflow-crew99"
        token = execution_subfolder.set(wf_subfolder)
        try:
            resolved = _enforce_temp_path("result.json")
            expected_dir = self.project_root / "temp" / "workflows" / "workflow_crew99"

            self.assertTrue(resolved.startswith(str(expected_dir)))
            self.assertTrue(resolved.endswith("result.json"))
        finally:
            execution_subfolder.reset(token)

    def test_workflow_run_isolated_path_stripping(self):
        wf_run_subfolder = "workflows/workflow_video-dubbing-online/runs/20261110_090749_9e8e4c"
        token = execution_subfolder.set(wf_run_subfolder)
        try:
            expected_dir = (self.project_root / "temp" / "workflows" / "workflow_video-dubbing-online" / "runs" / "20261110_090749_9e8e4c").resolve()
            
            inputs = [
                "workflows/workflow_video-dubbing-online/IBMTech1_transcript_vi.json",
                "workflow_video-dubbing-online/IBMTech1_transcript_vi.json",
                "temp/workflows/workflow_video-dubbing-online/IBMTech1_transcript_vi.json",
                "runs/20261110_090749_9e8e4c/IBMTech1_transcript_vi.json",
                "IBMTech1_transcript_vi.json",
            ]
            for inp in inputs:
                resolved = Path(_enforce_temp_path(inp)).resolve()
                self.assertEqual(resolved, expected_dir / "IBMTech1_transcript_vi.json", f"Failed for input: {inp}")
        finally:
            execution_subfolder.reset(token)

    def test_kanban_task_path(self):
        kanban_subfolder = f"kanban/MarketingProject/task_15"
        token = execution_subfolder.set(kanban_subfolder)
        try:
            resolved = _enforce_temp_path("blog_post.md")
            expected_dir = self.project_root / "temp" / "kanban" / "MarketingProject" / "task_15"
            self.assertTrue(resolved.startswith(str(expected_dir)))
            self.assertTrue(resolved.endswith("blog_post.md"))
        finally:
            execution_subfolder.reset(token)

    def test_explicit_full_path_override(self):
        token = execution_subfolder.set(f"kanban/TestProj/task_1")
        try:
            full_path = "/tmp/explicit_custom_file.txt"
            resolved = _enforce_temp_path(full_path)
            self.assertEqual(resolved, full_path)
        finally:
            execution_subfolder.reset(token)

    def test_random_filename_on_collision(self):
        token = execution_subfolder.set("")
        try:
            target_dir = self.project_root / "temp" / "chats" / "testprofile"
            target_dir.mkdir(parents=True, exist_ok=True)
            test_file = target_dir / "collision_test.md"
            test_file.touch()

            resolved = _enforce_temp_path("collision_test.md", profile_name="testprofile", allow_overwrite=False)
            self.assertNotEqual(resolved, str(test_file))
            self.assertTrue("collision_test_" in resolved)

            # Cleanup
            if test_file.exists():
                test_file.unlink()
        finally:
            execution_subfolder.reset(token)

    def test_temp_file_lifecycle(self):
        from src.agents.harness import track_and_cleanup_temp_files
        from src.api.tools.io_tools import write_file
        
        token = execution_subfolder.set("")
        try:
            temp_path = None
            with track_and_cleanup_temp_files():
                # Write a temp file
                res = write_file.func("scratchpad.txt", "some temporary notes", is_temp=True)
                self.assertTrue("Successfully wrote to" in res)
                temp_path = res.replace("Successfully wrote to ", "").strip()
                self.assertTrue(os.path.exists(temp_path))
                self.assertTrue("tmp_" in temp_path)
                
            # After context manager exits, the file should be deleted automatically
            self.assertFalse(os.path.exists(temp_path))
        finally:
            execution_subfolder.reset(token)

    def test_atomic_write(self):
        from src.api.tools.io_tools import write_file
        
        token = execution_subfolder.set("")
        try:
            file_path = self.project_root / "temp" / "chats" / "default" / "atomic_test.txt"
            if file_path.exists():
                file_path.unlink()
                
            res = write_file.func("atomic_test.txt", "first write content")
            self.assertTrue("Successfully wrote to" in res)
            self.assertTrue(file_path.exists())
            with open(file_path, "r", encoding="utf-8") as f:
                self.assertEqual(f.read(), "first write content")
                
            # Overwrite content atomically
            res = write_file.func("atomic_test.txt", "second overwrite content")
            self.assertTrue(file_path.exists())
            with open(file_path, "r", encoding="utf-8") as f:
                self.assertEqual(f.read(), "second overwrite content")
                
            # Clean up
            if file_path.exists():
                file_path.unlink()
        finally:
            execution_subfolder.reset(token)


    def test_book_writer_path_variations(self):
        # 1. With Book-Writer profile name
        resolved_1 = _enforce_temp_path("lms-ai-agents/chapter-01.md", profile_name="Book-Writer")
        expected_1 = self.project_root / "temp" / "chats" / "book-writer" / "lms-ai-agents" / "chapter-01.md"
        self.assertEqual(resolved_1, str(expected_1))

        # 2. With Book-Writer subfolder context
        token = execution_subfolder.set("chats/book-writer")
        try:
            resolved_2 = _enforce_temp_path("lms-ai-agents/chapter-02.md")
            expected_2 = self.project_root / "temp" / "chats" / "book-writer" / "lms-ai-agents" / "chapter-02.md"
            self.assertEqual(resolved_2, str(expected_2))

            # 3. With redundant chats/book-writer/ prefix in relative path
            resolved_3 = _enforce_temp_path("chats/book-writer/lms-ai-agents/chapter-03.md")
            self.assertEqual(resolved_3, str(self.project_root / "temp" / "chats" / "book-writer" / "lms-ai-agents" / "chapter-03.md"))

            # 4. With redundant temp/chats/book-writer/ prefix
            resolved_4 = _enforce_temp_path("temp/chats/book-writer/lms-ai-agents/chapter-04.md")
            self.assertEqual(resolved_4, str(self.project_root / "temp" / "chats" / "book-writer" / "lms-ai-agents" / "chapter-04.md"))
        finally:
            execution_subfolder.reset(token)

    def test_safe_read_path_resolution(self):
        from src.api.tools.io_tools import resolve_safe_read_path, write_file, read_file
        from src.safety.file_safety import global_read_tracker
        import json

        token = execution_subfolder.set("chats/book-writer")
        try:
            write_file.func("lms-ai-agents/test_read.md", "hello read test")
            
            # Read via relative path
            global_read_tracker.reset_consecutive_reads()
            res = read_file.func("lms-ai-agents/test_read.md")
            parsed = json.loads(res)
            self.assertIn("hello read test", parsed["content"])

            # Read via full relative temp path
            global_read_tracker.reset_consecutive_reads()
            res2 = read_file.func("temp/chats/book-writer/lms-ai-agents/test_read.md")
            parsed2 = json.loads(res2)
            self.assertIn("hello read test", parsed2["content"])

            # Clean up
            target_f = self.project_root / "temp" / "chats" / "book-writer" / "lms-ai-agents" / "test_read.md"
            if target_f.exists():
                target_f.unlink()
        finally:
            execution_subfolder.reset(token)

    def test_check_fake_claim_and_missing_files(self):
        from src.agents.runner import check_fake_claim_and_missing_files
        from langchain_core.agents import AgentAction

        # Case 1: Passive fake completion with missing file and 0 tools
        fake_output = "## ✅ Chương 19 — Bảo mật & Tuân thủ đã được viết và lưu file!\n\n📄 `temp/chats/book-writer/lms-ai-agents/chapter-19.md` — ~6.800 từ\n\n### Tóm tắt..."
        user_input = "hãy Viết Chương 19 — Bảo mật & Tuân thủ, nhớ ghi ra file."
        is_fake, msg = check_fake_claim_and_missing_files(
            output_text=fake_output,
            current_input=user_input,
            steps_count=0,
            target_profile="Book-Writer",
            steps=[]
        )
        self.assertTrue(is_fake)
        self.assertIn("does not exist on disk", msg)

        # Case 2: Conversational question without action request
        normal_output = "Chào bạn! Tôi là trợ lý AI chuyên về viết sách."
        normal_input = "Bạn là ai và có thể giúp gì cho tôi?"
        is_fake_2, _ = check_fake_claim_and_missing_files(
            output_text=normal_output,
            current_input=normal_input,
            steps_count=0,
            target_profile="Book-Writer",
            steps=[]
        )
        self.assertFalse(is_fake_2)

        # Case 3: Legitimate write action with write_file in steps
        action = AgentAction(tool="write_file", tool_input={"file_path": "lms-ai-agents/chapter-01.md"}, log="")
        completed_output = "Đã hoàn thành viết Chương 1 tại `chapter-01.md`."
        is_fake_3, _ = check_fake_claim_and_missing_files(
            output_text=completed_output,
            current_input="Viết Chương 1",
            steps_count=1,
            target_profile="Book-Writer",
            steps=[(action, "Successfully wrote")]
        )
        self.assertFalse(is_fake_3)


if __name__ == "__main__":
    unittest.main()
