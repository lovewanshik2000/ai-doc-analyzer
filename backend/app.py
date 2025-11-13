"""
FastAPI application for Document Intelligence Platform.
Provides /upload and /ask endpoints for document ingestion and Q&A.
"""

import os
import uuid
from typing import Optional, List
from pathlib import Path
import logging
import time

from fastapi import FastAPI, File, UploadFile, HTTPException, Form
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel

from .ingestion import DocumentIngestionService
from .chunker import TextChunker
from .embeddings import EmbeddingService
from .retrieval import RetrievalService
from .generator import LLMGenerator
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

# Initialize FastAPI app
app = FastAPI(
    title="Document Intelligence Platform",
    description="AI-Powered Document Intelligence with RAG",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global services (initialized on startup)
ingestion_service: Optional[DocumentIngestionService] = None
chunker: Optional[TextChunker] = None
embedding_service: Optional[EmbeddingService] = None
retrieval_service: Optional[RetrievalService] = None
generator: Optional[LLMGenerator] = None

# Data directory
DATA_DIR = Path(os.getenv("DATA_DIR", "data"))
DATA_DIR.mkdir(parents=True, exist_ok=True)
INDEX_PATH = DATA_DIR / "faiss_index"
UPLOAD_DIR = DATA_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)


# Request/Response models
class QueryRequest(BaseModel):
    query: str
    k: Optional[int] = 5
    max_context_length: Optional[int] = 2000


class QueryResponse(BaseModel):
    answer: str
    sources: List[dict]
    query: str
    model: str


class UploadResponse(BaseModel):
    message: str
    document_id: str
    chunks_created: int
    total_chars: int


@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    global ingestion_service, chunker, embedding_service, retrieval_service, generator
    
    logger.info("Initializing services...")
    
    # Initialize ingestion service
    ingestion_service = DocumentIngestionService(
        ocr_enabled=os.getenv("OCR_ENABLED", "true").lower() == "true",
        ocr_lang=os.getenv("OCR_LANG", "eng")
    )
    
    # Initialize chunker
    chunk_size = int(os.getenv("CHUNK_SIZE", "500"))
    chunk_overlap = int(os.getenv("CHUNK_OVERLAP", "50"))
    chunk_strategy = os.getenv("CHUNK_STRATEGY", "sentence")
    chunker = TextChunker(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        strategy=chunk_strategy
    )
    
    # Initialize embedding service with retry logic
    embedding_type = os.getenv("EMBEDDING_TYPE", "local")
    model_name = os.getenv("EMBEDDING_MODEL", "sentence-transformers/all-MiniLM-L6-v2")
    
    max_retries = 3
    for attempt in range(max_retries):
        try:
            embedding_service = EmbeddingService(
                model_name=model_name,
                embedding_type=embedding_type,
                openai_api_key=os.getenv("OPENAI_API_KEY"),
                index_path=str(INDEX_PATH)
            )
            break
        except Exception as e:
            logger.warning(f"Embedding service initialization attempt {attempt + 1}/{max_retries} failed: {e}")
            if attempt < max_retries - 1:
                wait_time = (attempt + 1) * 5
                logger.info(f"Retrying in {wait_time} seconds...")
                time.sleep(wait_time)
            else:
                # Fallback to OpenAI if available
                if os.getenv("OPENAI_API_KEY") and embedding_type == "local":
                    logger.warning("Falling back to OpenAI embeddings...")
                    embedding_service = EmbeddingService(
                        model_name="text-embedding-ada-002",
                        embedding_type="openai",
                        openai_api_key=os.getenv("OPENAI_API_KEY"),
                        index_path=str(INDEX_PATH)
                    )
                else:
                    raise
    
    # Initialize retrieval service
    retrieval_service = RetrievalService(embedding_service)
    
    # Initialize generator
    llm_type = os.getenv("LLM_TYPE", "gemini")
    llm_model = os.getenv("LLM_MODEL", "gemini-pro")
    try:
        generator = LLMGenerator(
            model_type=llm_type,
            model_name=llm_model,
            openai_api_key=os.getenv("OPENAI_API_KEY"),
            gemini_api_key=os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY"),
            temperature=float(os.getenv("LLM_TEMPERATURE", "0.7")),
            max_tokens=int(os.getenv("LLM_MAX_TOKENS", "500"))
        )
    except Exception as e:
        logger.warning(f"LLM generator initialization failed: {e}")
        api_key_var = "GOOGLE_API_KEY" if llm_type == "gemini" else "OPENAI_API_KEY"
        logger.info(f"LLM features will be limited. Set {api_key_var} for full functionality.")
        generator = None
    
    logger.info("Services initialized successfully")


