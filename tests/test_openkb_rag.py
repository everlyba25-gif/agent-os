import os
import shutil
import asyncio
from poledoc.services.openkb_engine import OpenKbEngine
from poledoc.services.raw_chunk_search import raw_chunk_search_service


def test_openkb_workspace_and_raw_chunk_search():
    async def _run():
        test_project_id = 99999
        ws = OpenKbEngine.init_workspace(test_project_id)
        ws_path = ws["workspacePath"]

        assert os.path.exists(ws["rawPath"])
        assert os.path.exists(ws["parentsPath"])
        assert os.path.exists(ws["childrenPath"])
        assert os.path.exists(os.path.join(ws["wikiPath"], "index.md"))
        assert os.path.exists(os.path.join(ws["wikiPath"], "log.md"))

        # Test writing sample parent and child chunks
        parent_file = "test_doc_99999_chunk_0.md"
        parent_content = "# Báo cáo Tài chính Q3 2026\n\nTổng doanh thu đạt 1500000000 VNĐ, lợi nhuận thuần 350000000 VNĐ."
        with open(os.path.join(ws["parentsPath"], parent_file), "w", encoding="utf-8") as f:
            f.write(parent_content)

        child_file = "test_doc_99999_chunk_0_child_0.md"
        child_content = (
            f"# Báo cáo Tài chính — Phần 1 (Nhỏ 1)\n"
            f"<!-- parent: {parent_file}, page: 1 -->\n\n"
            f"Tổng doanh thu đạt 1500000000 VNĐ."
        )
        with open(os.path.join(ws["childrenPath"], child_file), "w", encoding="utf-8") as f:
            f.write(child_content)

        # Test RawChunkSearchService mapping child to parent
        results = await raw_chunk_search_service.search_raw_chunks(ws["chunksPath"], "doanh thu 1500000000", top_k=3)
        assert len(results) > 0
        assert results[0]["file"] == parent_file
        assert "lợi nhuận thuần" in results[0]["content"]

        # Clean up test workspace
        if os.path.exists(ws_path):
            shutil.rmtree(ws_path)

    asyncio.run(_run())


def test_coordinator_agent_react_loop(monkeypatch):
    async def _run():
        from poledoc.services.autonomous_agents import CoordinatorAgent
        from poledoc.services.llm import llm_service
        from poledoc.session import SessionLocal

        # Mock llm stream to return predictable text
        async def mock_stream(prompt, system_instruction=None, temperature=0.2):
            yield "Doanh thu Q3 "
            yield "đạt 1.500.000.000 VNĐ [chunk:test_doc_99999_chunk_0]."

        monkeypatch.setattr(llm_service, "generate_text_stream", mock_stream)

        test_project_id = 99999
        ws = OpenKbEngine.init_workspace(test_project_id)
        ws_path = ws["workspacePath"]

        # Create parent chunk
        parent_file = "test_doc_99999_chunk_0.md"
        parent_content = "# Báo cáo Tài chính Q3\n<!-- page: 1 -->\n\nTổng doanh thu đạt 1500000000 VNĐ."
        with open(os.path.join(ws["parentsPath"], parent_file), "w", encoding="utf-8") as f:
            f.write(parent_content)

        # Create child chunk
        child_file = "test_doc_99999_chunk_0_child_0.md"
        child_content = f"# Báo cáo Tài chính (Nhỏ 1)\n<!-- parent: {parent_file}, page: 1 -->\n\nTổng doanh thu đạt 1500000000 VNĐ."
        with open(os.path.join(ws["childrenPath"], child_file), "w", encoding="utf-8") as f:
            f.write(child_content)

        coordinator = CoordinatorAgent()
        db = SessionLocal()
        events = []
        try:
            async for ev in coordinator.execute_react("Doanh thu Q3 là bao nhiêu?", test_project_id, db):
                events.append(ev)
        finally:
            db.close()
            if os.path.exists(ws_path):
                shutil.rmtree(ws_path)

        # Verify event stream
        types = [e["type"] for e in events]
        assert "status" in types
        assert "chunk" in types
        assert "sources" in types
        assert "done" in types

        # Check thinking block exists in the first chunk
        first_chunk = [e for e in events if e["type"] == "chunk"][0]["text"]
        assert "<think>" in first_chunk
        assert "</think>" in first_chunk

        # Check sources
        sources_ev = [e for e in events if e["type"] == "sources"][0]
        assert len(sources_ev["sources"]) > 0
        assert sources_ev["sources"][0]["id"] == parent_file

    asyncio.run(_run())


