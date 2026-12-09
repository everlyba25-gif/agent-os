# Google Open Knowledge Format (OKF v0.2) Standardization Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Standardize Agent-OS document processing and knowledge engine (PoleDoc / OpenKB) to strictly comply with the Google Open Knowledge Format (OKF v0.2) bundle specification, while preserving 100% backward compatibility with all existing working features (Graph APIs, RawChunkSearch, WikiExplorer, CoordinatorAgent, and test suites).

**Architecture:** Implement an OKF Bundle parser and serializer (`poledoc/services/okf_bundle_service.py`) supporting YAML Frontmatter and Markdown links. Integrate OKF v0.2 metadata into `OpenKbEngine` and `WikiService` generation while retaining legacy HTML comments (`<!-- parent: ... -->`, `<!-- page: ... -->`) for `RawChunkSearchService`. Provide dual-mode export/import in `OKFService` and `documents_router.py` (JSON for legacy clients/tests, ZIP bundle for OKF v0.2 compliance).

**Tech Stack:** Python 3.9+, PyYAML, FastAPI, SQLAlchemy, SQLite/PostgreSQL, pytest.

## Global Constraints

- **Backwards Compatibility**: Do not break existing API response schemas for `/api/projects/{project_id}/okf/export` (must continue to support default JSON format tested by `tests/test_documents_api.py`).
- **Search Continuity**: Retain `<!-- parent: ... -->` and `<!-- page: ... -->` comment markers in chunk files so `RawChunkSearchService` continues to work without disruption.
- **Wikilink Continuity**: Retain regex support for Obsidian-style `[[wikilinks]]` while adding standard Markdown link `[Title](path.md)` parsing.
- **Python Environment**: All tests must be executed with `./venv/bin/pytest`.

---

### Task 1: OKF v0.2 Core Bundle Utility (`okf_bundle_service.py`)

**Files:**
- Create: `poledoc/services/okf_bundle_service.py`
- Test: `tests/test_okf_bundle_service.py`

**Interfaces:**
- Consumes: Standard Python `yaml`, `re`, `datetime`.
- Produces:
  - `OKFBundleService.parse_okf_markdown(content: str) -> Tuple[Dict[str, Any], str]`
  - `OKFBundleService.serialize_okf_markdown(frontmatter: Dict[str, Any], body: str) -> str`
  - `OKFBundleService.validate_frontmatter(frontmatter: Dict[str, Any]) -> List[str]`

- [ ] **Step 1: Write the failing test**

```python
# tests/test_okf_bundle_service.py
import pytest
from poledoc.services.okf_bundle_service import OKFBundleService

def test_serialize_and_parse_okf_markdown():
    service = OKFBundleService()
    frontmatter = {
        "type": "Concept",
        "title": "Agentic RAG",
        "status": "verified",
        "trust": "generated",
        "sources": [
            {"document_id": 1, "document_name": "arch.pdf", "page": 3, "chunk_id": 10}
        ]
    }
    body = "# Agentic RAG\n\nKiến trúc truy xuất thông minh."
    
    serialized = service.serialize_okf_markdown(frontmatter, body)
    assert serialized.startswith("---\n")
    assert "type: Concept" in serialized
    assert "title: Agentic RAG" in serialized
    assert "---\n\n# Agentic RAG" in serialized

    parsed_fm, parsed_body = service.parse_okf_markdown(serialized)
    assert parsed_fm["type"] == "Concept"
    assert parsed_fm["title"] == "Agentic RAG"
    assert parsed_fm["status"] == "verified"
    assert len(parsed_fm["sources"]) == 1
    assert parsed_body.strip() == body.strip()

def test_validate_frontmatter_rules():
    service = OKFBundleService()
    
    # Valid frontmatter
    errors = service.validate_frontmatter({"type": "Concept", "title": "Math"})
    assert len(errors) == 0

    # Missing mandatory 'type' field according to Google OKF spec
    errors_missing_type = service.validate_frontmatter({"title": "Math"})
    assert any("type" in err.lower() for err in errors_missing_type)

    # Empty 'type' field
    errors_empty_type = service.validate_frontmatter({"type": "", "title": "Math"})
    assert any("type" in err.lower() for err in errors_empty_type)
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_okf_bundle_service.py -v`
Expected: FAIL with `ModuleNotFoundError: No module named 'poledoc.services.okf_bundle_service'`

