"""
Standardized API Response Envelope
Format:
{
    "success": true | false,
    "data": ... | null,
    "error": { "code": str, "message": str, "details": dict | None } | null,
    "meta": { "page": int, "limit": int, "total": int, ... } | null
}
"""
from typing import Generic, TypeVar, Optional, Any, Dict
from pydantic import BaseModel, Field

T = TypeVar("T")

class ApiError(BaseModel):
    code: str
    message: str
    details: Optional[Dict[str, Any]] = None

class ApiMeta(BaseModel):
    page: Optional[int] = None
    limit: Optional[int] = None
    total: Optional[int] = None
    extra: Optional[Dict[str, Any]] = None

class ApiResponse(BaseModel, Generic[T]):
    success: bool
    data: Optional[T] = None
    error: Optional[ApiError] = None
    meta: Optional[ApiMeta] = None

    @classmethod
    def ok(cls, data: Optional[T] = None, meta: Optional[ApiMeta] = None) -> "ApiResponse[T]":
        return cls(success=True, data=data, error=None, meta=meta)

    @classmethod
    def fail(
        cls,
        code: str,
        message: str,
        details: Optional[Dict[str, Any]] = None,
        meta: Optional[ApiMeta] = None
    ) -> "ApiResponse[None]":
        return cls(
            success=False,
            data=None,
            error=ApiError(code=code, message=message, details=details),
            meta=meta
        )
