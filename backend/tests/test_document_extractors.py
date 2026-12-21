from pathlib import Path

import pytest
from docx import Document

from app.engines.capture.factories.extractor_factory import ExtractorFactory
from app.engines.capture.extractors.txt.text_extractor import TextExtractor
from app.engines.capture.extractors.markdown.markdown_extractor import (
    MarkdownExtractor,
)
from app.engines.capture.extractors.docx.docx_extractor import DOCXExtractor
from app.engines.capture.extractors.pdf.pdf_extractor import PDFExtractor
from app.engines.capture.exceptions.document_exceptions import (
    UnsupportedDocumentTypeError,
)


def test_factory_selects_correct_extractors():
    assert isinstance(ExtractorFactory.get_extractor("sample.pdf"), PDFExtractor)
    assert isinstance(ExtractorFactory.get_extractor("sample.txt"), TextExtractor)
    assert isinstance(ExtractorFactory.get_extractor("sample.docx"), DOCXExtractor)
    assert isinstance(ExtractorFactory.get_extractor("sample.md"), MarkdownExtractor)
    assert isinstance(
        ExtractorFactory.get_extractor("sample.markdown"),
        MarkdownExtractor,
    )


def test_factory_rejects_unsupported_format():
    with pytest.raises(UnsupportedDocumentTypeError):
        ExtractorFactory.get_extractor("sample.xlsx")


def test_txt_extraction(tmp_path: Path):
    file_path = tmp_path / "sample.txt"
    expected = "OrgMind AI knowledge ingestion test."
    file_path.write_text(expected, encoding="utf-8")

    result = TextExtractor().extract_text(str(file_path))

    assert result == expected


def test_markdown_extraction(tmp_path: Path):
    file_path = tmp_path / "sample.md"
    expected = "# OrgMind AI\n\n- Knowledge capture\n- Knowledge retrieval"
    file_path.write_text(expected, encoding="utf-8")

    result = MarkdownExtractor().extract_text(str(file_path))

    assert result == expected


def test_docx_extraction_includes_paragraphs_and_tables(tmp_path: Path):
    file_path = tmp_path / "sample.docx"

    document = Document()
    document.add_heading("OrgMind AI", level=1)
    document.add_paragraph("Unified knowledge ingestion")

    table = document.add_table(rows=1, cols=2)
    table.cell(0, 0).text = "Employee"
    table.cell(0, 1).text = "Project"

    document.save(str(file_path))

    result = DOCXExtractor().extract_text(str(file_path))

    assert "OrgMind AI" in result
    assert "Unified knowledge ingestion" in result
    assert "Employee | Project" in result
