"""Private Supabase Storage REST wrapper using httpx (zero boto3 bloat)."""

import re
import uuid
import httpx

from app.core.config import settings
from app.core.exceptions import AppException

ALLOWED_MIME_TYPES = {"application/pdf", "image/png", "image/jpeg"}
ALLOWED_CATEGORIES = {"lab_report", "old_rx", "license_proof"}
MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB


def validate_upload(content_type: str, size_bytes: int, category: str) -> None:
    if category not in ALLOWED_CATEGORIES:
        raise AppException("Invalid file category", status_code=422, error_code="INVALID_CATEGORY")
    if content_type not in ALLOWED_MIME_TYPES:
        raise AppException(
            "Only PDF, PNG, and JPEG files are permitted",
            status_code=415,
            error_code="UNSUPPORTED_MEDIA_TYPE",
        )
    if size_bytes <= 0 or size_bytes > MAX_FILE_BYTES:
        raise AppException(
            "File size must be between 1 byte and 10 MB",
            status_code=413,
            error_code="FILE_TOO_LARGE",
        )


def build_object_key(category: str, owner_user_id: str, filename: str) -> str:
    safe_name = re.sub(r"[^A-Za-z0-9._-]", "_", filename)[:80] or "upload"
    return f"{category}/{owner_user_id}/{uuid.uuid4().hex}_{safe_name}"


def _require_storage_config() -> tuple[str, str, str]:
    base = settings.SUPABASE_URL.rstrip("/")
    key = settings.SUPABASE_SERVICE_ROLE_KEY
    if not base or not key:
        raise AppException(
            "Private object storage is not configured (set SUPABASE_URL and SUPABASE_SERVICE_ROLE_KEY)",
            status_code=503,
            error_code="STORAGE_NOT_CONFIGURED",
        )
    return base, key, settings.STORAGE_BUCKET


async def upload_private_object(object_key: str, data: bytes, content_type: str) -> None:
    base, key, bucket = _require_storage_config()
    url = f"{base}/storage/v1/object/{bucket}/{object_key}"
    async with httpx.AsyncClient(timeout=20.0) as client:
        res = await client.post(
            url,
            content=data,
            headers={
                "Authorization": f"Bearer {key}",
                "apikey": key,
                "Content-Type": content_type,
                "x-upsert": "false",
            },
        )
    if res.status_code not in (200, 201):
        raise AppException("Object storage upload failed", status_code=502, error_code="STORAGE_UPLOAD_FAILED")


async def create_signed_download_url(object_key: str, expires_in: int = 600) -> str:
    base, key, bucket = _require_storage_config()
    url = f"{base}/storage/v1/object/sign/{bucket}/{object_key}"
    async with httpx.AsyncClient(timeout=15.0) as client:
        res = await client.post(
            url,
            json={"expiresIn": expires_in},
            headers={"Authorization": f"Bearer {key}", "apikey": key},
        )
    if res.status_code != 200:
        raise AppException("Could not sign download URL", status_code=502, error_code="STORAGE_SIGN_FAILED")
    signed_path = res.json().get("signedURL") or ""
    if not signed_path:
        raise AppException("Signed URL missing from storage response", status_code=502, error_code="STORAGE_SIGN_FAILED")
    if signed_path.startswith("http"):
        return signed_path
    return f"{base}/storage/v1{signed_path}" if signed_path.startswith("/object/") else f"{base}{signed_path}"
