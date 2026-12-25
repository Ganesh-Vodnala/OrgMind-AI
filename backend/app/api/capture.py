
from pathlib import Path
from uuid import uuid4
import shutil

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.database.database import get_db
from app.schemas.capture.capture_request import CaptureDocumentRequest
from app.schemas.knowledge_source import KnowledgeSourceResponse
from app.services.capture.capture_service import CaptureService

router = APIRouter(
    prefix="/capture",
    tags=["Capture"],
)

UPLOAD_DIR = Path("uploads/temp")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


@router.post(
    "/document",
    response_model=KnowledgeSourceResponse,
)
def upload_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    raw_filename = file.filename or "uploaded_document"

    original_filename = (
        raw_filename.replace("\\", "/").rsplit("/", 1)[-1]
        or "uploaded_document"
    )

    extension = Path(original_filename).suffix.lower()

    if extension not in {".pdf", ".txt", ".docx", ".md", ".markdown"}:
        raise HTTPException(
            status_code=400,
            detail="Unsupported document format.",
        )

    file_path = UPLOAD_DIR / f"{uuid4().hex}{extension}"

    try:
        with file.file as source:
            with file_path.open("wb") as destination:
                shutil.copyfileobj(source, destination)

        request = CaptureDocumentRequest(
            file_path=str(file_path),
            original_filename=original_filename,
            capture_method="document_upload",
        )

        return CaptureService(db).capture_document(request)

    finally:
        file_path.unlink(missing_ok=True)
