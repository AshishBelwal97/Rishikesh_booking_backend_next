import uuid
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, UploadFile, status

from app.core.config import settings
from app.modules.auth.models import User
from app.common.deps import get_current_user

router = APIRouter(prefix="/uploads", tags=["Uploads"])

ALLOWED_CONTENT_TYPES = {"image/jpeg", "image/png", "image/webp", "application/pdf"}


@router.post("/documents", status_code=status.HTTP_201_CREATED)
async def upload_document(
    file: UploadFile,
    current_user: User = Depends(get_current_user),
):
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            "Only JPEG, PNG, WEBP images or PDF files are allowed",
        )

    contents = await file.read()
    max_bytes = settings.max_upload_size_mb * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST,
            f"File too large, max {settings.max_upload_size_mb}MB allowed",
        )

    upload_root = Path(settings.upload_dir) / "documents"
    upload_root.mkdir(parents=True, exist_ok=True)

    extension = Path(file.filename or "").suffix or ".bin"
    unique_name = f"{current_user.id}_{uuid.uuid4().hex}{extension}"
    destination = upload_root / unique_name
    destination.write_bytes(contents)

    return {"url": f"{settings.backend_base_url}/static/documents/{unique_name}"}