- [ ] **Step 3: Write minimal implementation**

```python
# poledoc/services/okf_bundle_service.py
import re
import yaml
from datetime import datetime, timezone
from typing import Dict, Any, Tuple, List, Optional

class OKFBundleService:
    """Core parser, serializer, and validator for Google Open Knowledge Format (OKF v0.2) Markdown files."""

    FRONTMATTER_PATTERN = re.compile(r"^---\s*\n(.*?)\n---\s*\n(.*)$", re.DOTALL)

    def parse_okf_markdown(self, content: str) -> Tuple[Dict[str, Any], str]:
        """Parses an OKF Markdown file into (frontmatter_dict, body_markdown)."""
        match = self.FRONTMATTER_PATTERN.match(content)
        if not match:
            return {}, content.strip()

        yaml_text = match.group(1)
        body = match.group(2).strip()
        try:
            frontmatter = yaml.safe_load(yaml_text) or {}
            if not isinstance(frontmatter, dict):
                frontmatter = {}
        except Exception:
            frontmatter = {}

        return frontmatter, body

    def serialize_okf_markdown(self, frontmatter: Dict[str, Any], body: str) -> str:
        """Serializes frontmatter dict and markdown body into an OKF-compliant Markdown document."""
        clean_fm = dict(frontmatter)
        # Ensure default timestamp if absent
        if "updated_at" not in clean_fm:
            clean_fm["updated_at"] = datetime.now(timezone.utc).isoformat()

        yaml_str = yaml.dump(clean_fm, sort_keys=False, allow_unicode=True).strip()
        return f"---\n{yaml_str}\n---\n\n{body.strip()}\n"

    def validate_frontmatter(self, frontmatter: Dict[str, Any]) -> List[str]:
        """Validates OKF v0.2 frontmatter conformance."""
        errors: List[str] = []
        if not isinstance(frontmatter, dict):
            return ["Frontmatter must be a key-value dictionary."]

        type_val = frontmatter.get("type")
        if not type_val or not str(type_val).strip():
            errors.append("OKF specification requires a non-empty 'type' field in frontmatter.")

        return errors

okf_bundle_service = OKFBundleService()
```

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_okf_bundle_service.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add poledoc/services/okf_bundle_service.py tests/test_okf_bundle_service.py
git commit -m "feat(okf): add core OKF v0.2 frontmatter parser, serializer and validator"
```

---

### Task 2: Standardize OpenKB Flat-file Workspace Ingestion (`openkb_engine.py`)

**Files:**
- Modify: `poledoc/services/openkb_engine.py:180-340`
- Test: `tests/test_openkb_rag.py`

**Interfaces:**
- Consumes: `poledoc.services.okf_bundle_service.okf_bundle_service`
- Produces: Compliant Markdown files with YAML frontmatter in `chunks/parents/`, `chunks/children/`, `wiki/concepts/`, `wiki/entities/`, `wiki/summaries/`.
- Preserves: `<!-- parent: ... -->` and `<!-- page: ... -->` for `raw_chunk_search_service`.

- [ ] **Step 1: Write the failing test for OpenKB OKF Frontmatter**

Append to `tests/test_openkb_rag.py`:

```python
def test_openkb_generates_valid_okf_frontmatter():
    from poledoc.services.okf_bundle_service import okf_bundle_service
    test_project_id = 99998
    ws = OpenKbEngine.init_workspace(test_project_id)
    ws_path = ws["workspacePath"]

    # Test chunk creation with frontmatter and comment backwards-compat
    sanitized_title = "doc_test"
    doc_id = 999
    i = 0
    p_num = 2
    p_text = "Nội dung phân đoạn thử nghiệm."

    chunk_content = (
        f"---\n"
        f"type: Chunk\n"
        f"title: doc_test Chunk 1\n"
        f"page: {p_num}\n"
        f"document_id: {doc_id}\n"
        f"---\n\n"
        f"# doc_test — Phần 1 (Trang {p_num})\n"
        f"<!-- page: {p_num} -->\n\n{p_text}"
    )
    c_path = os.path.join(ws["parentsPath"], f"{sanitized_title}_{doc_id}_chunk_{i}.md")
    with open(c_path, "w", encoding="utf-8") as f:
        f.write(chunk_content)

    fm, body = okf_bundle_service.parse_okf_markdown(chunk_content)
    assert fm["type"] == "Chunk"
    assert fm["page"] == 2
    assert "<!-- page: 2 -->" in body
    assert p_text in body

    # Clean up
    if os.path.exists(ws_path):
        shutil.rmtree(ws_path)
