import pytest
import time
from unittest.mock import MagicMock
from src.agents.workflows.retry import execute_with_node_retry, is_retryable_exception

def test_is_retryable_exception():
    assert is_retryable_exception(Exception("Rate limit 429 exceeded")) is True
    assert is_retryable_exception(Exception("Connection timeout")) is True
    assert is_retryable_exception(ValueError("Invalid syntax")) is False

def test_execute_with_node_retry_eventual_success():
    mock_func = MagicMock(side_effect=[Exception("Rate limit 429"), Exception("Timeout 503"), "Success Payload"])
    retry_events = []
    def on_retry(attempt, delay, exc):
        retry_events.append((attempt, delay, str(exc)))

    result = execute_with_node_retry(
        mock_func,
        max_retries=3,
        initial_delay=0.01,
        backoff=1.5,
        on_retry=on_retry
    )
    assert result == "Success Payload"
    assert mock_func.call_count == 3
    assert len(retry_events) == 2

def test_execute_with_node_retry_exhausted():
    mock_func = MagicMock(side_effect=Exception("Permanent 429 overload"))
    with pytest.raises(RuntimeError) as exc_info:
        execute_with_node_retry(mock_func, max_retries=2, initial_delay=0.01, backoff=1.0)
    assert "exceeded maximum 2 retries" in str(exc_info.value)

def test_execute_with_node_retry_unretryable_exception():
    mock_func = MagicMock(side_effect=ValueError("Invalid syntax error"))
    retry_events = []
    def on_retry(attempt, delay, exc):
        retry_events.append((attempt, delay, str(exc)))

    with pytest.raises(RuntimeError) as exc_info:
        execute_with_node_retry(
            mock_func,
            max_retries=3,
            initial_delay=0.01,
            on_retry=on_retry
        )
    assert "unretryable error" in str(exc_info.value)
    assert mock_func.call_count == 1
    assert len(retry_events) == 0

