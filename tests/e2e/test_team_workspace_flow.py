import asyncio
import pytest
from unittest.mock import patch, MagicMock, AsyncMock
from fastapi.testclient import TestClient
from src.api.main import app
from src.agents.harness import get_workspace_path

client = TestClient(app)

def test_full_team_workspace_lifecycle_e2e():
    async def _run():
        crew_id = "crew_e2e_01"

        # 1. Create crew
        r_create = client.post("/api/v1/crews", json={
            "id": crew_id,
            "name": "E2E Testing Crew",
            "chief_of_staff_id": "emp_projects_manager_01"
        })
        assert r_create.status_code == 200

        # Mock Chief of Staff LLM call
        mock_llm_response = MagicMock()
        mock_llm_response.content = "Đã phân tích yêu cầu. @senior_developer hãy viết code diff."

        with patch("src.agents.collaboration.chief_of_staff.get_llm") as mock_get_llm:
            mock_client = AsyncMock()
            mock_client.with_structured_output = None
            mock_client.ainvoke.return_value = mock_llm_response
            mock_get_llm.return_value = mock_client

            # 2. User sends goal
            r_msg = client.post(f"/api/v1/crews/{crew_id}/messages", json={
                "sender_id": "user",
                "sender_name": "Admin",
                "content": "Hãy làm tính năng rate limiter cho API"
            })
            assert r_msg.status_code == 200

            # Wait for background task to complete CoS reasoning
            await asyncio.sleep(0.3)

            # 3. Verify specs.md generated
            r_specs = client.get(f"/api/v1/crews/{crew_id}/artifacts/specs")
            assert r_specs.status_code == 200
            assert r_specs.json()["exists"] is True

            # 4. Simulate Specialist completing diff
            diff_p = get_workspace_path(crew_id, zone="shared", filename="diff.patch")
            diff_p.write_text("--- a/api.py\n+++ b/api.py\n@@ -1 +1,2 @@\n+rate_limit = 100", encoding="utf-8")

            r_diff = client.get(f"/api/v1/crews/{crew_id}/artifacts/diff")
            assert r_diff.status_code == 200
            assert "rate_limit = 100" in r_diff.json()["content"]

            # 5. Verify message history contains both user and CoS responses
            r_history = client.get(f"/api/v1/crews/{crew_id}/messages")
            assert r_history.status_code == 200
            msgs = r_history.json()
            assert len(msgs) >= 2
            senders = [m["sender_name"] for m in msgs]
            assert "Admin" in senders
            assert any("Hermes" in s or "Chief" in s for s in senders)

    asyncio.run(_run())