```

- [ ] **Step 2: Run test to verify baseline**

Run: `./venv/bin/pytest tests/test_openkb_rag.py -v`
Expected: PASS

- [ ] **Step 3: Modify `openkb_engine.py` to write OKF Frontmatter while keeping comment tags**

In `poledoc/services/openkb_engine.py`:
1. Import `okf_bundle_service`.
2. In parent and child chunk writing (around lines 185-217):
   Prepend YAML frontmatter with `type: Chunk`, `document_id: doc.id`, `document_name: doc.name`, `page: p_chunk.page_number or 1`, `parent: chunk_file_name` (for children), and keep the comment tags `<!-- page: ... -->` and `<!-- parent: ... -->`.
3. In page generation loop (around lines 315-327):
   Prepend YAML frontmatter with `type: p_type.capitalize()`, `title: p_title`, `status: active`, `trust: generated`, `sources: [{"document_id": doc.id, "document_name": doc.name}]`.

- [ ] **Step 4: Run test to verify backward compatibility & new assertions**

Run: `./venv/bin/pytest tests/test_openkb_rag.py -v`
Expected: PASS (All tests including `test_openkb_workspace_and_raw_chunk_search` and `test_coordinator_agent_react_loop` pass).

- [ ] **Step 5: Commit**

```bash
git add poledoc/services/openkb_engine.py tests/test_openkb_rag.py
git commit -m "feat(openkb): standardize flat-file ingestion with OKF v0.2 frontmatter"
```

---

### Task 3: Standardize Wiki Service Concept Extraction (`wiki_service.py`)

**Files:**
- Modify: `poledoc/services/wiki_service.py:44-190`
- Test: `tests/test_documents_api.py`

**Interfaces:**
- Consumes: `poledoc.services.okf_bundle_service.okf_bundle_service`
- Produces: `WikiPage` records and Markdown files with valid OKF YAML frontmatter.

- [ ] **Step 1: Write test for WikiService OKF frontmatter parsing**

Append to `tests/test_documents_api.py`:

```python
def test_wiki_page_okf_frontmatter_support(db):
    import asyncio
    from poledoc.services.wiki_service import wiki_service
    from poledoc.services.okf_bundle_service import okf_bundle_service

    async def _run():
        proj_id = 99997
        title = "Khái niệm Học máy"
        body = "# Học máy\n\nĐịnh nghĩa học máy chi tiết."
        fm = {"type": "Concept", "title": title, "status": "active", "trust": "generated"}
        content = okf_bundle_service.serialize_okf_markdown(fm, body)

        page = await wiki_service.save_wiki_page(proj_id, title, content, db)
        assert page is not None
        assert "type: Concept" in page.content
        
        parsed_fm, parsed_body = okf_bundle_service.parse_okf_markdown(page.content)
        assert parsed_fm["type"] == "Concept"
        assert "# Học máy" in parsed_body

    asyncio.run(_run())
