# Docker Troubleshooting Guide

## Issue: Backend can't download model (Network unreachable)

### Solution 1: Use OpenAI Embeddings (Recommended if you have API key)

Edit `infra/docker-compose.yml` and change:
```yaml
- EMBEDDING_TYPE=local
```
to:
```yaml
- EMBEDDING_TYPE=openai
```

And make sure `OPENAI_API_KEY` is set in your `.env` file or environment.

### Solution 2: Pre-download model before building

```bash
# On your host machine (with internet)
mkdir -p ~/.cache/huggingface
python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2')"

# Then mount the cache in docker-compose.yml
# Add to backend volumes:
- ~/.cache/huggingface:/app/.cache/huggingface
```

### Solution 3: Build with internet, run offline

Build the Docker image when you have internet:
```bash
docker-compose -f infra/docker-compose.yml build
```

The model will be cached in the image. Then you can run offline.

## Issue: Frontend can't connect to backend

The fixes I've made:
1. ✅ Frontend now waits for backend to be healthy
2. ✅ Frontend has fallback to localhost
3. ✅ Healthcheck properly configured

If still having issues:

1. **Check backend is running:**
   ```bash
   docker-compose -f infra/docker-compose.yml ps
   docker-compose -f infra/docker-compose.yml logs backend
   ```

2. **Check backend health:**
   ```bash
   curl http://localhost:8000/health
   ```

3. **Restart services:**
   ```bash
   docker-compose -f infra/docker-compose.yml down
   docker-compose -f infra/docker-compose.yml up --build
   ```

## Quick Fix: Switch to OpenAI Embeddings

If you have an OpenAI API key, this is the fastest solution:

1. Create/edit `.env` file:
   ```bash
   OPENAI_API_KEY=your_key_here
   ```

2. Edit `infra/docker-compose.yml`:
   ```yaml
   - EMBEDDING_TYPE=openai
   ```

3. Restart:
   ```bash
   docker-compose -f infra/docker-compose.yml up --build
   ```

This avoids the model download issue entirely.

