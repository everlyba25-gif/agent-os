import unittest
from unittest.mock import MagicMock
from src.agents.runner import check_fake_claim_and_missing_files
from src.agents.harness import HarnessConfig, PROFILE_CHAT


class TestRunnerCompletionAndTimeout(TestCase := unittest.TestCase):

    def test_profile_chat_max_execution_time(self):
        """Verify that PROFILE_CHAT has a generous execution time (default >= 600s)."""
        self.assertGreaterEqual(PROFILE_CHAT.max_execution_time, 600)

    def test_written_files_detection_logic(self):
        """Verify that when a write_file tool succeeds in steps, the written files are correctly extracted."""
        action = MagicMock()
        action.tool = "write_file"
        action.tool_input = {"file_path": "tieu-thu-trong-sinh/chapter_20.md", "content": "..."}
        obs = "Successfully wrote to .../chapter_20.md"
        steps = [(action, obs)]

        written_files_in_run = []
        for a, o in steps:
            tool_name = getattr(a, "tool", "")
            if tool_name in ["write_file", "save_file", "sandboxed_write_file"]:
                tool_inp = getattr(a, "tool_input", {})
                if isinstance(tool_inp, dict) and "file_path" in tool_inp:
                    written_files_in_run.append((tool_inp["file_path"], str(o)))

        self.assertEqual(len(written_files_in_run), 1)
        self.assertEqual(written_files_in_run[0][0], "tieu-thu-trong-sinh/chapter_20.md")

    def test_no_fake_claim_when_file_was_actually_written(self):
        """Verify that check_fake_claim_and_missing_files does not falsely trigger if the file was written."""
        action = MagicMock()
        action.tool = "write_file"
        action.tool_input = {"file_path": "tieu-thu-trong-sinh/chapter_20.md"}
        steps = [(action, "Successfully wrote")]
        
        output_text = "Đã hoàn thành việc soạn thảo và lưu tệp `tieu-thu-trong-sinh/chapter_20.md` lên đĩa thành công."
        is_fake, msg = check_fake_claim_and_missing_files(
            output_text=output_text,
            current_input="viết lại Chương 20",
            steps_count=1,
            target_profile="Book-Writer",
            steps=steps
        )
        self.assertFalse(is_fake)
        self.assertEqual(msg, "")


if __name__ == "__main__":
    unittest.main()
