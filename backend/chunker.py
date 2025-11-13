"""
Text chunking utility for splitting documents into manageable pieces.
Supports multiple chunking strategies: fixed-size, sentence-based, and paragraph-based.
"""

from typing import List, Dict, Optional
import re
from dataclasses import dataclass
from dotenv import load_dotenv
from pathlib import Path

# --- Load environment variables from infra/.env ---
env_path = Path(__file__).resolve().parent.parent / "infra" / ".env"
if env_path.exists():
    load_dotenv(dotenv_path=env_path)
else:
    print(f"⚠️  Warning: .env file not found at {env_path}")


@dataclass
class Chunk:
    """Represents a text chunk with metadata."""
    text: str
    chunk_id: str
    start_index: int
    end_index: int
    metadata: Optional[Dict] = None


class TextChunker:
    """Handles text chunking with various strategies."""
    
    def __init__(
        self,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
        strategy: str = "fixed"
    ):
        """
        Initialize the text chunker.
        
        Args:
            chunk_size: Maximum size of each chunk (in characters or tokens)
            chunk_overlap: Number of characters to overlap between chunks
            strategy: Chunking strategy ('fixed', 'sentence', 'paragraph')
        """
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.strategy = strategy
        
    def chunk_text(self, text: str, metadata: Optional[Dict] = None) -> List[Chunk]:
        """
        Chunk text based on the selected strategy.
        
        Args:
            text: Input text to chunk
            metadata: Optional metadata to attach to chunks
            
        Returns:
            List of Chunk objects
        """
        if self.strategy == "fixed":
            return self._chunk_fixed(text, metadata)
        elif self.strategy == "sentence":
            return self._chunk_sentence(text, metadata)
        elif self.strategy == "paragraph":
            return self._chunk_paragraph(text, metadata)
        else:
            raise ValueError(f"Unknown chunking strategy: {self.strategy}")
    
    def _chunk_fixed(self, text: str, metadata: Optional[Dict] = None) -> List[Chunk]:
        """Fixed-size chunking with overlap."""
        chunks = []
        start = 0
        chunk_id = 0
        
        while start < len(text):
            end = min(start + self.chunk_size, len(text))
            chunk_text = text[start:end]
            
            chunks.append(Chunk(
                text=chunk_text,
                chunk_id=f"chunk_{chunk_id}",
                start_index=start,
                end_index=end,
                metadata=metadata or {}
            ))
            
            start = end - self.chunk_overlap
            chunk_id += 1
            
            # Prevent infinite loop
            if start >= len(text) - self.chunk_overlap:
                break
                
        return chunks
    
    def _chunk_sentence(self, text: str, metadata: Optional[Dict] = None) -> List[Chunk]:
        """Sentence-aware chunking."""
        # Split by sentence endings
        sentence_pattern = r'(?<=[.!?])\s+'
        sentences = re.split(sentence_pattern, text)
        
        chunks = []
        current_chunk = []
        current_length = 0
        chunk_id = 0
        start_index = 0
        
        for sentence in sentences:
            sentence = sentence.strip()
            if not sentence:
                continue
                
            sentence_length = len(sentence)
            
            if current_length + sentence_length > self.chunk_size and current_chunk:
                # Save current chunk
                chunk_text = ' '.join(current_chunk)
                chunks.append(Chunk(
                    text=chunk_text,
                    chunk_id=f"chunk_{chunk_id}",
                    start_index=start_index,
                    end_index=start_index + len(chunk_text),
                    metadata=metadata or {}
                ))
                
                # Start new chunk with overlap
                overlap_sentences = current_chunk[-self._get_overlap_sentences():]
                current_chunk = overlap_sentences + [sentence]
                current_length = len(' '.join(current_chunk))
                start_index = chunks[-1].end_index - len(' '.join(overlap_sentences))
                chunk_id += 1
            else:
                current_chunk.append(sentence)
                current_length += sentence_length + 1  # +1 for space
        
        # Add remaining chunk
        if current_chunk:
            chunk_text = ' '.join(current_chunk)
            chunks.append(Chunk(
                text=chunk_text,
                chunk_id=f"chunk_{chunk_id}",
                start_index=start_index,
                end_index=start_index + len(chunk_text),
                metadata=metadata or {}
            ))
        
        return chunks
    
    def _chunk_paragraph(self, text: str, metadata: Optional[Dict] = None) -> List[Chunk]:
        """Paragraph-aware chunking."""
        paragraphs = text.split('\n\n')
        
        chunks = []
        current_chunk = []
        current_length = 0
        chunk_id = 0
        start_index = 0
        
        for para in paragraphs:
            para = para.strip()
            if not para:
                continue
                
            para_length = len(para)
            
            if current_length + para_length > self.chunk_size and current_chunk:
                chunk_text = '\n\n'.join(current_chunk)
                chunks.append(Chunk(
                    text=chunk_text,
                    chunk_id=f"chunk_{chunk_id}",
                    start_index=start_index,
                    end_index=start_index + len(chunk_text),
                    metadata=metadata or {}
                ))
                
                # Overlap with last paragraph
                if current_chunk:
                    current_chunk = [current_chunk[-1], para]
                    current_length = len('\n\n'.join(current_chunk))
                    start_index = chunks[-1].end_index - len(current_chunk[0])
                else:
                    current_chunk = [para]
                    current_length = para_length
                    start_index = chunks[-1].end_index if chunks else 0
                    
                chunk_id += 1
            else:
                current_chunk.append(para)
                current_length += para_length + 2  # +2 for \n\n
        
        # Add remaining chunk
        if current_chunk:
            chunk_text = '\n\n'.join(current_chunk)
            chunks.append(Chunk(
                text=chunk_text,
                chunk_id=f"chunk_{chunk_id}",
                start_index=start_index,
                end_index=start_index + len(chunk_text),
                metadata=metadata or {}
            ))
        
        return chunks
    
    def _get_overlap_sentences(self) -> int:
        """Calculate number of sentences for overlap."""
        # Rough estimate: assume average sentence length
        avg_sentence_length = 100
        return max(1, self.chunk_overlap // avg_sentence_length)

