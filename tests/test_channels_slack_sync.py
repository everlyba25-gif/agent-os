import os
import json
import pytest
from src.api.channels_router import sync_channels_to_env

def test_sync_channels_to_env_with_slack(isolate_db):
    # Save original env and .env file content
    orig_token = os.environ.get("SLACK_BOT_TOKEN")
    orig_secret = os.environ.get("SLACK_SIGNING_SECRET")
    orig_team = os.environ.get("SLACK_TEAM_ID")
    orig_users = os.environ.get("SLACK_ALLOWED_USERS")

    env_path = os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env")
    orig_env_file_content = None
    if os.path.exists(env_path):
        with open(env_path, "r", encoding="utf-8") as f:
            orig_env_file_content = f.read()

    try:
        # Add a Slack channel to DB and activate it
        chan_id = isolate_db.add_channel(
            platform="Slack",
            bot_token="xoxb-test-token-12345",
            webhook_url=json.dumps({
                "signing_secret": "secret_abc_789",
                "team_id": "T_TEST_123",
                "allowed_users": "U_ALEX,U_BOB"
            })
        )
        isolate_db.update_channel_status(chan_id, "active")

        # Call sync
        sync_channels_to_env()

        # Verify environment variables were updated
        assert os.environ.get("SLACK_BOT_TOKEN") == "xoxb-test-token-12345"
        assert os.environ.get("SLACK_SIGNING_SECRET") == "secret_abc_789"
        assert os.environ.get("SLACK_TEAM_ID") == "T_TEST_123"
        assert os.environ.get("SLACK_ALLOWED_USERS") == "U_ALEX,U_BOB"
    finally:
        # Clean up environment to avoid leaking into other tests
        for k, v in [
            ("SLACK_BOT_TOKEN", orig_token),
            ("SLACK_SIGNING_SECRET", orig_secret),
            ("SLACK_TEAM_ID", orig_team),
            ("SLACK_ALLOWED_USERS", orig_users)
        ]:
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v

        if orig_env_file_content is not None and os.path.exists(env_path):
            with open(env_path, "w", encoding="utf-8") as f:
                f.write(orig_env_file_content)
