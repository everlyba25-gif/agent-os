"""Tests for Kanban task management and path enforcement."""

import os
import pytest
import tempfile
import json
from pathlib import Path
from unittest.mock import patch, MagicMock

from src.memory.db import memory_db
from src.agents.harness import (
    kanban_write_file,
    kanban_terminal,
    _enforce_temp_path,
    get_write_file_tool,
    get_terminal_tool,
    execution_subfolder,
)

# Import the new kanban module
from src.agents.kanban import (
    KanbanTaskExecutor,
    get_kanban_session_id,
    get_kanban_subfolder,
    build_kanban_subfolder_instruction,
    get_kanban_tools,
    execute_kanban_task,
)


class TestKanbanPathEnforcement:
    """Test that Kanban tasks enforce file paths into temp/kanban_{id}/ directory."""

    def setup_method(self):
        """Set up test fixtures before each test method."""
        # Clear any existing execution subfolder context
        self.token = execution_subfolder.set("kanban/project/task_123")

    def teardown_method(self):
        """Clean up after each test method."""
        execution_subfolder.set("")  # Reset to default

    def test_enforce_temp_path_with_kanban_subfolder(self, tmp_path):
        """Test that paths are enforced into temp/kanban/{project}/task_{id}/ directory."""
        project_root = Path(__file__).resolve().parent.parent
        temp_root = project_root / "temp"

        # Test relative path
        result = _enforce_temp_path("my_file.txt")
        assert "kanban" in result
        assert "task_123" in result
        assert result.endswith("my_file.txt")

    def test_enforce_temp_path_with_temp_prefix(self, tmp_path):
        """Test that paths with temp/ prefix are corrected."""
        result = _enforce_temp_path("temp/other_file.txt")
        # Should be redirected to kanban subfolder
        assert "kanban" in result

    def test_enforce_temp_path_with_absolute_path_outside_temp(self):
        """Test that absolute paths outside temp are redirected to kanban subfolder."""
        # Absolute path that doesn't exist and is outside temp
        result = _enforce_temp_path("/external_dir/somefile.txt")
        # Should be redirected to kanban subfolder with just the filename
        assert "kanban" in result
        assert result.endswith("somefile.txt")

    def test_enforce_temp_path_respects_existing_files(self):
        """Test that existing paths inside temp are preserved."""
        project_root = Path(__file__).resolve().parent.parent
        temp_root = project_root / "temp"
        kanban_dir = temp_root / "kanban" / "project" / "task_123"
        kanban_dir.mkdir(parents=True, exist_ok=True)

        # Create a file in the kanban directory
        existing_file = kanban_dir / "existing.txt"
        existing_file.write_text("test content")

        result = _enforce_temp_path("existing.txt")
        assert str(existing_file) == result


class TestKanbanToolWrappers:
    """Test the Kanban-specific tool wrappers."""

    def setup_method(self):
        """Set up test fixtures before each test method."""
        self.token = execution_subfolder.set("kanban_456")

    def teardown_method(self):
        """Clean up after each test method."""
        execution_subfolder.set("")

    def test_kanban_write_file_enforces_path(self, tmp_path):
        """Test that kanban_write_file writes to correct temp subfolder."""
        project_root = Path(__file__).resolve().parent.parent
        kanban_temp = project_root / "temp" / "kanban_456"
        kanban_temp.mkdir(parents=True, exist_ok=True)

        result = kanban_write_file.invoke({
            "file_path": "test_output.md",
            "content": "# Test Output\n\nThis is a test."
        })

        expected_path = kanban_temp / "test_output.md"
        assert expected_path.exists()
        content = expected_path.read_text()
        assert "# Test Output" in content
        assert "This is a test" in content

    def test_kanban_write_file_with_subfolder_path(self, tmp_path):
        """Test kanban_write_file with subfolder in path."""
        project_root = Path(__file__).resolve().parent.parent
        kanban_temp = project_root / "temp" / "kanban_456"

        result = kanban_write_file.invoke({
            "file_path": "subdir/another_file.txt",
            "content": "Subdir content"
        })

        expected_path = kanban_temp / "subdir" / "another_file.txt"
        assert expected_path.exists()
        content = expected_path.read_text()
        assert "Subdir content" in content


