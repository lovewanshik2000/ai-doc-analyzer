#!/bin/bash
cd "$(dirname "$0")"
source venv/bin/activate
export PYTHONPATH="${PYTHONPATH}:$(pwd)"

echo "Starting Backend..."
uvicorn backend.app:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

sleep 3

echo "Starting Frontend..."
streamlit run frontend/app.py --server.port 8501 --server.address 0.0.0.0 --server.headless true &
FRONTEND_PID=$!

sleep 5

echo ""
echo "═══════════════════════════════════════════════════════"
echo "  🚀 Services Started!"
echo "═══════════════════════════════════════════════════════"
echo "  Backend:  http://localhost:8000"
echo "  Frontend: http://localhost:8501"
echo "  API Docs:  http://localhost:8000/docs"
echo "═══════════════════════════════════════════════════════"
echo ""
echo "Backend PID: $BACKEND_PID"
echo "Frontend PID: $FRONTEND_PID"
echo ""
echo "To stop: kill $BACKEND_PID $FRONTEND_PID"
