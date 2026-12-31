import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from poledoc.models import Project, Topic, TutorSession, TutorMessage
from poledoc.session import SessionLocal

@pytest.fixture
def client():
    return TestClient(app)

@pytest.fixture
def db():
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()

@pytest.mark.requires_postgres
def test_documents_project_crud(client, db):
    # 1. Create project
    res = client.post("/api/projects", json={"name": "Test Project Unique Path", "description": "Desc"})
    assert res.status_code == 200
    data = res.json()
    assert "id" in data
    assert data["name"] == "Test Project Unique Path"
    project_id = data["id"]

    # 2. List projects
    res = client.get("/api/projects")
    assert res.status_code == 200
    projects = res.json()
    assert any(p["id"] == project_id for p in projects)

    # Clean up project
    db_proj = db.query(Project).filter(Project.id == project_id).first()
    if db_proj:
        db.delete(db_proj)
        db.commit()

@pytest.mark.requires_postgres
def test_documents_topic_crud(client, db):
    # Create test project first
    res = client.post("/api/projects", json={"name": "Test Topic Project", "description": ""})
    project_id = res.json()["id"]

    # 1. Create topic
    res = client.post("/api/topics", json={
        "uid": "test-topic-uid-123",
        "name": "Test Topic Name",
        "type": "topic",
        "parent_id": None,
        "color": "#ff0000",
        "path": "/test",
        "expanded": True,
        "project_id": project_id
    })
    assert res.status_code == 200
    topic_data = res.json()
    assert topic_data["uid"] == "test-topic-uid-123"
    topic_db_id = topic_data["id"]

    # 2. List topics
    res = client.get("/api/topics")
    assert res.status_code == 200
    topics = res.json()
    assert any(t["id"] == "test-topic-uid-123" for t in topics)

    # 3. Update topic
    res = client.put("/api/topics/test-topic-uid-123", json={
        "name": "Updated Topic Name",
        "color": "#00ff00"
    })
    assert res.status_code == 200
    assert res.json() == {"ok": True}

    # Verify update
    db_topic = db.query(Topic).filter(Topic.uid == "test-topic-uid-123").first()
    assert db_topic.name == "Updated Topic Name"
    assert db_topic.color == "#00ff00"

    # 4. Delete topic
    res = client.delete("/api/topics/test-topic-uid-123")
    assert res.status_code == 200
    assert res.json() == {"ok": True}

    # Clean up project
    db_proj = db.query(Project).filter(Project.id == project_id).first()
    if db_proj:
        db.delete(db_proj)
        db.commit()

@pytest.mark.requires_postgres
def test_tutor_sessions_crud(client, db):
    # Create test project
    res = client.post("/api/projects", json={"name": "Test Session Project", "description": ""})
    project_id = res.json()["id"]

    # 1. Create tutor session
    res = client.post("/api/sessions", json={
        "title": "Tutor Session 1",
        "mode": "chat",
        "projectId": project_id
    })
    assert res.status_code == 200
    session_data = res.json()
    assert session_data["title"] == "Tutor Session 1"
    session_id = session_data["id"]

    # 2. List tutor sessions
    res = client.get("/api/sessions", params={"mode": "chat"})
    assert res.status_code == 200
    sessions = res.json()
    assert any(s["id"] == session_id for s in sessions)

    # 3. Get session messages (empty initially)
    res = client.get(f"/api/sessions/{session_id}/messages")
    assert res.status_code == 200
    assert res.json()["messages"] == []

    # 4. Delete session
    res = client.delete(f"/api/sessions/{session_id}")
    assert res.status_code == 200
    assert res.json() == {"success": True}

    # Clean up project
    db_proj = db.query(Project).filter(Project.id == project_id).first()
    if db_proj:
        db.delete(db_proj)
        db.commit()