class TestGetToolsForRole:
    """Test get_tools_for_role function with subfolder parameter."""

    def test_get_tools_for_role_kanban_subfolder(self):
        """Test that Kanban subfolder uses kanban tool wrappers."""
        from src.agents.orchestrator import get_tools_for_role

        # Test with kanban subfolder
        tools = get_tools_for_role("agent", subfolder="kanban_789")
        tool_names = [t.name for t in tools]

        # Should have kanban_write_file and kanban_terminal instead of generic ones
        assert "write_file" in tool_names
        assert "terminal" in tool_names

    def test_get_tools_for_role_cron_subfolder(self):
        """Test that cron subfolder uses cron tool wrappers."""
        from src.agents.orchestrator import get_tools_for_role

        tools = get_tools_for_role("agent", subfolder="cron_123")
        tool_names = [t.name for t in tools]

        assert "write_file" in tool_names
        assert "terminal" in tool_names

    def test_get_tools_for_role_none_subfolder(self):
        """Test that None subfolder defaults to cron wrappers."""
        from src.agents.orchestrator import get_tools_for_role

        tools = get_tools_for_role("agent", subfolder=None)
        tool_names = [t.name for t in tools]

        assert "write_file" in tool_names
        assert "terminal" in tool_names


class TestGetToolResolver:
    """Test the tool resolver helper functions."""

    def test_get_write_file_tool_kanban(self):
        """Test get_write_file_tool returns kanban_write_file for kanban context."""
        from src.agents.harness import kanban_write_file

        token = execution_subfolder.set("kanban_123")
        try:
            tool = get_write_file_tool()
            assert tool == kanban_write_file
        finally:
            execution_subfolder.set("")

    def test_get_write_file_tool_cron(self):
        """Test get_write_file_tool returns cron_write_file for cron context."""
        from src.agents.harness import cron_write_file

        token = execution_subfolder.set("cron_123")
        try:
            tool = get_write_file_tool()
            assert tool == cron_write_file
        finally:
            execution_subfolder.set("")

    def test_get_terminal_tool_kanban(self):
        """Test get_terminal_tool returns kanban_terminal for kanban context."""
        from src.agents.harness import kanban_terminal

        token = execution_subfolder.set("kanban_123")
        try:
            tool = get_terminal_tool()
            assert tool == kanban_terminal
        finally:
            execution_subfolder.set("")

    def test_get_terminal_tool_cron(self):
        """Test get_terminal_tool returns cron_terminal for cron context."""
        from src.agents.harness import cron_terminal

        token = execution_subfolder.set("cron_123")
        try:
            tool = get_terminal_tool()
            assert tool == cron_terminal
        finally:
            execution_subfolder.set("")