def test_openkb_generates_valid_okf_frontmatter():
    from poledoc.services.okf_bundle_service import okf_bundle_service
    test_project_id = 99998
    ws = OpenKbEngine.init_workspace(test_project_id)
    ws_path = ws["workspacePath"]

    try:
        sanitized_title = "doc_test"
        doc_id = 999
        i = 0
        p_num = 2
        p_text = "Nội dung phân đoạn thử nghiệm."

        chunk_fm = {
            "type": "Chunk",
            "title": f"doc_test - Part 1",
            "document_id": doc_id,
            "document_name": "doc_test",
            "page": p_num,
        }
        chunk_body = (
            f"# doc_test — Phần 1 (Trang {p_num})\n"
            f"<!-- page: {p_num} -->\n\n{p_text}"
        )
        chunk_content = okf_bundle_service.serialize_okf_markdown(chunk_fm, chunk_body)
        c_path = os.path.join(ws["parentsPath"], f"{sanitized_title}_{doc_id}_chunk_{i}.md")
        with open(c_path, "w", encoding="utf-8") as f:
            f.write(chunk_content)

        fm, body = okf_bundle_service.parse_okf_markdown(chunk_content)
        assert fm["type"] == "Chunk"
        assert fm["page"] == 2
        assert "<!-- page: 2 -->" in body
        assert p_text in body
    finally:
        if os.path.exists(ws_path):
            shutil.rmtree(ws_path)


def test_wiki_explorer_handles_markdown_links_and_frontmatter():
    async def _run():
        from poledoc.services.autonomous_agents import WikiExplorerAgent
        test_project_id = 99996
        ws = OpenKbEngine.init_workspace(test_project_id)
        ws_path = ws["workspacePath"]

        try:
            # Update index.md with entry
            with open(os.path.join(ws["wikiPath"], "index.md"), "a", encoding="utf-8") as f:
                f.write("\n## Mục lục\n- Tra cứu [Vector DB](concepts/vector_db.md) trong hệ thống.\n")

            # Create vector_db.md
            vdb_path = os.path.join(ws["conceptsPath"], "vector_db.md")
            with open(vdb_path, "w", encoding="utf-8") as f:
                f.write(
                    "---\n"
                    "type: Concept\n"
                    "title: Vector DB\n"
                    "relationships:\n"
                    "  - target: Embedding\n"
                    "    type: USES\n"
                    "---\n\n"
                    "# Vector DB\n"
                    "Hệ cơ sở dữ liệu vector. Xem thêm [Embedding](embedding.md)."
                )

            # Create embedding.md
            emb_path = os.path.join(ws["conceptsPath"], "embedding.md")
            with open(emb_path, "w", encoding="utf-8") as f:
                f.write(
                    "---\n"
                    "type: Concept\n"
                    "title: Embedding\n"
                    "---\n\n"
                    "# Embedding\n"
                    "Vectơ hóa văn bản."
                )

            explorer = WikiExplorerAgent()
            result = await explorer.analyze("Tra cứu Vector DB", ws_path)

            assert "Vector DB" in result
            assert "Hệ cơ sở dữ liệu vector" in result
            assert "Embedding" in result
            assert "Vectơ hóa văn bản" in result
            # Ensure raw frontmatter is cleanly stripped and not polluting prompt body
            assert "type: Concept" not in result
        finally:
            if os.path.exists(ws_path):
                shutil.rmtree(ws_path)

    asyncio.run(_run())

