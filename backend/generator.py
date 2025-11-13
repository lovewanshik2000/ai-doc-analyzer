"""
LLM generator service for answering questions using retrieved context.
Supports OpenAI GPT, Google Gemini, and open-source models via Hugging Face.
"""

import os
from typing import List, Dict, Optional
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
    import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

try:
    import google.generativeai as genai
    GEMINI_AVAILABLE = True
except ImportError:
    GEMINI_AVAILABLE = False

try:
    from transformers import pipeline, AutoTokenizer, AutoModelForCausalLM
    import torch
    HUGGINGFACE_AVAILABLE = True
except ImportError:
    HUGGINGFACE_AVAILABLE = False

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class LLMGenerator:
    """Service for generating answers using LLMs with RAG context."""

    def __init__(
        self,
        model_type: str = "gemini",
        model_name: str = "gemini-1.5-pro-latest",
        openai_api_key: Optional[str] = None,
        gemini_api_key: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 500
    ):
        self.model_type = model_type
        self.model_name = model_name
        self.temperature = temperature
        self.max_tokens = max_tokens

        if model_type == "openai":
            if not OPENAI_AVAILABLE:
                raise ImportError("openai package is required for OpenAI models")
            openai.api_key = openai_api_key or os.getenv("OPENAI_API_KEY")
            if not openai.api_key:
                raise ValueError("OpenAI API key required")
            logger.info(f"Initialized OpenAI generator with model: {model_name}")

        elif model_type == "gemini":
            if not GEMINI_AVAILABLE:
                raise ImportError("google-generativeai package is required for Gemini models")

            gemini_api_key = gemini_api_key or os.getenv("GOOGLE_API_KEY") or os.getenv("GEMINI_API_KEY")
            if not gemini_api_key:
                raise ValueError("Google Gemini API key required. Set GOOGLE_API_KEY or GEMINI_API_KEY.")

            # Configure Gemini client
            genai.configure(api_key=gemini_api_key)
            resolved_model = self._resolve_gemini_model_name(model_name)

            # Validate model availability and fall back to a supported one if needed
            resolved_model = self._ensure_supported_gemini_model(resolved_model)

            self.model = genai.GenerativeModel(resolved_model)
            self.model_name = resolved_model
            logger.info(f"Initialized Google Gemini generator with model: {resolved_model}")

        elif model_type == "huggingface":
            if not HUGGINGFACE_AVAILABLE:
                raise ImportError("transformers and torch are required for Hugging Face models")
            logger.info(f"Loading Hugging Face model: {model_name}")
            self.tokenizer = AutoTokenizer.from_pretrained(model_name)
            self.model = AutoModelForCausalLM.from_pretrained(
                model_name,
                torch_dtype=torch.float16 if torch.cuda.is_available() else torch.float32,
                device_map="auto" if torch.cuda.is_available() else None
            )
            if not torch.cuda.is_available():
                self.model = self.model.to('cpu')
            logger.info(f"Loaded Hugging Face model: {model_name}")

        else:
            raise ValueError(f"Unknown model type: {model_type}. Use 'openai', 'gemini', or 'huggingface'.")

    def generate_answer(self, query: str, context: str, sources: Optional[List[Dict]] = None) -> Dict[str, any]:
        """Generate answer using query and retrieved context."""
        prompt = self._build_prompt(query, context, sources)
        logger.info(f"Generating answer for query: {query[:50]}...")

        if self.model_type == "openai":
            answer = self._generate_openai(prompt)
        elif self.model_type == "gemini":
            answer = self._generate_gemini(prompt)
        elif self.model_type == "huggingface":
            answer = self._generate_huggingface(prompt)
        else:
            raise ValueError(f"Unknown model type: {self.model_type}")

        return {"answer": answer, "sources": sources or [], "query": query, "model": self.model_name}

    def _build_prompt(self, query: str, context: str, sources: Optional[List[Dict]] = None) -> str:
        return f"""You are a helpful AI assistant that answers questions based on the provided context.

Context from documents:
{context}

Question: {query}

Instructions:
- Base your answer ONLY on the information provided in the context.
- If insufficient information, clearly say so.
- Cite sources when relevant.
- Be concise and accurate.

Answer:"""

    def _generate_gemini(self, prompt: str) -> str:
        """Generate answer using the latest Gemini API."""
        try:
            generation_config = {
                "temperature": self.temperature,
                "max_output_tokens": self.max_tokens,
            }

            response = self.model.generate_content(
                [prompt],
                generation_config=generation_config,
            )

            if hasattr(response, "text"):
                return response.text.strip()
            elif hasattr(response, "candidates") and response.candidates:
                first = response.candidates[0]
                if hasattr(first, "content") and hasattr(first.content, "parts"):
                    return "".join([p.text for p in first.content.parts if hasattr(p, "text")]).strip()
            return str(response).strip()

        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            raise

    @staticmethod
    def _resolve_gemini_model_name(model_name: Optional[str]) -> str:
        """Normalize Gemini model aliases to the latest supported model names."""
        if not model_name or not model_name.strip():
            return "gemini-1.5-flash-latest"

        alias_map = {
            "gemini-pro": "gemini-1.5-pro-latest",
            "gemini-pro-latest": "gemini-1.5-pro-latest",
            "gemini-1.5-pro": "gemini-1.5-pro-latest",
            "gemini-1.5-pro-latest": "gemini-1.5-pro-latest",
            "gemini-1.5-flash": "gemini-1.5-flash-latest",
            "gemini-1.5-flash-latest": "gemini-1.5-flash-latest",
            "flash": "gemini-1.5-flash-latest",
            "pro": "gemini-1.5-pro-latest",
        }

        normalized = model_name.strip().replace("models/", "")
        return alias_map.get(normalized, normalized)

    @staticmethod
    def _ensure_supported_gemini_model(model_name: str) -> str:
        """Ensure the requested Gemini model is available for generateContent, fall back if needed."""
        target_name = model_name.strip().replace("models/", "")

        try:
            models = [
                m for m in genai.list_models()
                if hasattr(m, "supported_generation_methods")
                and "generateContent" in m.supported_generation_methods
            ]

            if not models:
                logger.warning("No Gemini models with generateContent capability found via API; using requested model.")
                return target_name

            available_names = {m.name.replace("models/", "") for m in models}
            if target_name in available_names:
                return target_name

            # Prefer flash (cheaper) fallback, otherwise first available model
            fallback = next(
                (m.name for m in models if "flash" in m.name),
                next((m.name for m in models if "pro" in m.name), models[0].name)
            )
            fallback_name = fallback.replace("models/", "")
            logger.warning(
                "Requested Gemini model '%s' not available for generateContent. "
                "Falling back to '%s'.",
                target_name,
                fallback_name,
            )
            return fallback_name

        except Exception as exc:
            logger.warning("Could not verify Gemini models via API (%s); using '%s'.", exc, target_name)
            return target_name

    def _generate_openai(self, prompt: str) -> str:
        try:
            if "gpt-4" in self.model_name or "gpt-3.5" in self.model_name:
                response = openai.ChatCompletion.create(
                    model=self.model_name,
                    messages=[
                        {"role": "system", "content": "You are a helpful assistant that answers based on context."},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                )
                return response.choices[0].message.content.strip()
            else:
                response = openai.Completion.create(
                    model=self.model_name,
                    prompt=prompt,
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                )
                return response.choices[0].text.strip()
        except Exception as e:
            logger.error(f"OpenAI API error: {e}")
            raise

    def _generate_huggingface(self, prompt: str) -> str:
        try:
            inputs = self.tokenizer.encode(prompt, return_tensors="pt")
            if torch.cuda.is_available():
                inputs = inputs.to("cuda")

            with torch.no_grad():
                outputs = self.model.generate(
                    inputs,
                    max_length=inputs.shape[1] + self.max_tokens,
                    temperature=self.temperature,
                    do_sample=True,
                    pad_token_id=self.tokenizer.eos_token_id,
                )

            generated_text = self.tokenizer.decode(outputs[0], skip_special_tokens=True)
            return generated_text.split("Answer:")[-1].strip() if "Answer:" in generated_text else generated_text.strip()
        except Exception as e:
            logger.error(f"Hugging Face generation error: {e}")
            raise

    def generate_streaming_answer(self, query: str, context: str, sources: Optional[List[Dict]] = None):
        """Stream answer tokens from Gemini or OpenAI."""
        prompt = self._build_prompt(query, context, sources)

        if self.model_type == "openai":
            try:
                response = openai.ChatCompletion.create(
                    model=self.model_name,
                    messages=[
                        {"role": "system", "content": "You are a helpful assistant."},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=self.temperature,
                    max_tokens=self.max_tokens,
                    stream=True,
                )
                for chunk in response:
                    if chunk.choices[0].delta.get("content"):
                        yield chunk.choices[0].delta.content
            except Exception as e:
                logger.error(f"OpenAI streaming error: {e}")
                raise

        elif self.model_type == "gemini":
            try:
                generation_config = {
                    "temperature": self.temperature,
                    "max_output_tokens": self.max_tokens,
                }

                response = self.model.generate_content(
                    [prompt],
                    generation_config=generation_config,
                    stream=True,
                )

                for chunk in response:
                    if hasattr(chunk, "text"):
                        yield chunk.text
                    elif hasattr(chunk, "parts"):
                        for part in chunk.parts:
                            if hasattr(part, "text"):
                                yield part.text
            except Exception as e:
                logger.error(f"Gemini streaming error: {e}")
                raise
        else:
            raise NotImplementedError(f"Streaming not supported for {self.model_type} models.")
