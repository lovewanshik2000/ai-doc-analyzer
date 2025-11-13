# Document Intelligence Platform

A production-quality AI-Powered Document Intelligence Platform that ingests PDFs and images, performs OCR, indexes text with embeddings, and answers user questions using Retrieval-Augmented Generation (RAG).

## 🚀 Features

- **Document Ingestion**: Support for PDFs, images (PNG, JPG, TIFF, BMP), and text files
- **OCR Processing**: Automatic OCR for scanned documents and images using Tesseract
- **Text Chunking**: Multiple chunking strategies (fixed, sentence, paragraph) with overlap
- **Vector Embeddings**: Local embeddings (sentence-transformers) or OpenAI embeddings
- **Semantic Search**: FAISS-based vector similarity search
- **RAG Q&A**: Answer questions using retrieved context with OpenAI GPT or open-source LLMs
- **Web Interface**: Streamlit frontend for easy document upload and querying
- **REST API**: FastAPI backend with `/upload` and `/ask` endpoints
- **Docker Support**: Containerized deployment with docker-compose
- **CI/CD Ready**: GitHub Actions workflow included

## 📋 Prerequisites

### System Dependencies

```bash
# Ubuntu/Debian
sudo apt-get update
sudo apt-get install -y \
    poppler-utils \
    tesseract-ocr \
    tesseract-ocr-eng \
    libtesseract-dev

# macOS
brew install poppler tesseract tesseract-lang

# Windows
# Download and install:
# - Poppler: https://github.com/oschwartz10612/poppler-windows/releases
# - Tesseract: https://github.com/UB-Mannheim/tesseract/wiki
```

### Python

Python 3.10 or higher is required.

## 🛠️ Installation

### 1. Clone and Setup

```bash
cd doc-intel
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 2. Environment Configuration

Create a `.env` file in the project root:

```bash
cp .env.example .env
```

Edit `.env` and set your configuration:

```env
# OpenAI API Key (required for OpenAI embeddings/LLM)
OPENAI_API_KEY=your_api_key_here

# Embedding Configuration
EMBEDDING_TYPE=local  # or 'openai'
EMBEDDING_MODEL=sentence-transformers/all-MiniLM-L6-v2

# LLM Configuration
LLM_TYPE=openai  # or 'huggingface'
LLM_MODEL=gpt-3.5-turbo

# Chunking Configuration
CHUNK_SIZE=500
CHUNK_OVERLAP=50
CHUNK_STRATEGY=sentence
```

## 🚀 Quick Start

### Option 1: Run Locally

#### Start Backend

```bash
cd backend
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

#### Start Frontend (in another terminal)

```bash
cd frontend
streamlit run app.py
```

Access the frontend at: http://localhost:8501

### Option 2: Docker Compose

```bash
# Build and start all services
docker-compose -f infra/docker-compose.yml up --build

# Or run in background
docker-compose -f infra/docker-compose.yml up -d
```

Access:
- Frontend: http://localhost:8501
- Backend API: http://localhost:8000
- API Docs: http://localhost:8000/docs

## 📖 Usage

### 1. Upload Documents

#### Via Web UI
1. Open the Streamlit frontend
2. Go to "Upload Documents" tab
3. Select a file (PDF, image, or text)
4. Click "Upload & Process"

#### Via API

```bash
curl -X POST "http://localhost:8000/upload" \
  -F "file=@document.pdf" \
  -F "chunk_strategy=sentence"
```

Response:
```json
{
  "message": "Document processed successfully",
  "document_id": "uuid-here",
  "chunks_created": 15,
  "total_chars": 7500
}
```

### 2. Ask Questions

#### Via Web UI
1. Go to "Ask Questions" tab
2. Type your question in the chat input
3. View answer with source citations

#### Via API

```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is the main topic of the document?",
    "k": 5,
    "max_context_length": 2000
  }'
```

Response:
```json
{
  "answer": "The document discusses...",
  "sources": [
    {
      "rank": 1,
      "score": 0.1234,
      "doc_id": 0,
      "filename": "document.pdf"
    }
  ],
  "query": "What is the main topic?",
  "model": "gpt-3.5-turbo"
}
```

## 🏗️ Architecture

```
┌─────────────┐
│   Frontend  │  Streamlit UI
│  (Streamlit)│
└──────┬──────┘
       │ HTTP
┌──────▼──────┐
│   Backend   │  FastAPI
│   (FastAPI) │
└──────┬──────┘
       │
   ┌───┴───┐
   │       │
┌──▼──┐ ┌──▼────┐
│Ingest│ │Embed │
│      │ │      │
└──┬───┘ └──┬───┘
   │        │
┌──▼────────▼──┐
│   FAISS      │  Vector Index
│   Index      │
└──────────────┘
```

### Components

1. **Ingestion Service** (`ingestion.py`): Extracts text from PDFs/images, performs OCR
2. **Chunker** (`chunker.py`): Splits text into manageable chunks
3. **Embedding Service** (`embeddings.py`): Generates embeddings and manages FAISS index
4. **Retrieval Service** (`retrieval.py`): Performs semantic search
5. **Generator** (`generator.py`): Generates answers using LLM with RAG context
6. **FastAPI App** (`app.py`): REST API endpoints

