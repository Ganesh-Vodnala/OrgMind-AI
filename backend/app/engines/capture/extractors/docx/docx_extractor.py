from docx import Document

from app.engines.capture.extractors.base.document_extractor import (
    DocumentExtractor,
)
from app.engines.capture.exceptions.document_exceptions import (
    DocumentExtractionError,
)


class DOCXExtractor(DocumentExtractor):
    """Extract paragraphs and tables from Microsoft Word documents."""

    def extract_text(self, file_path: str) -> str:
        try:
            document = Document(file_path)
            extracted_text = []

            for paragraph in document.paragraphs:
                content = paragraph.text.strip()
                if content:
                    extracted_text.append(content)

            for table in document.tables:
                for row in table.rows:
                    cells = [
                        cell.text.strip()
                        for cell in row.cells
                    ]

                    if any(cells):
                        extracted_text.append(" | ".join(cells))

            return "\n".join(extracted_text)

        except Exception as exc:
            raise DocumentExtractionError(
                f"Failed to extract text from DOCX file: {exc}"
            ) from exc