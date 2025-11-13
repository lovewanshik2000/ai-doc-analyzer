"""
Retrieval service for semantic search and context retrieval.
Handles query processing and top-k document retrieval.
"""

from typing import List, Dict, Optional
import logging
from .embeddings import EmbeddingService
from dotenv import load_dotenv
from pathlib import Path

# --- Load environment variables from infra/.env ---
env_path = Path(__file__).resolve().parent.parent / "infra" / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    print(f"⚠️  Warning: .env file not found at {env_path}")


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class RetrievalService:
    """Service for retrieving relevant documents for queries."""
    
    def __init__(self, embedding_service: EmbeddingService):
        """
        Initialize retrieval service.
        
        Args:
            embedding_service: Initialized EmbeddingService instance
        """
        self.embedding_service = embedding_service
    
    def retrieve(
        self,
        query: str,
        k: int = 5,
        score_threshold: Optional[float] = None,
        filter_metadata: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Retrieve top-k relevant documents for a query.
        
        Args:
            query: User query text
            k: Number of documents to retrieve
            score_threshold: Optional distance threshold (lower is better for L2)
            filter_metadata: Optional metadata filters
            
        Returns:
            List of retrieved documents with scores and metadata
        """
        logger.info(f"Retrieving top-{k} documents for query: {query[:50]}...")
        
        # Search using embedding service
        results = self.embedding_service.search(
            query=query,
            k=k,
            filter_metadata=filter_metadata
        )
        
        # Apply score threshold if provided
        if score_threshold is not None:
            results = [r for r in results if r['distance'] <= score_threshold]
        
        logger.info(f"Retrieved {len(results)} documents")
        return results
    
    def retrieve_with_context(
        self,
        query: str,
        k: int = 5,
        max_context_length: int = 2000,
        score_threshold: Optional[float] = None
    ) -> Dict:
        """
        Retrieve documents and format as context string.
        
        Args:
            query: User query text
            k: Number of documents to retrieve
            max_context_length: Maximum characters in context
            score_threshold: Optional distance threshold
            
        Returns:
            Dictionary with 'context', 'sources', and 'retrieved_docs'
        """
        results = self.retrieve(
            query=query,
            k=k,
            score_threshold=score_threshold
        )
        
        # Build context string
        context_parts = []
        sources = []
        total_length = 0
        
        for i, doc in enumerate(results):
            doc_text = doc['text']
            doc_length = len(doc_text)
            
            # Check if adding this doc would exceed max length
            if total_length + doc_length > max_context_length and context_parts:
                break
            
            context_parts.append(f"[Document {i+1}]\n{doc_text}")
            total_length += doc_length + len(f"[Document {i+1}]\n")
            
            # Collect source information
            source_info = {
                'rank': doc['rank'],
                'score': doc['score'],
                'doc_id': doc['doc_id'],
                **doc.get('metadata', {})
            }
            sources.append(source_info)
        
        context = "\n\n".join(context_parts)
        
        return {
            'context': context,
            'sources': sources,
            'retrieved_docs': results[:len(context_parts)],
            'num_sources': len(sources)
        }
    
    def rerank(
        self,
        query: str,
        candidates: List[Dict],
        top_k: Optional[int] = None
    ) -> List[Dict]:
        """
        Re-rank candidates (simple implementation using embedding similarity).
        More sophisticated reranking could use cross-encoders or other methods.
        
        Args:
            query: Query text
            candidates: List of candidate documents
            top_k: Optional number of top results to return
            
        Returns:
            Re-ranked list of documents
        """
        if not candidates:
            return []
        
        # Generate query embedding
        query_embedding = self.embedding_service.generate_embeddings(query)
        
        # Generate candidate embeddings
        candidate_texts = [c['text'] for c in candidates]
        candidate_embeddings = self.embedding_service.generate_embeddings(candidate_texts)
        
        # Compute similarities (cosine similarity)
        import numpy as np
        query_norm = np.linalg.norm(query_embedding)
        candidate_norms = np.linalg.norm(candidate_embeddings, axis=1)
        
        similarities = np.dot(candidate_embeddings, query_embedding[0]) / (
            query_norm * candidate_norms
        )
        
        # Sort by similarity
        sorted_indices = np.argsort(similarities)[::-1]
        
        reranked = []
        for idx in sorted_indices:
            candidate = candidates[idx].copy()
            candidate['rerank_score'] = float(similarities[idx])
            reranked.append(candidate)
        
        if top_k:
            reranked = reranked[:top_k]
        
        return reranked

