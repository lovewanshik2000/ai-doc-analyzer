"""Tests for ingestion module."""

import pytest
from pathlib import Path
from backend.ingestion import DocumentIngestionService


def test_text_file_ingestion(tmp_path):
    """Test text file ingestion."""
    # Create test text file
    test_file = tmp_path / "test.txt"
    test_file.write_text("This is a test document with some content.")
    
    service = DocumentIngestionService(ocr_enabled=False)
    result = service.ingest_file(str(test_file))
    
    assert "text" in result
    assert "metadata" in result
    assert "pages" in result
    assert "test document" in result["text"]


def test_ingestion_service_initialization():
    """Test service initialization."""
    service = DocumentIngestionService(ocr_enabled=True, ocr_lang="eng")
    assert service.ocr_enabled is True
    assert service.ocr_lang == "eng"

