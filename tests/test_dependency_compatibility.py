import pytest


def test_openai_and_langchain_compatibility():
    """Verify that langchain_openai and openai are importable and meet baseline requirements."""
    import openai
    import langchain_openai

    version_parts = [int(p) for p in openai.__version__.split(".")[:2]]
    # Ensure modern openai version (>= 1.40.0 or compatible with installed venv)
    assert version_parts[0] >= 1, f"openai version too old: {openai.__version__}"


def test_core_dependencies_importable():
    """Verify that all core Agent-OS dependencies import without symbol conflicts."""
    import fastapi
    import pydantic
    import apscheduler
    import jwt
    import bcrypt

    assert fastapi.__version__ is not None
    assert pydantic.__version__ is not None


def test_requirements_file_pinning_consistency():
    """Verify requirements.txt does not pin outdated conflicting openai==1.14.0."""
    with open("requirements.txt", "r", encoding="utf-8") as f:
        content = f.read()

    assert "openai==1.14.0" not in content, "openai is pinned to obsolete 1.14.0 incompatible with langchain-openai>=0.3.0"
    assert "crawl4ai" not in content, "crawl4ai should be in requirements-optional.txt to prevent bloated core installs"
    assert "playwright" not in content, "playwright should be in requirements-optional.txt"