## 🔧 Configuration

### Embedding Options

**Local (Default)**
- Model: `sentence-transformers/all-MiniLM-L6-v2`
- Dimension: 384
- No API costs, runs offline

**OpenAI**
- Model: `text-embedding-ada-002`
- Dimension: 1536
- Requires API key, better quality

### LLM Options

**OpenAI (Default)**
- Models: `gpt-3.5-turbo`, `gpt-4`
- High quality, requires API key

**Hugging Face**
- Models: `mistral-7b`, `llama-2-7b-chat`, etc.
- Free, runs locally (requires GPU for best performance)

### Chunking Strategies

- **sentence**: Splits at sentence boundaries (recommended)
- **paragraph**: Splits at paragraph boundaries
- **fixed**: Fixed-size chunks with overlap

## 🧪 Testing

```bash
# Run all tests
pytest tests/

# Run specific test file
pytest tests/test_chunker.py

# Run with coverage
pytest --cov=backend tests/
```

## 📁 Project Structure

```
doc-intel/
├── backend/
│   ├── app.py              # FastAPI application
│   ├── ingestion.py        # Document ingestion & OCR
│   ├── chunker.py          # Text chunking utilities
│   ├── embeddings.py       # Embedding generation & FAISS
│   ├── retrieval.py        # Semantic search
│   ├── generator.py        # LLM answer generation
│   └── Dockerfile          # Backend container
├── frontend/
│   ├── app.py              # Streamlit UI
│   └── Dockerfile          # Frontend container
├── tests/                  # Test files
├── notebooks/              # Jupyter notebooks (optional)
├── infra/
│   └── docker-compose.yml  # Docker compose config
├── data/                   # Data directory (created at runtime)
├── requirements.txt        # Python dependencies
└── README.md              # This file
```

## 🔍 API Endpoints

### `GET /`
Root endpoint with API information

### `GET /health`
Health check and service status

### `GET /stats`
Get index statistics (total documents, etc.)

### `POST /upload`
Upload and process a document
- **Body**: multipart/form-data with `file`
- **Optional**: `chunk_size`, `chunk_strategy`

### `POST /ask`
Ask a question
- **Body**: JSON with `query`, `k`, `max_context_length`

### `POST /ask/stream`
Streaming answer (SSE)
- **Body**: JSON with `query`, `k`, `max_context_length`

## 🐳 Docker Deployment

### Build Individual Services

```bash
# Backend
docker build -f backend/Dockerfile -t doc-intel-backend .

# Frontend
docker build -f frontend/Dockerfile -t doc-intel-frontend .
```

### Docker Compose

```bash
# Start services
docker-compose -f infra/docker-compose.yml up

# Stop services
docker-compose -f infra/docker-compose.yml down

# View logs
docker-compose -f infra/docker-compose.yml logs -f
```

## 🔐 Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `OPENAI_API_KEY` | OpenAI API key | Required for OpenAI |
| `DATA_DIR` | Data directory path | `data` |
| `OCR_ENABLED` | Enable OCR | `true` |
| `OCR_LANG` | Tesseract language | `eng` |
| `CHUNK_SIZE` | Chunk size in chars | `500` |
| `CHUNK_OVERLAP` | Chunk overlap | `50` |
| `CHUNK_STRATEGY` | Chunking strategy | `sentence` |
| `EMBEDDING_TYPE` | `local` or `openai` | `local` |
| `EMBEDDING_MODEL` | Embedding model name | `sentence-transformers/all-MiniLM-L6-v2` |
| `LLM_TYPE` | `openai` or `huggingface` | `openai` |
| `LLM_MODEL` | LLM model name | `gpt-3.5-turbo` |
| `LLM_TEMPERATURE` | LLM temperature | `0.7` |
| `LLM_MAX_TOKENS` | Max tokens in response | `500` |
| `BACKEND_URL` | Backend URL for frontend | `http://localhost:8000` |

## 🚧 Troubleshooting

### OCR Not Working
- Ensure Tesseract is installed: `tesseract --version`
- Check language packs: `tesseract --list-langs`
- Set `OCR_LANG` environment variable

### FAISS Import Error
- Install: `pip install faiss-cpu` (or `faiss-gpu` for GPU)

### OpenAI API Errors
- Verify API key is set correctly
- Check API quota and billing

### Low Quality Answers
- Increase `k` (number of retrieved documents)
- Increase `max_context_length`
- Try different chunking strategies
- Use OpenAI embeddings for better retrieval

## 🔮 Future Enhancements

- [ ] Evaluation metrics (precision@k, MRR)
- [ ] Fine-tuning support
- [ ] Multi-modal support (tables, charts)
- [ ] Advanced reranking (cross-encoders)
- [ ] Pinecone integration for scalable indexing
- [ ] Monitoring and logging (Prometheus, Grafana)
- [ ] Authentication and user management
- [ ] Document versioning
- [ ] Batch processing API

## 📝 License

This project is provided as-is for educational and development purposes.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📧 Support

For issues and questions, please open an issue on the repository.

---

**Built with ❤️ using FastAPI, Streamlit, FAISS, and OpenAI**