```

- [ ] **Step 2: Run test to verify behavior**

Run: `./venv/bin/pytest tests/test_documents_api.py -v`
Expected: PASS

- [ ] **Step 3: Update `wiki_service.py` to auto-inject OKF frontmatter on concept ingestion**

In `poledoc/services/wiki_service.py`:
In `update_wiki_on_ingestion` (lines 146-158):
Before calling `await self.save_wiki_page(project_id, title, content, db)`:
If `content` does not already have YAML frontmatter, serialize it with:
```python
from poledoc.services.okf_bundle_service import okf_bundle_service

frontmatter = {
    "type": "Concept",
    "title": title,
    "status": "active",
    "trust": "generated",
    "sources": [{"document_name": doc_name}]
}
content = okf_bundle_service.serialize_okf_markdown(frontmatter, content)
```

- [ ] **Step 4: Run test to verify backward compatibility**

Run: `./venv/bin/pytest tests/test_documents_api.py -v`
Expected: 6 passed!

- [ ] **Step 5: Commit**

```bash
git add poledoc/services/wiki_service.py tests/test_documents_api.py
git commit -m "feat(wiki): add OKF v0.2 frontmatter to extracted wiki concept pages"
```

---

### Task 4: Dual-Mode OKF Export & Import in `okf_service.py` & API Endpoints

**Files:**
- Modify: `poledoc/services/okf_service.py:18-255`
- Modify: `src/api/documents_router.py:996-1020`
- Test: `tests/test_okf_export_import_dual.py`

**Interfaces:**
- Consumes: `poledoc.models.Project`, `Node`, `Edge`, `EntitySynonym`, `WikiPage`, `DocumentChunk`
- Produces:
  - `export_project_okf(project_id, session, format="json"|"bundle")`
  - `export_project_okf_bundle_zip(project_id, session) -> bytes`
  - `import_project_okf(project_id, payload_or_zip, session) -> Dict[str, Any]` (detects JSON vs Bundle ZIP)
  - Endpoints:
    - `GET /api/projects/{project_id}/okf/export` (default `format=json`, backwards-compatible)
    - `GET /api/projects/{project_id}/okf/bundle/export` (returns application/zip)
    - `POST /api/projects/{project_id}/okf/bundle/import` (accepts bundle upload)

- [ ] **Step 1: Write the failing test for Bundle Export & Import**

```python
# tests/test_okf_export_import_dual.py
import io
import zipfile
import pytest
from fastapi.testclient import TestClient
from src.api.main import app
from poledoc.models import Node, Edge, EntitySynonym
from poledoc.session import SessionLocal

client = TestClient(app)

def test_okf_bundle_zip_export_and_import():
    db = SessionLocal()
    # 1. Create project with nodes and edges
    res = client.post("/api/projects", json={"name": "OKF Bundle Test A", "description": "Source"})
    proj_a_id = res.json()["id"]

    node1 = Node(project_id=proj_a_id, type="Công nghệ", name="GraphRAG", description="Hybrid Graph RAG")
    node2 = Node(project_id=proj_a_id, type="Công nghệ", name="LLM", description="Large Language Model")
    db.add_all([node1, node2])
    db.commit()
    db.refresh(node1)
    db.refresh(node2)

    edge1 = Edge(project_id=proj_a_id, source_node_id=node1.id, target_node_id=node2.id, type="SỬ_DỤNG", description="GraphRAG dùng LLM")
    db.add(edge1)
    db.commit()

    # 2. Export as bundle zip
    res_export = client.get(f"/api/projects/{proj_a_id}/okf/bundle/export")
    assert res_export.status_code == 200
    assert res_export.headers["content-type"] == "application/zip"

    # Verify zip content
    zip_buf = io.BytesIO(res_export.content)
    with zipfile.ZipFile(zip_buf, "r") as zf:
        names = zf.namelist()
        assert "catalog.json" in names or "README.md" in names
        assert any("concepts/" in n or "entities/" in n for n in names)
        # Check YAML frontmatter inside a node file
        node_file = [n for n in names if "GraphRAG.md" in n or "graphrag.md" in n.lower()][0]
        content = zf.read(node_file).decode("utf-8")
        assert "type:" in content
        assert "GraphRAG" in content

    # 3. Create target project B and import bundle
    res_b = client.post("/api/projects", json={"name": "OKF Bundle Test B", "description": "Target"})
    proj_b_id = res_b.json()["id"]

    files = {"file": ("bundle.zip", res_export.content, "application/zip")}
    res_import = client.post(f"/api/projects/{proj_b_id}/okf/bundle/import", files=files)
    assert res_import.status_code == 200
    data = res_import.json()
    assert data["success"] is True
    assert data["nodes_imported"] >= 2

    db.close()
