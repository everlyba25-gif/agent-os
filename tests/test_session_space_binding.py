import pytest

def test_session_space_lifecycle(client, isolate_db):
    sid = "test_sess_binding_001"
    
    # 1. Create a pure session without space_id
    res = client.post("/chat/session", json={
        "session_id": sid,
        "title": "Pure Chat Session",
        "profile_name": "Book-Writer"
    })
    assert res.status_code == 200
    session_data = isolate_db.get_session(sid)
    assert session_data is not None
    assert session_data.get("space_id") is None

    # Check GET endpoint
    res_get = client.get(f"/chat/session/{sid}")
    assert res_get.status_code == 200
    assert res_get.json()["space_id"] is None

    # 2. Bind session to a living space via PATCH
    res_patch = client.patch(f"/chat/session/{sid}", json={
        "space_id": "space_test_novel_456"
    })
    assert res_patch.status_code == 200
    session_data = isolate_db.get_session(sid)
    assert session_data is not None
    assert session_data.get("space_id") == "space_test_novel_456"

    # Check GET endpoint returns updated space_id
    res_get = client.get(f"/chat/session/{sid}")
    assert res_get.status_code == 200
    assert res_get.json()["space_id"] == "space_test_novel_456"

    # 3. Unbind session from living space by sending empty string
    res_unbind = client.patch(f"/chat/session/{sid}", json={
        "space_id": ""
    })
    assert res_unbind.status_code == 200
    session_data = isolate_db.get_session(sid)
    assert session_data is not None
    assert session_data.get("space_id") is None

    # Check GET endpoint returns None space_id after unbinding
    res_get = client.get(f"/chat/session/{sid}")
    assert res_get.status_code == 200
    assert res_get.json()["space_id"] is None