@pytest.mark.requires_postgres
def test_okf_export_and_import(client, db):
    from poledoc.models import Node, Edge, EntitySynonym

    # 1. Create project A
    res = client.post("/api/projects", json={"name": "OKF Test Project A", "description": "Export Source"})
    assert res.status_code == 200
    proj_a_id = res.json()["id"]

    try:
        # Add a node and synonym
        node1 = Node(project_id=proj_a_id, type="Khái niệm", name="Đại số tuyến tính", description="Môn toán nghiên cứu không gian vector", properties={"level": "Đại học"})
        node2 = Node(project_id=proj_a_id, type="Khái niệm", name="Ma trận", description="Mảng hai chiều", properties={})
        db.add_all([node1, node2])
        db.commit()
        db.refresh(node1)
        db.refresh(node2)

        edge1 = Edge(project_id=proj_a_id, source_node_id=node1.id, target_node_id=node2.id, type="CHỨA_KHÁI_NIỆM", description="Đại số tuyến tính bao gồm ma trận")
        syn1 = EntitySynonym(project_id=proj_a_id, node_type="Khái niệm", name_a="Đại số tuyến tính", name_b="Linear Algebra")
        db.add_all([edge1, syn1])
        db.commit()

        # 2. Export OKF
        res = client.get(f"/api/projects/{proj_a_id}/okf/export")
        assert res.status_code == 200
        okf_data = res.json()
        assert okf_data["format"] == "OpenKnowledgeFormat/1.0"
        assert okf_data["metadata"]["node_count"] == 2
        assert okf_data["metadata"]["edge_count"] == 1
        assert okf_data["metadata"]["synonym_count"] == 1

        # 3. Create project B and import OKF
        res_b = client.post("/api/projects", json={"name": "OKF Test Project B", "description": "Import Target"})
        proj_b_id = res_b.json()["id"]

        try:
            res_import = client.post(f"/api/projects/{proj_b_id}/okf/import", json=okf_data)
            assert res_import.status_code == 200
            import_result = res_import.json()
            assert import_result["success"] is True
            assert import_result["nodes_imported"] == 2
            assert import_result["edges_imported"] == 1
            assert import_result["synonyms_imported"] == 1

            # Verify Nodes in Project B
            nodes_b = db.query(Node).filter(Node.project_id == proj_b_id).all()
            assert len(nodes_b) == 2
            node_names = {n.name for n in nodes_b}
            assert "Đại số tuyến tính" in node_names
            assert "Ma trận" in node_names

        finally:
            proj_b = db.query(Project).filter(Project.id == proj_b_id).first()
            if proj_b:
                db.delete(proj_b)
                db.commit()

    finally:
        proj_a = db.query(Project).filter(Project.id == proj_a_id).first()
        if proj_a:
            db.delete(proj_a)
            db.commit()


@pytest.mark.requires_postgres
@pytest.mark.anyio
async def test_wiki_service_ingestion_fix(db, monkeypatch):
    from unittest.mock import AsyncMock
    from poledoc.services.wiki_service import wiki_service
    from poledoc.models import Project
    from poledoc.services.llm import llm_service

    mock_concepts = '[{"title": "Mệnh đề toán học", "content": "Khái niệm Mệnh đề toán học"}]'
    monkeypatch.setattr(llm_service, "generate_text", AsyncMock(return_value=mock_concepts))

    project = Project(name="Wiki Test Project", description="Testing wiki ingestion")
    db.add(project)
    db.commit()
    db.refresh(project)

    try:
        # Test update_wiki_on_ingestion doesn't raise UnboundLocalError
        await wiki_service.initialize_wiki(project.id, db)
        await wiki_service.update_wiki_on_ingestion(
            project_id=project.id,
            doc_name="test_math.pdf",
            full_text="Khái niệm Mệnh đề toán học là một khẳng định đúng hoặc sai.",
            db=db
        )
        pages = await wiki_service.list_wiki_pages(project.id, db)
        assert len(pages) >= 2  # index.md, log.md, and at least one concept/summary
        # Check that concept page has valid OKF frontmatter
        concept_page = [p for p in pages if "Mệnh đề" in p.title][0]
        from poledoc.services.okf_bundle_service import okf_bundle_service
        fm, body = okf_bundle_service.parse_okf_markdown(concept_page.content)
        assert fm["type"] == "Concept"
        assert fm["title"] == "Mệnh đề toán học"
        assert "Mệnh đề toán học" in body
    finally:
        db.delete(project)
        db.commit()


@pytest.mark.requires_postgres
@pytest.mark.anyio
async def test_wiki_page_okf_frontmatter_support(db):
    from poledoc.services.wiki_service import wiki_service
    from poledoc.services.okf_bundle_service import okf_bundle_service
    from poledoc.models import Project

    project = Project(name="Wiki FM Test", description="Testing wiki frontmatter")
    db.add(project)
    db.commit()
    db.refresh(project)

    try:
        title = "Khái niệm Học máy"
        body = "# Học máy\n\nĐịnh nghĩa học máy chi tiết."
        fm = {"type": "Concept", "title": title, "status": "active", "trust": "generated"}
        content = okf_bundle_service.serialize_okf_markdown(fm, body)

        page = await wiki_service.save_wiki_page(project.id, title, content, db)
        assert page is not None
        assert "type: Concept" in page.content
        
        parsed_fm, parsed_body = okf_bundle_service.parse_okf_markdown(page.content)
        assert parsed_fm["type"] == "Concept"
        assert "# Học máy" in parsed_body
    finally:
        db.delete(project)
        db.commit()