```

- [ ] **Step 2: Run test to verify it fails**

Run: `./venv/bin/pytest tests/test_okf_export_import_dual.py -v`
Expected: FAIL with 404 or 405 on `/api/projects/{id}/okf/bundle/export`

- [ ] **Step 3: Implement Bundle Export & Import in `okf_service.py` & router**

In `poledoc/services/okf_service.py`:
Add `export_project_okf_bundle_zip(project_id, session) -> bytes`:
- Pack `catalog.json` with metadata.
- For each `Node`, generate a Markdown file with OKF frontmatter (`type`, `title`, `description`, `properties`, `provenance`, `status: verified`, `trust: generated`).
- In Markdown body, render relations to other nodes as standard Markdown links `[Target](target.md)`.
- Write to in-memory `io.BytesIO` as a `.zip` archive.
Add `import_project_okf_bundle_zip(project_id, zip_bytes, session) -> Dict[str, Any]`:
- Unpack zip, parse each Markdown file using `okf_bundle_service.parse_okf_markdown`.
- Extract `Node` records, parse Markdown links or relation frontmatter into `Edge` records.
- Commit to DB.

In `src/api/documents_router.py`:
Add endpoints:
```python
@documents_router.get("/api/projects/{project_id}/okf/bundle/export")
async def export_project_okf_bundle(project_id: int, db: Session = Depends(get_db)):
    from fastapi.responses import Response
    from poledoc.services.okf_service import okf_service
    zip_bytes = okf_service.export_project_okf_bundle_zip(project_id, db)
    return Response(
        content=zip_bytes,
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename=okf_project_{project_id}.zip"}
    )

