import re
import yaml
from datetime import datetime, timezone
from typing import Dict, Any, Tuple, List, Optional


class OKFBundleService:
    """Core parser, serializer, and validator for Google Open Knowledge Format (OKF v0.2) Markdown files."""

    # Matches YAML frontmatter block delimited by '---' at the beginning of the file
    FRONTMATTER_PATTERN = re.compile(r"^---\s*\n(.*?)\n---\s*(?:\n(.*))?$", re.DOTALL)

    @classmethod
    def parse_okf_markdown(cls, content: str) -> Tuple[Dict[str, Any], str]:
        """Parses an OKF Markdown file into (frontmatter_dict, body_markdown).
        
        Gracefully handles:
        - Plain markdown without frontmatter
        - Malformed YAML frontmatter
        - Non-dict YAML frontmatter
        - Empty bodies
        """
        if not content or not content.strip():
            return {}, ""

        match = cls.FRONTMATTER_PATTERN.match(content.strip())
        if not match:
            return {}, content.strip()

        yaml_text = match.group(1)
        raw_body = match.group(2)
        body = raw_body.strip() if raw_body is not None else ""

        try:
            frontmatter = yaml.safe_load(yaml_text)
            if not isinstance(frontmatter, dict):
                frontmatter = {}
        except Exception:
            frontmatter = {}

        return frontmatter, body

    @classmethod
    def serialize_okf_markdown(cls, frontmatter: Dict[str, Any], body: str) -> str:
        """Serializes frontmatter dict and markdown body into an OKF-compliant Markdown document."""
        clean_fm = dict(frontmatter) if isinstance(frontmatter, dict) else {}
        # Ensure default timestamp if absent
        if "updated_at" not in clean_fm:
            clean_fm["updated_at"] = datetime.now(timezone.utc).isoformat()

        yaml_str = yaml.dump(clean_fm, sort_keys=False, allow_unicode=True).strip()
        body_content = (body or "").strip()
        if body_content:
            return f"---\n{yaml_str}\n---\n\n{body_content}\n"
        return f"---\n{yaml_str}\n---\n"

    @classmethod
    def validate_frontmatter(cls, frontmatter: Dict[str, Any]) -> List[str]:
        """Validates OKF v0.2 frontmatter conformance."""
        errors: List[str] = []
        if not isinstance(frontmatter, dict):
            return ["Frontmatter must be a key-value dictionary."]

        type_val = frontmatter.get("type")
        if not type_val or not str(type_val).strip():
            errors.append("OKF specification requires a non-empty 'type' field in frontmatter.")

        return errors


okf_bundle_service = OKFBundleService()
