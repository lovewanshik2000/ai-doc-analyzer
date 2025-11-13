# How to Run the Document Intelligence Platform

## 🚀 Quick Start (3 Steps)

### Step 1: Initial Setup (One-time)

```bash
cd doc-intel

# Run the automated setup script
./setup.sh
```

This will:
- Check Python version (needs 3.10+)
- Create virtual environment
- Install all dependencies
- Create .env file
- Check system dependencies

**Note:** If you get permission errors, run: `chmod +x setup.sh` first

### Step 2: Configure (Optional)

If you want to use OpenAI for LLM answers, edit `.env`:
```bash
nano .env  # or use your favorite editor
```

Add your OpenAI API key:
```
OPENAI_API_KEY=sk-your-key-here
```

**Note:** You can skip this if you only want to test with local embeddings (no LLM answers).

### Step 3: Run the Platform

You need **TWO terminals** running simultaneously:

#### Terminal 1 - Backend Server
```bash
cd doc-intel
source venv/bin/activate  # Activate virtual environment
./run_backend.sh
```

You should see:
```
INFO:     Uvicorn running on http://0.0.0.0:8000
```

#### Terminal 2 - Frontend UI
```bash
cd doc-intel
source venv/bin/activate  # Activate virtual environment
./run_frontend.sh
```

You should see:
```
You can now view your Streamlit app in your browser.
Local URL: http://localhost:8501
```

## 🌐 Access the Platform

1. **Frontend (Web UI)**: Open http://localhost:8501 in your browser
2. **Backend API Docs**: Open http://localhost:8000/docs for interactive API documentation

## 📝 Test It Out

1. **Upload a Document**:
   - In the web UI, go to "Upload Documents" tab
   - Click "Choose a file" and select `data/sample_document.txt`
   - Click "Upload & Process"
   - Wait for "✅ Document processed successfully!"

2. **Ask a Question**:
   - Go to "Ask Questions" tab
   - Type: "What are the key features of the platform?"
   - Press Enter
   - See the AI-generated answer with sources!

## 🐳 Alternative: Docker (Easier)

If you prefer Docker, you can run everything with one command:

```bash
cd doc-intel
docker-compose -f infra/docker-compose.yml up --build
```

This starts both backend and frontend automatically. Access at:
- Frontend: http://localhost:8501
- Backend: http://localhost:8000

## 🔧 Manual Commands (If Scripts Don't Work)

### Backend:
```bash
cd doc-intel
source venv/bin/activate
export PYTHONPATH="${PYTHONPATH}:$(pwd)"
uvicorn backend.app:app --reload --host 0.0.0.0 --port 8000
```

### Frontend:
```bash
cd doc-intel
source venv/bin/activate
streamlit run frontend/app.py
```

## ⚠️ Troubleshooting

### "Command not found" errors
```bash
# Make scripts executable
chmod +x setup.sh run_backend.sh run_frontend.sh
```

### Port already in use
```bash
# Kill process on port 8000
lsof -ti:8000 | xargs kill -9

# Kill process on port 8501
lsof -ti:8501 | xargs kill -9
```

### Missing system dependencies
```bash
# Install Tesseract (for OCR)
sudo apt-get install tesseract-ocr tesseract-ocr-eng

# Install Poppler (for PDF processing)
sudo apt-get install poppler-utils
```

### Import errors
```bash
# Make sure virtual environment is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
```

### OpenAI API errors
- Make sure you set `OPENAI_API_KEY` in `.env` file
- Or set `LLM_TYPE=local` to use local models (if you have Hugging Face models)

## 📊 Verify It's Working

Test the backend API:
```bash
curl http://localhost:8000/health
```

Should return:
```json
{"status":"healthy","services":{...}}
```

## 🎯 Next Steps

- Read [README.md](README.md) for full documentation
- Check [QUICKSTART.md](QUICKSTART.md) for more details
- Explore API at http://localhost:8000/docs