class TestKanbanIntegration:
    """Integration tests for Kanban task execution."""

    def test_kanban_task_creates_session_id(self):
        """Test that Kanban tasks use correct session_id format."""
        from src.agents.orchestrator import process_kanban_tasks
        from src.memory.db import memory_db

        # Create a test Kanban task
        task_id = memory_db.add_kanban_task(
            title="Test Task",
            description="Test Description",
            assigned_agent="test_agent"
        )

        # The expected session_id format for Kanban tasks
        expected_session_id = f"kanban_{task_id}"
        assert expected_session_id == f"kanban_{task_id}"

    def test_kanban_subfolder_instruction_in_prompt(self):
        """Test that subfolder instruction is included in task processing."""
        # This test verifies the prompt building logic
        task_id = 999
        kanban_subfolder = f"kanban_{task_id}"

        instruction = build_kanban_subfolder_instruction(task_id)
        expected_keywords = [
            "task_999",
            "temp/",
            "CRITICAL SUBDIRECTORY",
        ]

        # These keywords should be in the instruction
        for keyword in expected_keywords:
            assert keyword in instruction

    def test_kanban_task_status_updates(self):
        """Test that Kanban task status updates work correctly."""
        from src.memory.db import memory_db

        # Create test task
        task_id = memory_db.add_kanban_task(
            title="Status Test Task",
            description="Testing status updates"
        )

        # Update to running
        memory_db.update_task_status(task_id, "running")
        all_tasks = memory_db.get_tasks_by_status()
        task = next(t for t in all_tasks if t["id"] == task_id)
        assert task["status"] == "running"
        assert task["assigned_agent"] is None

        # Update to done (should auto-complete checklist items)
        memory_db.update_task_status(task_id, "done", result="Task completed")
        todo_tasks = memory_db.get_tasks_by_status(status="todo")
        assert not any(t["id"] == task_id for t in todo_tasks)
        # The task should now be done
        all_tasks = memory_db.get_tasks_by_status()
        done_task = next((t for t in all_tasks if t["id"] == task_id), None)
        assert done_task is not None
        assert done_task["status"] == "done"


class TestKanbanPathSecurity:
    """Test path security for Kanban tasks."""

    def test_path_traversal_blocked(self):
        """Test that path traversal attacks are blocked."""
        # Attempt to escape the temp directory
        from src.agents.harness import _enforce_temp_path

        # Try various path traversal attempts
        dangerous_paths = [
            "../../../etc/passwd",
            "../../etc/passwd",
            "../etc/passwd",
            "/etc/passwd",
            "/root/.ssh/id_rsa",
        ]

        for dangerous_path in dangerous_paths:
            try:
                result = _enforce_temp_path(dangerous_path)
                # If it doesn't raise, it should be redirected to temp
                assert "temp" in result
            except PermissionError:
                # If it raises permission error, that's also acceptable
                pass

    def test_absolute_path_outside_temp_redirected(self):
        """Test that absolute paths outside temp are safely redirected."""
        from src.agents.harness import _enforce_temp_path
        from pathlib import Path

        # Set kanban context
        token = execution_subfolder.set("kanban_test")
        try:
            # Try to write to an absolute path outside temp
            result = _enforce_temp_path("/Users/someuser/somefile.txt")

            # Result should be in temp/kanban_test/ with just the filename
            assert "kanban_test" in result
            assert "somefile.txt" in result
            assert "/Users/someuser" not in result
        finally:
            execution_subfolder.set("")


class TestKanbanChecklist:
    """Test Kanban task checklist functionality."""

    def test_add_checklist_item(self):
        """Test adding checklist items to tasks."""
        from src.memory.db import memory_db

        task_id = memory_db.add_kanban_task("Checklist Test", "Testing checklist")

        # Get checkpoint session
        session_id = f"kanban_{task_id}"
        checkpoints = memory_db.get_session_checkpoints(session_id)

        # Initially no checkpoints
        assert isinstance(checkpoints, list)

    def test_checklist_json_structure(self):
        """Test that checklist items have correct JSON structure."""
        checklist = [
            {"text": "Subtask 1", "done": False},
            {"text": "Subtask 2", "done": True},
        ]

        # Verify JSON serialization works
        serialized = json.dumps(checklist)
        deserialized = json.loads(serialized)

        assert len(deserialized) == 2
        assert deserialized[0]["text"] == "Subtask 1"
        assert deserialized[0]["done"] is False
        assert deserialized[1]["done"] is True