@app.get("/")
async def root():
    """Root endpoint."""
    return {
        "message": "Document Intelligence Platform API",
        "version": "1.0.0",
        "endpoints": {
            "upload": "/upload",
            "ask": "/ask",
            "health": "/health",
            "stats": "/stats"
        }
    }


@app.get("/health")
async def health():
    """Health check endpoint."""
    stats = embedding_service.get_stats() if embedding_service else {}
    return {
        "status": "healthy",
        "services": {
            "ingestion": ingestion_service is not None,
            "embedding": embedding_service is not None,
            "retrieval": retrieval_service is not None,
            "generator": generator is not None
        },
        "index_stats": stats
    }


@app.get("/stats")
async def stats():
    """Get index statistics."""
    if not embedding_service:
        raise HTTPException(status_code=500, detail="Embedding service not initialized")
    
    return embedding_service.get_stats()


@app.post("/upload", response_model=UploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    chunk_size: Optional[int] = Form(None),
    chunk_strategy: Optional[str] = Form("sentence")
):
    """
    Upload and process a document.
    
    Args:
        file: Uploaded file (PDF, image, or text)
        chunk_size: Optional chunk size override
        chunk_strategy: Chunking strategy (fixed, sentence, paragraph)
    
    Returns:
        Upload response with document ID and processing info
    """
    if not ingestion_service or not chunker or not embedding_service:
        raise HTTPException(status_code=500, detail="Services not initialized")
    
    try:
        # Read file bytes
        file_bytes = await file.read()
        filename = file.filename or "unknown"
        
        logger.info(f"Processing uploaded file: {filename}")
        
        # Ingest document
        doc_result = ingestion_service.ingest_bytes(file_bytes, filename)
        text = doc_result['text']
        metadata = doc_result['metadata']
        
        if not text or len(text.strip()) < 10:
            raise HTTPException(
                status_code=400,
                detail="Document contains no extractable text"
            )
        
        # Generate document ID
        doc_id = str(uuid.uuid4())
        metadata['document_id'] = doc_id
        metadata['filename'] = filename
        
        # Chunk text
        chunker_override = chunker
        if chunk_size:
            chunker_override = TextChunker(
                chunk_size=chunk_size,
                chunk_overlap=chunker.chunk_overlap,
                strategy=chunk_strategy
            )
        
        chunks = chunker_override.chunk_text(text, metadata=metadata)
        
        if not chunks:
            raise HTTPException(status_code=400, detail="No chunks created from document")
        
        # Extract chunk texts and metadatas
        chunk_texts = [chunk.text for chunk in chunks]
        chunk_metadatas = [
            {
                **chunk.metadata,
                'chunk_id': chunk.chunk_id,
                'start_index': chunk.start_index,
                'end_index': chunk.end_index
            }
            for chunk in chunks
        ]
        
        # Add to embedding index
        embedding_service.add_documents(chunk_texts, chunk_metadatas)
        
        # Save index
        embedding_service.save_index()
        
        # Save uploaded file
        file_path = UPLOAD_DIR / f"{doc_id}_{filename}"
        with open(file_path, 'wb') as f:
            f.write(file_bytes)
        
        logger.info(f"Successfully processed document {doc_id}: {len(chunks)} chunks")
        
        return UploadResponse(
            message="Document processed successfully",
            document_id=doc_id,
            chunks_created=len(chunks),
            total_chars=len(text)
        )
    
    except Exception as e:
        logger.error(f"Error processing file: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error processing file: {str(e)}")


