class PoledocError(Exception):
    """Base exception for all POLEDOC errors."""


class ConfigurationError(PoledocError):
    """Missing or invalid configuration."""


class DocumentNotFound(PoledocError):
    """Document not found in database."""


class ProjectNotFound(PoledocError):
    """Project not found in database."""


class IngestionError(PoledocError):
    """Document ingestion failed."""


class OCRError(PoledocError):
    """OCR processing failed."""


class LLMError(PoledocError):
    """LLM API call failed."""


class QueryError(PoledocError):
    """Query execution failed."""
