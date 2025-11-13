# Quick Start Guide

## Prerequisites Check

```bash
# Check Python version (need 3.10+)
python --version

# Check Tesseract
tesseract --version

# Check Poppler (for PDF processing)
pdftoppm -v
```

## Installation (5 minutes)

```bash
# 1. Navigate to project
cd doc-intel

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 3. Install dependencies
pip install -r requirements.txt

# 4. Set up environment (optional, for OpenAI)
cp .env.example .env
# Edit .env and add your OPENAI_API_KEY if using OpenAI
```

## Run the Platform

### Option 1: Using Scripts (Easiest)

**Terminal 1 - Backend:**
```bash
./run_backend.sh
# Or: python -m uvicorn backend.app:app --reload
```

**Terminal 2 - Frontend:**
```bash
./run_frontend.sh
# Or: streamlit run frontend/app.py
```

### Option 2: Docker Compose

```bash
docker-compose -f infra/docker-compose.yml up --build
```

## Test It Out

1. **Open Frontend**: http://localhost:8501
2. **Upload Sample Document**: 
   - Go to "Upload Documents" tab
   - Upload `data/sample_document.txt`
3. **Ask a Question**:
   - Go to "Ask Questions" tab
   - Try: "What are the key features of the platform?"

## API Testing

```bash
# Health check
curl http://localhost:8000/health

# Upload document
curl -X POST "http://localhost:8000/upload" \
  -F "file=@data/sample_document.txt"

# Ask question
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{"query": "What is this document about?", "k": 3}'
```

## Troubleshooting

**Backend won't start:**
- Check if port 8000 is available
- Ensure all dependencies are installed
- Check logs for errors

**OCR not working:**
- Install Tesseract: `sudo apt-get install tesseract-ocr`
- Verify: `tesseract --version`

**OpenAI errors:**
- Set `OPENAI_API_KEY` in `.env` file
- Or use local embeddings: `EMBEDDING_TYPE=local`

**Import errors:**
- Ensure you're in the project root
- Activate virtual environment
- Check PYTHONPATH

## Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Check out example notebooks in `notebooks/`
- Explore the API docs at http://localhost:8000/docs