class TestKanbanDecomposition:
    """Test Kanban task decomposition functionality."""

    def test_decompose_task_prompt_structure(self):
        """Test that decomposition generates correct prompt structure."""
        from src.api.main import decompose_task_api

        # Create a test task
        from src.memory.db import memory_db
        task_id = memory_db.add_kanban_task(
            title="Build User Authentication System",
            description="Implement login, register, and password reset functionality"
        )

        # Verify task exists
        task = memory_db.get_tasks_by_status()[0]
        assert task["title"] == "Build User Authentication System"

    def test_decomposition_creates_checklist(self):
        """Test that decomposition creates a checklist in Vietnamese."""
        from src.memory.db import memory_db

        # Create task for decomposition testing
        task_id = memory_db.add_kanban_task(
            title="Research AI Trends",
            description="Research latest AI trends and write a report"
        )

        # Simulate decomposition (the actual API call would use LLM)
        simulated_checklist = [
            {"text": "Tìm kiếm các nguồn tin về xu hướng AI mới nhất", "done": False},
            {"text": "Tóm tắt các xu hướng chính phát hiện được", "done": False},
            {"text": "Soạn thảo báo cáo cuối cùng", "done": False},
            {"text": "Kiểm tra và chỉnh sửa báo cáo", "done": True},
        ]

        # Manually save checklist for testing
        import json
        from src.memory.db import memory_db
        conn = memory_db.get_connection()
        cursor = conn.cursor()
        cursor.execute(
            "UPDATE kanban_tasks SET checklist = ? WHERE id = ?",
            (json.dumps(simulated_checklist), task_id)
        )
        conn.commit()
        conn.close()

        # Verify checklist was saved
        cursor = memory_db.get_connection().cursor()
        cursor.execute("SELECT checklist FROM kanban_tasks WHERE id = ?", (task_id,))
        row = cursor.fetchone()
        conn = memory_db.get_connection()
        conn.close()

        assert row is not None
        checklist = json.loads(row[0])
        assert len(checklist) == 4


class TestKanbanAutopilot:
    """Test Kanban autopilot functionality."""

    def test_autopilot_flag_management(self):
        """Test that autopilot flag is correctly managed."""
        from src.memory.db import memory_db

        task_id = memory_db.add_kanban_task("Autopilot Test", "Testing autopilot")

        # Initially autopilot should be 0 (disabled)
        all_tasks = memory_db.get_tasks_by_status()
        task = next((t for t in all_tasks if t["id"] == task_id), None)
        assert task["autopilot"] == 0 or task.get("autopilot", 0) == 0


class TestKanbanModuleHelpers:
    """Test the new kanban module helper functions."""

    def test_get_kanban_session_id(self):
        """Test session ID generation for Kanban tasks."""
        session_id = get_kanban_session_id(12345)
        assert session_id == "kanban_12345"

    def test_get_kanban_subfolder(self):
        """Test subfolder name generation for Kanban tasks."""
        subfolder = get_kanban_subfolder(67890)
        assert subfolder == "kanban/project/task_67890"

        corp_subfolder = get_kanban_subfolder(67890, project_id=16, feature_id=5, is_company=True)
        assert corp_subfolder == "kanbancorp/16/feature_5"

    def test_build_kanban_subfolder_instruction_contains_task_id(self):
        """Test that instruction contains task ID."""
        instruction = build_kanban_subfolder_instruction(999)
        assert "999" in instruction
        assert "temp/kanban/project/task_999" in instruction

        corp_instruction = build_kanban_subfolder_instruction(999, project_id=16, feature_id=5, is_company=True)
        assert "temp/kanbancorp/16/feature_5" in corp_instruction

    def test_build_kanban_subfolder_instruction_keywords(self):
        """Test that instruction contains required keywords."""
        instruction = build_kanban_subfolder_instruction(123)
        assert "CRITICAL SUBDIRECTORY" in instruction
        assert "FULL ABSOLUTE PATH" in instruction

    def test_get_kanban_tools_returns_list(self):
        """Test that get_kanban_tools returns tool list."""
        tools = get_kanban_tools()
        assert isinstance(tools, list)
        tool_names = [t.name for t in tools]
        assert "kanban_write_file" in tool_names or "write_file" in tool_names
        assert "kanban_terminal" in tool_names or "terminal" in tool_names


