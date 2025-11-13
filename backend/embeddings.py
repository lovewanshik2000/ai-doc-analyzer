"""
Embedding service for generating vector embeddings and managing FAISS index.
Supports both local models (sentence-transformers) and remote APIs (OpenAI).
"""

import os
import pickle
from typing import List, Dict, Optional, Union
import numpy as np
from pathlib import Path
import logging
from dotenv import load_dotenv
from pathlib import Path

# --- Load environment variables from infra/.env ---
env_path = Path(__file__).resolve().parent.parent / "infra" / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    print(f"⚠️  Warning: .env file not found at {env_path}")

try:
    import faiss
    FAISS_AVAILABLE = True
except ImportError:
    FAISS_AVAILABLE = False

try:
    from sentence_transformers import SentenceTransformer
    SENTENCE_TRANSFORMERS_AVAILABLE = True
except (ImportError, Exception) as e:
    SENTENCE_TRANSFORMERS_AVAILABLE = False
    import logging
    logging.getLogger(__name__).debug(f"sentence-transformers not available: {e}")

try:
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class EmbeddingService:
    """Service for generating embeddings and managing vector index."""
    
    def __init__(
        self,
        model_name: str = "sentence-transformers/all-MiniLM-L6-v2",
        embedding_type: str = "local",
        openai_api_key: Optional[str] = None,
        index_path: Optional[str] = None,
        dimension: Optional[int] = None
    ):
        """
        Initialize the embedding service.
        
        Args:
            model_name: Model name for local embeddings or OpenAI model name
            embedding_type: 'local' or 'openai'
            openai_api_key: OpenAI API key (if using OpenAI embeddings)
            index_path: Path to save/load FAISS index
            dimension: Embedding dimension (auto-detected for local models)
        """
        self.embedding_type = embedding_type
        self.model_name = model_name
        self.index_path = index_path
        self.dimension = dimension
        
        # Initialize embedding model
        if embedding_type == "local":
            if not SENTENCE_TRANSFORMERS_AVAILABLE:
                raise ImportError("sentence-transformers is required for local embeddings")
            try:
                logger.info(f"Loading local embedding model: {model_name}")
                # Try to load from cache first, or use offline mode
                import os
                cache_dir = os.getenv("HF_HOME", os.path.expanduser("~/.cache/huggingface"))
                try:
                    self.model = SentenceTransformer(model_name, cache_folder=cache_dir)
                except Exception as network_error:
                    logger.warning(f"Network error loading model: {network_error}")
                    # Try to use a local path or fallback
                    local_model_path = os.getenv("LOCAL_MODEL_PATH")
                    if local_model_path and os.path.exists(local_model_path):
                        logger.info(f"Using local model path: {local_model_path}")
                        self.model = SentenceTransformer(local_model_path)
                    else:
                        # Try to load from default cache location
                        logger.info("Attempting to load from cache...")
                        self.model = SentenceTransformer(model_name, cache_folder=cache_dir)
                self.dimension = self.model.get_sentence_embedding_dimension()
            except Exception as e:
                logger.error(f"Failed to load sentence-transformers model: {e}")
                # If OpenAI API key is available, suggest fallback
                if os.getenv("OPENAI_API_KEY"):
                    logger.warning("Consider using EMBEDDING_TYPE=openai if model download fails")
                raise ImportError(f"Failed to load sentence-transformers: {e}")
        elif embedding_type == "openai":
            if not OPENAI_AVAILABLE:
                raise ImportError("openai package is required for OpenAI embeddings")
            if not openai_api_key:
                openai_api_key = os.getenv("OPENAI_API_KEY")
            if not openai_api_key:
                raise ValueError("OpenAI API key required for OpenAI embeddings")
            openai.api_key = openai_api_key
            self.model = None
            # OpenAI text-embedding-ada-002 has 1536 dimensions
            self.dimension = dimension or 1536
        else:
            raise ValueError(f"Unknown embedding type: {embedding_type}")
        
        # Initialize FAISS index
        self.index = None
        self.metadata_store: List[Dict] = []
        self._initialize_index()
        
        # Load existing index if path provided
        if index_path and Path(index_path).exists():
            self.load_index(index_path)
    
    def _initialize_index(self):
        """Initialize empty FAISS index."""
        if not FAISS_AVAILABLE:
            raise ImportError("FAISS is required for vector indexing")
        
        # Use L2 distance (Euclidean) - can switch to cosine with normalization
        self.index = faiss.IndexFlatL2(self.dimension)
        logger.info(f"Initialized FAISS index with dimension {self.dimension}")
    
    def generate_embeddings(self, texts: Union[str, List[str]]) -> np.ndarray:
        """
        Generate embeddings for text(s).
        
        Args:
            texts: Single text string or list of texts
            
        Returns:
            Numpy array of embeddings (shape: (n, dimension))
        """
        if isinstance(texts, str):
            texts = [texts]
        
        if self.embedding_type == "local":
            embeddings = self.model.encode(texts, show_progress_bar=False)
            return np.array(embeddings).astype('float32')
        elif self.embedding_type == "openai":
            embeddings = []
            for text in texts:
                response = openai.Embedding.create(
                    input=text,
                    model=self.model_name if self.model_name else "text-embedding-ada-002"
                )
                embeddings.append(response['data'][0]['embedding'])
            embeddings = np.array(embeddings).astype('float32')
            return embeddings
    
    def add_documents(
        self,
        texts: List[str],
        metadatas: Optional[List[Dict]] = None
    ) -> List[int]:
        """
        Add documents to the index.
        
        Args:
            texts: List of text chunks to add
            metadatas: Optional list of metadata dicts (one per text)
            
        Returns:
            List of document IDs (indices in the index)
        """
        if metadatas is None:
            metadatas = [{}] * len(texts)
        
        if len(texts) != len(metadatas):
            raise ValueError("Texts and metadatas must have same length")
        
        # Generate embeddings
        logger.info(f"Generating embeddings for {len(texts)} documents...")
        embeddings = self.generate_embeddings(texts)
        
        # Add to FAISS index
        self.index.add(embeddings)
        
        # Store metadata
        start_id = len(self.metadata_store)
        for i, metadata in enumerate(metadatas):
            doc_id = start_id + i
            self.metadata_store.append({
                'doc_id': doc_id,
                'text': texts[i],
                **metadata
            })
        
        logger.info(f"Added {len(texts)} documents to index. Total: {self.index.ntotal}")
        return list(range(start_id, start_id + len(texts)))
    
    def search(
        self,
        query: str,
        k: int = 5,
        filter_metadata: Optional[Dict] = None
    ) -> List[Dict]:
        """
        Search for similar documents.
        
        Args:
            query: Query text
            k: Number of results to return
            filter_metadata: Optional metadata filters (not implemented in basic version)
            
        Returns:
            List of result dicts with 'text', 'metadata', 'score', 'doc_id'
        """
        if self.index.ntotal == 0:
            return []
        
        # Generate query embedding
        query_embedding = self.generate_embeddings(query)
        
        # Search in FAISS
        k = min(k, self.index.ntotal)
        distances, indices = self.index.search(query_embedding, k)
        
        # Format results
        results = []
        for i, (distance, idx) in enumerate(zip(distances[0], indices[0])):
            if idx < 0:  # FAISS returns -1 for invalid indices
                continue
            
            doc_metadata = self.metadata_store[idx].copy()
            results.append({
                'text': doc_metadata.pop('text', ''),
                'metadata': doc_metadata,
                'score': float(distance),
                'distance': float(distance),
                'doc_id': int(idx),
                'rank': i + 1
            })
        
        return results
    
    def save_index(self, path: Optional[str] = None):
        """
        Save FAISS index and metadata to disk.
        
        Args:
            path: Optional path to save (uses self.index_path if not provided)
        """
        save_path = path or self.index_path
        if not save_path:
            raise ValueError("No path provided for saving index")
        
        save_path = Path(save_path)
        save_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Save FAISS index
        faiss.write_index(self.index, str(save_path))
        
        # Save metadata
        metadata_path = save_path.with_suffix('.pkl')
        with open(metadata_path, 'wb') as f:
            pickle.dump(self.metadata_store, f)
        
        logger.info(f"Saved index to {save_path} and metadata to {metadata_path}")
    
    def load_index(self, path: Optional[str] = None):
        """
        Load FAISS index and metadata from disk.
        
        Args:
            path: Optional path to load (uses self.index_path if not provided)
        """
        load_path = path or self.index_path
        if not load_path:
            raise ValueError("No path provided for loading index")
        
        load_path = Path(load_path)
        if not load_path.exists():
            logger.warning(f"Index file not found: {load_path}")
            return
        
        # Load FAISS index
        self.index = faiss.read_index(str(load_path))
        
        # Load metadata
        metadata_path = load_path.with_suffix('.pkl')
        if metadata_path.exists():
            with open(metadata_path, 'rb') as f:
                self.metadata_store = pickle.load(f)
        
        logger.info(f"Loaded index from {load_path}. Total documents: {self.index.ntotal}")
    
    def get_stats(self) -> Dict:
        """Get statistics about the index."""
        return {
            'total_documents': self.index.ntotal,
            'dimension': self.dimension,
            'embedding_type': self.embedding_type,
            'model_name': self.model_name
        }

