from app.engines.capture.extractors.base.document_extractor import (
    DocumentExtractor,
)
from app.engines.capture.exceptions.document_exceptions import (
    DocumentExtractionError,
)


class TextExtractor(DocumentExtractor):
    """Extract text from UTF-8 or UTF-16 text files."""

    def extract_text(self, file_path: str) -> str:
        try:
            try:
                with open(file_path, "r", encoding="utf-8-sig") as file:
                    return file.read()
            except UnicodeDecodeError:
                with open(file_path, "r", encoding="utf-16") as file:
                    return file.read()

        except Exception as exc:
            raise DocumentExtractionError(
                f"Failed to extract text from TXT file: {exc}"
            ) from exc