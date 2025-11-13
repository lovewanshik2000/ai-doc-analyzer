"""Tests for embeddings module."""

import pytest
import numpy as np
from backend.embeddings import EmbeddingService


def test_local_embeddings():
    """Test local embedding generation."""
    try:
        service = EmbeddingService(
            embedding_type="local",
            model_name="sentence-transformers/all-MiniLM-L6-v2"
        )
        
        texts = ["This is a test.", "This is another test."]
        embeddings = service.generate_embeddings(texts)
        
        assert isinstance(embeddings, np.ndarray)
        assert embeddings.shape[0] == 2
        assert embeddings.shape[1] == service.dimension
    except ImportError:
        pytest.skip("sentence-transformers not available")


def test_add_documents():
    """Test adding documents to index."""
    try:
        service = EmbeddingService(embedding_type="local")
        
        texts = ["Document one", "Document two"]
        metadatas = [{"id": 1}, {"id": 2}]
        
        doc_ids = service.add_documents(texts, metadatas)
        
        assert len(doc_ids) == 2
        assert service.index.ntotal == 2
    except ImportError:
        pytest.skip("Required dependencies not available")


def test_search():
    """Test document search."""
    try:
        service = EmbeddingService(embedding_type="local")
        
        # Add documents
        texts = ["Python programming", "Machine learning", "Data science"]
        service.add_documents(texts)
        
        # Search
        results = service.search("programming language", k=2)
        
        assert len(results) <= 2
        if results:
            assert "text" in results[0]
            assert "score" in results[0]
    except ImportError:
        pytest.skip("Required dependencies not available")

