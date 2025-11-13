"""Tests for chunker module."""

import pytest
from backend.chunker import TextChunker, Chunk


def test_fixed_chunking():
    """Test fixed-size chunking."""
    chunker = TextChunker(chunk_size=100, chunk_overlap=20, strategy="fixed")
    text = "A" * 250  # 250 characters
    
    chunks = chunker.chunk_text(text)
    
    assert len(chunks) > 0
    assert all(isinstance(chunk, Chunk) for chunk in chunks)
    assert all(len(chunk.text) <= 100 for chunk in chunks)


def test_sentence_chunking():
    """Test sentence-aware chunking."""
    chunker = TextChunker(chunk_size=100, chunk_overlap=20, strategy="sentence")
    text = "This is sentence one. This is sentence two. This is sentence three."
    
    chunks = chunker.chunk_text(text)
    
    assert len(chunks) > 0
    assert all(isinstance(chunk, Chunk) for chunk in chunks)


def test_paragraph_chunking():
    """Test paragraph-aware chunking."""
    chunker = TextChunker(chunk_size=100, chunk_overlap=20, strategy="paragraph")
    text = "Paragraph one.\n\nParagraph two.\n\nParagraph three."
    
    chunks = chunker.chunk_text(text)
    
    assert len(chunks) > 0
    assert all(isinstance(chunk, Chunk) for chunk in chunks)


def test_chunk_metadata():
    """Test that metadata is preserved in chunks."""
    chunker = TextChunker()
    metadata = {"source": "test", "page": 1}
    
    chunks = chunker.chunk_text("Test text here.", metadata=metadata)
    
    assert len(chunks) > 0
    assert all(chunk.metadata.get("source") == "test" for chunk in chunks)

