
from pydantic import BaseModel
from app.enums.source_type import SourceType


class CaptureDocumentRequest(BaseModel):
    file_path: str
    original_filename: str
    source_type: SourceType = SourceType.DOCUMENT
    uploaded_by: int | None = None
    capture_method: str = "document_upload"
