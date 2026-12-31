import io
import uuid
import zipfile
import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from poledoc.models import Project, Node, Edge, EntitySynonym
from poledoc.session import SessionLocal

client = TestClient(app)

@pytest.mark.requires_postgres
def test_okf_bundle_zip_export_and_import():
    db = SessionLocal()
    unique_id = uuid.uuid4().hex[:6]
    name_a = f"OKF Bundle Test A {unique_id}"
    name_b = f"OKF Bundle Test B {unique_id}"

    # 1. Create project with nodes and edges
    res = client.post("/api/projects", json={"name": name_a, "description": "Source"})
    assert res.status_code == 200
    proj_a_id = res.json()["id"]

    try:
        node1 = Node(project_id=proj_a_id, type="Công nghệ", name="GraphRAG", description="Hybrid Graph RAG")
        node2 = Node(project_id=proj_a_id, type="Công nghệ", name="LLM", description="Large Language Model")
        db.add_all([node1, node2])
        db.commit()
        db.refresh(node1)
        db.refresh(node2)

        edge1 = Edge(project_id=proj_a_id, source_node_id=node1.id, target_node_id=node2.id, type="SỬ_DỤNG", description="GraphRAG dùng LLM")
        syn1 = EntitySynonym(project_id=proj_a_id, node_type="Công nghệ", name_a="GraphRAG", name_b="Graph RAG")
        db.add_all([edge1, syn1])
        db.commit()

        # 2. Export as bundle zip
        res_export = client.get(f"/api/projects/{proj_a_id}/okf/bundle/export")
        assert res_export.status_code == 200
        assert "zip" in res_export.headers.get("content-type", "").lower()

        # Verify zip content
        zip_buf = io.BytesIO(res_export.content)
        with zipfile.ZipFile(zip_buf, "r") as zf:
            names = zf.namelist()
            assert "catalog.json" in names
            assert "README.md" in names
            assert any("GraphRAG" in n for n in names)
            
            # Check YAML frontmatter inside a node file
            node_file = [n for n in names if "GraphRAG.md" in n or "graphrag.md" in n.lower()][0]
            content = zf.read(node_file).decode("utf-8")
            assert "type:" in content
            assert "GraphRAG" in content
            assert "SỬ_DỤNG" in content or "LLM" in content

        # 3. Create target project B and import bundle
        res_b = client.post("/api/projects", json={"name": name_b, "description": "Target"})
        assert res_b.status_code == 200
        proj_b_id = res_b.json()["id"]

        try:
            files = {"file": ("bundle.zip", res_export.content, "application/zip")}
            res_import = client.post(f"/api/projects/{proj_b_id}/okf/bundle/import", files=files)
            assert res_import.status_code == 200
            data = res_import.json()
            assert data["success"] is True
            assert data["nodes_imported"] >= 2
            assert data["edges_imported"] >= 1
            assert data["synonyms_imported"] >= 1

            # Verify nodes and edges in target project B
            nodes_b = db.query(Node).filter(Node.project_id == proj_b_id).all()
            assert len(nodes_b) == 2
            b_names = {n.name for n in nodes_b}
            assert "GraphRAG" in b_names
            assert "LLM" in b_names

            edges_b = db.query(Edge).filter(Edge.project_id == proj_b_id).all()
            assert len(edges_b) == 1
            assert edges_b[0].type == "SỬ_DỤNG"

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
        db.close()
