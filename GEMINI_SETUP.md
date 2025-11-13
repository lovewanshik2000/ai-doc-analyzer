# Google Gemini Setup Guide

## Getting Your API Key

1. Go to [Google AI Studio](https://makersuite.google.com/app/apikey)
2. Sign in with your Google account
3. Click "Create API Key"
4. Copy your API key

## Configuration

### Option 1: Environment Variable

```bash
export GOOGLE_API_KEY=your_api_key_here
```

### Option 2: .env File

Edit `.env` file:
```env
GOOGLE_API_KEY=your_api_key_here
GEMINI_API_KEY=your_api_key_here  # Alternative name
```

### Option 3: Docker Compose

Edit `infra/docker-compose.yml`:
```yaml
environment:
  - GOOGLE_API_KEY=${GOOGLE_API_KEY}
```

Then set in your shell:
```bash
export GOOGLE_API_KEY=your_api_key_here
docker-compose -f infra/docker-compose.yml up --build
```

## Available Gemini Models

- `gemini-pro` - Default, best for most tasks
- `gemini-pro-vision` - For multimodal (text + images)
- `gemini-1.5-pro` - Latest model (if available)

Update in `.env` or `docker-compose.yml`:
```env
LLM_MODEL=gemini-pro
```

## Testing

After setting up, test the API:

```bash
curl -X POST "http://localhost:8000/ask" \
  -H "Content-Type: application/json" \
  -d '{
    "query": "What is artificial intelligence?",
    "k": 3
  }'
```

## Troubleshooting

### "API key required" error
- Make sure `GOOGLE_API_KEY` is set
- Check it's exported in your environment
- Restart the backend after setting the key

### "Invalid API key" error
- Verify your key at [Google AI Studio](https://makersuite.google.com/app/apikey)
- Make sure there are no extra spaces
- Regenerate the key if needed

### Rate Limits
- Free tier: 60 requests per minute
- Consider adding retry logic for production use

## Comparison: Gemini vs OpenAI

| Feature | Gemini | OpenAI |
|---------|--------|--------|
| Free Tier | ✅ Yes | ❌ No |
| API Key | Free | Paid |
| Model Quality | Excellent | Excellent |
| Speed | Fast | Fast |
| Multimodal | ✅ Yes | ✅ Yes |

Gemini is a great free alternative to OpenAI!