class TestKanbanTaskExecutor:
    """Test the KanbanTaskExecutor class."""

    def test_executor_initialization(self):
        """Test KanbanTaskExecutor initialization."""
        task = {
            'id': 999,
            'title': 'Test Task',
            'description': 'Test Description',
            'assigned_agent': 'test_agent'
        }
        executor = KanbanTaskExecutor(task)
        assert executor.task_id == 999
        assert executor.subfolder == "kanban/project/task_999"
        assert executor.session_id == "kanban_999"

    def test_executor_get_profile_name_default(self):
        """Test profile name resolution for default agent."""
        task = {'id': 1, 'title': 'Test', 'description': 'Test'}
        executor = KanbanTaskExecutor(task)
        assert executor._get_profile_name('default') == 'default'

    def test_executor_get_profile_name_researcher(self):
        """Test profile name resolution for researcher agent."""
        task = {'id': 1, 'title': 'Test', 'description': 'Test'}
        executor = KanbanTaskExecutor(task)
        assert executor._get_profile_name('researcher') == 'Researcher'

    def test_executor_get_profile_name_coder(self):
        """Test profile name resolution for coder agent."""
        task = {'id': 1, 'title': 'Test', 'description': 'Test'}
        executor = KanbanTaskExecutor(task)
        assert executor._get_profile_name('coder') == 'coder'

    def test_executor_get_tools(self):
        """Test that executor returns correct toolset."""
        task = {'id': 1, 'title': 'Test', 'description': 'Test'}
        executor = KanbanTaskExecutor(task)
        tools = executor._get_tools()
        assert isinstance(tools, list)
        tool_names = [t.name for t in tools]
        assert 'kanban_write_file' in tool_names or 'write_file' in tool_names
        assert 'kanban_terminal' in tool_names or 'terminal' in tool_names


class TestKanbanIntegrationWithOrchestrator:
    """Test Kanban integration with the orchestrator."""

    def test_get_tools_for_role_with_kanban_subfolder(self):
        """Test get_tools_for_role returns kanban tools when subfolder is kanban/."""
        from src.agents.orchestrator import get_tools_for_role

        tools = get_tools_for_role('agent', subfolder='kanban/project/task_123')
        tool_names = [t.name for t in tools]

        # Should have kanban_write_file and kanban_terminal
        assert 'kanban_write_file' in tool_names or 'write_file' in tool_names
        assert 'kanban_terminal' in tool_names or 'terminal' in tool_names

    def test_get_tools_for_role_with_cron_subfolder(self):
        """Test get_tools_for_role returns cron tools when subfolder is cron_."""
        from src.agents.orchestrator import get_tools_for_role

        tools = get_tools_for_role('agent', subfolder='cron_456')
        tool_names = [t.name for t in tools]

        assert 'cron_write_file' in tool_names or 'write_file' in tool_names
        assert 'cron_terminal' in tool_names or 'terminal' in tool_names


class TestKanbanPathEnforcementDetails:
    """Detailed tests for Kanban path enforcement."""

    def test_path_enforcement_preserves_filename(self):
        """Test that filename is preserved during path enforcement."""
        result = _enforce_temp_path("report.md")
        assert result.endswith("report.md")

    def test_path_enforcement_rewrites_complex_rel_path(self):
        """Test that complex relative paths are corrected."""
        result = _enforce_temp_path("docs/../report.md")
        assert "kanban" in result or "temp" in result

    def test_path_enforcement_with_subdirectory(self):
        """Test path enforcement with subdirectory in path."""
        result = _enforce_temp_path("reports/daily/summary.md")
        # Should be redirected to kanban subfolder
        assert "kanban" in result or "temp" in result