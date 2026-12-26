from fastapi import APIRouter, File, Form, HTTPException, UploadFile, status

from app.core.config import settings
from app.services.ocr import recognize

router = APIRouter(prefix="/api/v1", tags=["ocr"])


@router.post("/ocr")
async def ocr_image(
    file: UploadFile = File(...),
    language: str = Form(default=settings.default_language),
) -> dict[str, str | float]:
    content = await file.read()
    max_bytes = settings.max_upload_mb * 1024 * 1024

    if not content:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tệp tải lên đang trống.")
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"Ảnh vượt quá giới hạn {settings.max_upload_mb} MB.",
        )

    try:
        result = recognize(content, language)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    return {
        "filename": file.filename or "upload",
        "text": result.text,
        "language": result.language,
        "processing_ms": result.processing_ms,
    }
