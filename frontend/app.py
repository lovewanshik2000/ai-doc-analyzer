"""
Streamlit frontend for Document Intelligence Platform.
Provides UI for document upload and Q&A.
"""

import streamlit as st
import requests
import os
from typing import Optional
import json
from dotenv import load_dotenv
from pathlib import Path

# --- Load environment variables from infra/.env ---
env_path = Path(__file__).resolve().parent.parent / "infra" / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    print(f"⚠️  Warning: .env file not found at {env_path}")

# Configuration
# In Docker, use service name; locally use localhost
BACKEND_URL = os.getenv("BACKEND_URL", "http://backend:8000" if os.getenv("DOCKER_ENV") else "http://localhost:8000")

# Page config
st.set_page_config(
    page_title="Document Intelligence Platform",
    page_icon="📄",
    layout="wide"
)

# Custom CSS
st.markdown("""
    <style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .stButton>button {
        width: 100%;
        background-color: #1f77b4;
        color: white;
        font-weight: bold;
    }
    .source-box {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        margin: 0.5rem 0;
    }
    </style>
""", unsafe_allow_html=True)

# Initialize session state
if 'uploaded_docs' not in st.session_state:
    st.session_state.uploaded_docs = []
if 'messages' not in st.session_state:
    st.session_state.messages = []


def check_backend_health() -> bool:
    """Check if backend is available."""
    try:
        # Try primary URL
        response = requests.get(f"{BACKEND_URL}/health", timeout=5)
        if response.status_code == 200:
            return True
    except:
        pass
    
    # Fallback: try localhost if in Docker
    if "backend" in BACKEND_URL:
        try:
            response = requests.get("http://localhost:8000/health", timeout=2)
            return response.status_code == 200
        except:
            pass
    
    return False


def upload_document(file, chunk_size: Optional[int] = None, chunk_strategy: str = "sentence"):
    """Upload document to backend."""
    try:
        files = {"file": (file.name, file.getvalue(), file.type)}
        data = {}
        if chunk_size:
            data["chunk_size"] = chunk_size
        data["chunk_strategy"] = chunk_strategy
        
        response = requests.post(
            f"{BACKEND_URL}/upload",
            files=files,
            data=data,
            timeout=60
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return {"error": response.text}
    except Exception as e:
        return {"error": str(e)}


def ask_question(query: str, k: int = 5, max_context: int = 2000):
    """Send question to backend."""
    try:
        response = requests.post(
            f"{BACKEND_URL}/ask",
            json={
                "query": query,
                "k": k,
                "max_context_length": max_context
            },
            timeout=60
        )
        
        if response.status_code == 200:
            return response.json()
        else:
            return {"error": response.text}
    except Exception as e:
        return {"error": str(e)}


def get_stats():
    """Get backend statistics."""
    try:
        response = requests.get(f"{BACKEND_URL}/stats", timeout=5)
        if response.status_code == 200:
            return response.json()
        return None
    except:
        return None


# Main UI
st.markdown('<p class="main-header">📄 Document Intelligence Platform</p>', unsafe_allow_html=True)

# Check backend connection
if not check_backend_health():
    st.error(f"⚠️ Backend not available at {BACKEND_URL}. Please ensure the backend is running.")
    st.stop()

# Sidebar
with st.sidebar:
    st.header("⚙️ Settings")
    
    # Backend stats
    stats = get_stats()
    if stats:
        st.subheader("📊 Index Statistics")
        st.write(f"**Total Documents:** {stats.get('total_documents', 0)}")
        st.write(f"**Embedding Type:** {stats.get('embedding_type', 'N/A')}")
        st.write(f"**Model:** {stats.get('model_name', 'N/A')}")
    
    st.divider()
    
    # Query settings
    st.subheader("🔍 Query Settings")
    k_results = st.slider("Number of results (k)", 1, 20, 5)
    max_context = st.slider("Max context length", 500, 5000, 2000, step=100)
    
    st.divider()
    
    # Chunking settings
    st.subheader("📝 Chunking Settings")
    chunk_size = st.number_input("Chunk size", 100, 2000, 500, step=50)
    chunk_strategy = st.selectbox(
        "Chunking strategy",
        ["sentence", "paragraph", "fixed"],
        index=0
    )

# Main content
tab1, tab2 = st.tabs(["📤 Upload Documents", "💬 Ask Questions"])

# Upload tab
with tab1:
    st.header("Upload Documents")
    st.write("Upload PDFs, images, or text files for processing and indexing.")
    
    uploaded_file = st.file_uploader(
        "Choose a file",
        type=['pdf', 'png', 'jpg', 'jpeg', 'tiff', 'bmp', 'txt'],
        help="Supported formats: PDF, images (PNG, JPG, TIFF, BMP), and text files"
    )
    
    if uploaded_file is not None:
        col1, col2 = st.columns([3, 1])
        
        with col1:
            st.write(f"**File:** {uploaded_file.name}")
            st.write(f"**Size:** {uploaded_file.size / 1024:.2f} KB")
            st.write(f"**Type:** {uploaded_file.type}")
        
        with col2:
            if st.button("🚀 Upload & Process", type="primary"):
                with st.spinner("Processing document..."):
                    result = upload_document(
                        uploaded_file,
                        chunk_size=chunk_size,
                        chunk_strategy=chunk_strategy
                    )
                    
                    if "error" in result:
                        st.error(f"❌ Error: {result['error']}")
                    else:
                        st.success("✅ Document processed successfully!")
                        st.json(result)
                        
                        # Add to session state
                        st.session_state.uploaded_docs.append({
                            "name": uploaded_file.name,
                            "doc_id": result.get("document_id"),
                            "chunks": result.get("chunks_created", 0)
                        })
                        
                        # Refresh stats
                        st.rerun()

# Q&A tab
with tab2:
    st.header("Ask Questions")
    st.write("Ask questions about your uploaded documents using AI-powered RAG.")
    
    chat_container = st.container()
    with chat_container:
        for message in st.session_state.messages:
            with st.chat_message(message["role"]):
                if message.get("is_error"):
                    st.error(message["content"])
                else:
                    st.write(message["content"])
                
                if message["role"] == "assistant" and message.get("sources"):
                    with st.expander("📚 Sources"):
                        for i, source in enumerate(message["sources"], 1):
                            st.markdown(f"""
                            <div class="source-box">
                                <strong>Source {i}</strong><br>
                                <small>Score: {source.get('score', 'N/A'):.4f} | 
                                Rank: {source.get('rank', 'N/A')} | 
                                Doc ID: {source.get('doc_id', 'N/A')}</small>
                                {f"<br><em>{source.get('filename', '')}</em>" if source.get('filename') else ""}
                            </div>
                            """, unsafe_allow_html=True)

# Chat input must live outside tab container
prompt = st.chat_input("Ask a question about your documents...")

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.spinner("Thinking..."):
        result = ask_question(prompt, k=k_results, max_context=max_context)
    
    if "error" in result:
        st.session_state.messages.append({
            "role": "assistant",
            "content": f"❌ Error: {result['error']}",
            "sources": [],
            "is_error": True
        })
    else:
        st.session_state.messages.append({
            "role": "assistant",
            "content": result.get("answer", "No answer generated."),
            "sources": result.get("sources", [])
        })
    st.rerun()

# Footer
st.divider()
st.markdown(
    "<center><small>Document Intelligence Platform v1.0.0 | Powered by RAG & LLMs</small></center>",
    unsafe_allow_html=True
)