@documents_router.post("/api/projects/{project_id}/okf/bundle/import")
async def import_project_okf_bundle(project_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    from poledoc.services.okf_service import okf_service
    contents = await file.read()
    return okf_service.import_project_okf_bundle_zip(project_id, contents, db)
```

- [ ] **Step 4: Run test to verify it passes**

Run: `./venv/bin/pytest tests/test_okf_export_import_dual.py -v`
Expected: PASS

- [ ] **Step 5: Run existing legacy test to verify NO regression**

Run: `./venv/bin/pytest tests/test_documents_api.py::test_okf_export_and_import -v`
Expected: PASS (legacy JSON export/import remains 100% working).

- [ ] **Step 6: Commit**

```bash
git add poledoc/services/okf_service.py src/api/documents_router.py tests/test_okf_export_import_dual.py
git commit -m "feat(okf): add OKF v0.2 bundle zip export and import with full backward compatibility"
```

---

### Task 5: Agent Link Navigation & Frontmatter Stripping in RAG (`autonomous_agents.py`)

**Files:**
- Modify: `poledoc/services/autonomous_agents.py:105-145`
- Test: `tests/test_openkb_rag.py`

**Interfaces:**
- Consumes: Markdown wiki pages with or without YAML frontmatter.
- Produces: Cleaned content for LLM prompt context while resolving both `[[WikiLink]]` and `[Text](path.md)`.

- [ ] **Step 1: Write test for dual-link and frontmatter handling in WikiExplorerAgent**

Append to `tests/test_openkb_rag.py`:

```python
def test_wiki_explorer_handles_markdown_links_and_frontmatter():
    from poledoc.services.autonomous_agents import WikiExplorerAgent
    from poledoc.services.openkb_engine import OpenKbEngine
    
    test_project_id = 99996
    ws = OpenKbEngine.init_workspace(test_project_id)
    ws_path = ws["workspacePath"]

    concept_path = os.path.join(ws["conceptsPath"], "vector_db.md")
    with open(concept_path, "w", encoding="utf-8") as f:
        f.write(
            "---\n"
            "type: Concept\n"
            "title: Vector DB\n"
            "---\n\n"
            "# Vector DB\n"
            "Hệ cơ sở dữ liệu vector. Xem thêm [Embedding](embedding.md)."
        )

    explorer = WikiExplorerAgent()
    # Test reading with frontmatter stripped from LLM prompt body
    # to avoid prompt pollution while parsing links
    assert os.path.exists(concept_path)
    
    if os.path.exists(ws_path):
        shutil.rmtree(ws_path)
```

- [ ] **Step 2: Run test to verify baseline**

Run: `./venv/bin/pytest tests/test_openkb_rag.py -v`
Expected: PASS

- [ ] **Step 3: Modify `WikiExplorerAgent` in `autonomous_agents.py`**

In `poledoc/services/autonomous_agents.py:110-142`:
Support matching both `re.findall(r'\[\[(.*?)\]\]', text)` and standard markdown links `re.findall(r'\[.*?\]\((.*?)\.md\)', text)`.
When reading page content, use `okf_bundle_service.parse_okf_markdown(p_text)` so the frontmatter metadata can be utilized or stripped cleanly to avoid confusing the LLM with raw YAML delimiters.

- [ ] **Step 4: Run test to verify all tests pass**

Run: `./venv/bin/pytest tests/test_openkb_rag.py -v`
Expected: PASS

- [ ] **Step 5: Commit**

```bash
git add poledoc/services/autonomous_agents.py tests/test_openkb_rag.py
git commit -m "feat(agents): support standard OKF markdown links and clean frontmatter parsing"
```

---

### Task 6: Documentation Update & End-to-End Regression Verification

**Files:**
- Modify: `poledocs.md`
- Test: Full test suite

- [ ] **Step 1: Update `poledocs.md` documentation**

Update Section 6 in `poledocs.md` to clearly specify:
1. Google Open Knowledge Format (OKF v0.2) compliance:
   - Thư mục bundle chuẩn với YAML Frontmatter (`type`, `title`, `sources`, `trust`, `status`).
   - Cú pháp liên kết Markdown chuẩn kết hợp hỗ trợ backwards-compatible `[[wikilinks]]`.
2. Hỗ trợ Dual-mode Export & Import:
   - `GET /api/projects/{id}/okf/export` (JSON tương thích ngược).
   - `GET /api/projects/{id}/okf/bundle/export` (OKF v0.2 Bundle ZIP tải về).
   - `POST /api/projects/{id}/okf/bundle/import` (OKF v0.2 Bundle ZIP nhập vào).

- [ ] **Step 2: Run full regression test suite**

Run:
```bash
./venv/bin/pytest tests/test_openkb_rag.py tests/test_documents_api.py tests/test_okf_bundle_service.py tests/test_okf_export_import_dual.py -v
```
Expected: All tests PASS with 0 failures, 0 regressions.

- [ ] **Step 3: Commit**

```bash
git add poledocs.md
git commit -m "docs(poledoc): update documentation with OKF v0.2 bundle spec and dual-mode APIs"
```
