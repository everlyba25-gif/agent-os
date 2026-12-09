import pytest
from poledoc.services.okf_bundle_service import OKFBundleService, okf_bundle_service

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
    body = "# Agentic RAG\n\nKiến trúc truy xuất thông minh với tiếng Việt có dấu: Đồ thị tri thức."
    
    serialized = service.serialize_okf_markdown(frontmatter, body)
    assert serialized.startswith("---\n")
    assert "type: Concept" in serialized
    assert "title: Agentic RAG" in serialized
    assert "Đồ thị tri thức" in serialized

    parsed_fm, parsed_body = service.parse_okf_markdown(serialized)
    assert parsed_fm["type"] == "Concept"
    assert parsed_fm["title"] == "Agentic RAG"
    assert parsed_fm["status"] == "verified"
    assert len(parsed_fm["sources"]) == 1
    assert "Đồ thị tri thức" in parsed_body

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

def test_edge_cases_in_parsing():
    service = OKFBundleService()

    # 1. Plain markdown without frontmatter
    plain_text = "# Tiêu đề\n\nKhông có frontmatter ở đây."
    fm, body = service.parse_okf_markdown(plain_text)
    assert fm == {}
    assert body == plain_text.strip()

    # 2. Empty string
    fm, body = service.parse_okf_markdown("")
    assert fm == {}
    assert body == ""

    # 3. Malformed YAML in frontmatter
    malformed = "---\n: invalid : yaml : [unclosed\n---\n# Body Content"
    fm, body = service.parse_okf_markdown(malformed)
    assert fm == {}
    assert body == "# Body Content"

    # 4. Frontmatter only, empty body
    fm_only = "---\ntype: Concept\ntitle: Empty Body\n---\n"
    fm, body = service.parse_okf_markdown(fm_only)
    assert fm["type"] == "Concept"
    assert body == ""

    # 5. Non-dict frontmatter (e.g. YAML array or scalar)
    scalar_yaml = "---\njust a string\n---\nBody"
    fm, body = service.parse_okf_markdown(scalar_yaml)
    assert fm == {}
    assert body == "Body"
