import sys

def test_poledoc_imports():
    from poledoc.session import SessionLocal
    from poledoc.models import Document
    from poledoc.services.llm import llm_service
    assert SessionLocal is not None
    assert Document is not None
    assert llm_service is not None
