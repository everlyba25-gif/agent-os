import pytest
from poledoc.session import SessionLocal
from poledoc.models import Project, Topic, Document, DocumentChunk
from poledoc.services.smartnotes_service import smartnotes_service

@pytest.mark.requires_postgres
def test_smartnotes_scope_resolution():
    session = SessionLocal()
    try:
        # Create test project
        proj = Project(name="Test Project KT", category="company")
        session.add(proj)
        session.commit()
        session.refresh(proj)

        # Create project root topic
        root_topic = Topic(
            uid=f"proj-topic-{proj.id}",
            name=proj.name,
            type="project",
            path=f"/{proj.id}",
            project_id=proj.id
        )
        session.add(root_topic)
        session.commit()
        session.refresh(root_topic)

        # Create subfolder topic
        sub_topic = Topic(
            uid=f"sub-topic-{proj.id}",
            name="Thư mục con",
            type="topic",
            parent_id=root_topic.id,
            path=f"/{proj.id}/{root_topic.id}",
            project_id=proj.id
        )
        session.add(sub_topic)
        session.commit()
        session.refresh(sub_topic)

        # Doc 1: at project root (topic_id is None)
        doc1 = Document(
            project_id=proj.id,
            topic_id=None,
            name="Báo cáo tài chính chung.pdf",
            file_path="/tmp/doc1.pdf",
            file_type="application/pdf",
            content="Nội dung báo cáo tài chính chung của dự án."
        )
        # Doc 2: inside subfolder
        doc2 = Document(
            project_id=proj.id,
            topic_id=sub_topic.id,
            name="Hóa đơn VAT.pdf",
            file_path="/tmp/doc2.pdf",
            file_type="application/pdf",
            content="Nội dung hóa đơn VAT trong thư mục con."
        )
        session.add_all([doc1, doc2])
        session.commit()
        session.refresh(doc1)
        session.refresh(doc2)

        # Create chunks
        chunk1 = DocumentChunk(document_id=doc1.id, chunk_index=0, content="Nội dung chunk 1 báo cáo chung")
        chunk2 = DocumentChunk(document_id=doc2.id, chunk_index=0, content="Nội dung chunk 2 hóa đơn VAT")
        session.add_all([chunk1, chunk2])
        session.commit()

        # Test 1: Scope at Project Root Topic -> should get ALL docs (doc1 and doc2)
        _, docs_root, chunks_root, eff_p1 = smartnotes_service.get_effective_docs_and_chunks(
            session=session, topic_id=root_topic.id, project_id=proj.id
        )
        assert len(docs_root) == 2, f"Expected 2 docs at project level, got {len(docs_root)}"
        assert len(chunks_root) == 2, f"Expected 2 chunks at project level, got {len(chunks_root)}"
        assert eff_p1 == proj.id

        # Test 2: Scope at Subfolder -> should get ONLY doc2
        _, docs_sub, chunks_sub, eff_p2 = smartnotes_service.get_effective_docs_and_chunks(
            session=session, topic_id=sub_topic.id, project_id=proj.id
        )
        assert len(docs_sub) == 1, f"Expected 1 doc in subfolder, got {len(docs_sub)}"
        assert docs_sub[0].id == doc2.id
        assert len(chunks_sub) == 1
        assert chunks_sub[0].document_id == doc2.id

        # Clean up
        session.delete(chunk1)
        session.delete(chunk2)
        session.delete(doc1)
        session.delete(doc2)
        session.delete(sub_topic)
        session.delete(root_topic)
        session.delete(proj)
        session.commit()
    finally:
        session.close()