@app.post("/ask", response_model=QueryResponse)
async def ask_question(request: QueryRequest):
    """
    Ask a question and get an answer using RAG.
    
    Args:
        request: Query request with question and optional parameters
    
    Returns:
        Query response with answer and sources
    """
    if not retrieval_service:
        raise HTTPException(status_code=500, detail="Retrieval service not initialized")
    
    if not generator:
        llm_type = os.getenv("LLM_TYPE", "gemini")
        api_key_var = "GOOGLE_API_KEY" if llm_type == "gemini" else "OPENAI_API_KEY"
        raise HTTPException(
            status_code=503,
            detail=f"LLM generator not available. Set {api_key_var} to enable Q&A features."
        )
    
    try:
        query = request.query.strip()
        if not query:
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        k = request.k or 5
        max_context_length = request.max_context_length or 2000
        
        logger.info(f"Processing query: {query[:50]}...")
        
        # Retrieve relevant context
        retrieval_result = retrieval_service.retrieve_with_context(
            query=query,
            k=k,
            max_context_length=max_context_length
        )
        
        if not retrieval_result['context']:
            return QueryResponse(
                answer="I couldn't find any relevant information in the documents to answer your question. Please make sure documents have been uploaded first.",
                sources=[],
                query=query,
                model=generator.model_name
            )
        
        # Generate answer
        answer_result = generator.generate_answer(
            query=query,
            context=retrieval_result['context'],
            sources=retrieval_result['sources']
        )
        
        return QueryResponse(
            answer=answer_result['answer'],
            sources=answer_result['sources'],
            query=query,
            model=answer_result['model']
        )
    
    except Exception as e:
        logger.error(f"Error processing query: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error processing query: {str(e)}")


@app.post("/ask/stream")
async def ask_question_stream(request: QueryRequest):
    """
    Ask a question and get streaming answer.
    
    Args:
        request: Query request
    
    Returns:
        Streaming response
    """
    if not retrieval_service or not generator:
        raise HTTPException(status_code=500, detail="Services not initialized")
    
    try:
        query = request.query.strip()
        if not query:
            raise HTTPException(status_code=400, detail="Query cannot be empty")
        
        k = request.k or 5
        max_context_length = request.max_context_length or 2000
        
        # Retrieve relevant context
        retrieval_result = retrieval_service.retrieve_with_context(
            query=query,
            k=k,
            max_context_length=max_context_length
        )
        
        if not retrieval_result['context']:
            from fastapi.responses import StreamingResponse
            async def error_gen():
                yield f"data: {JSONResponse(content={'error': 'No relevant context found'}).body}\n\n"
            return StreamingResponse(error_gen(), media_type="text/event-stream")
        
        # Stream answer
        from fastapi.responses import StreamingResponse
        import json
        
        async def generate():
            try:
                for chunk in generator.generate_streaming_answer(
                    query=query,
                    context=retrieval_result['context'],
                    sources=retrieval_result['sources']
                ):
                    yield f"data: {json.dumps({'chunk': chunk})}\n\n"
                yield "data: [DONE]\n\n"
            except Exception as e:
                yield f"data: {json.dumps({'error': str(e)})}\n\n"
        
        return StreamingResponse(generate(), media_type="text/event-stream")
    
    except Exception as e:
        logger.error(f"Error in streaming: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error: {str(e)}")


if __name__ == "__main__":
    import uvicorn
    import sys
    from pathlib import Path
    
    # Add parent directory to path for imports
    sys.path.insert(0, str(Path(__file__).parent.parent))
    
    uvicorn.run(app, host="0.0.0.0", port=8000)
