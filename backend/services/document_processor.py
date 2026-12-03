"""
services/document_processor.py — PDF, DOCX and TXT parsing + chunking.

Uses PyMuPDF for PDF extraction and splits text into overlapping chunks
using LangChain's RecursiveCharacterTextSplitter.
Falls back to plain text splitting if LangChain is unavailable.
"""

import os
import re
from dataclasses import dataclass, field
from typing import List


@dataclass
class DocumentChunk:
    """A single chunk of text extracted from a document."""
    text: str
    filename: str
    page: int = 0
    chunk_index: int = 0
    doc_id: str = ''


def process_document(file_path: str, chunk_size: int = 1000, chunk_overlap: int = 200) -> List[DocumentChunk]:
    """
    Parse a document file and return a list of text chunks with metadata.

    Supports: .pdf, .txt, .docx

    Args:
        file_path:     Absolute path to the uploaded file.
        chunk_size:    Target chunk size in characters.
        chunk_overlap: Overlap between consecutive chunks.

    Returns:
        List of DocumentChunk objects ready for embedding.
    """
    ext = os.path.splitext(file_path)[1].lower()
    filename = os.path.basename(file_path)

    if ext == '.pdf':
        pages = _extract_pdf(file_path)
    elif ext == '.txt':
        pages = _extract_txt(file_path)
    elif ext == '.docx':
        pages = _extract_docx(file_path)
    else:
        raise ValueError(f'Unsupported file type: {ext}')

    return _chunk_pages(pages, filename, chunk_size, chunk_overlap)


def _extract_pdf(path: str) -> List[dict]:
    """Extract text page-by-page using PyMuPDF."""
    try:
        import pymupdf as fitz  # preferred import name
    except ImportError:
        try:
            import fitz  # older alias still works
        except ImportError:
            raise ImportError('PyMuPDF is required. pip install PyMuPDF')

    pages = []
    doc = fitz.open(path)
    for i, page in enumerate(doc):
        text = page.get_text('text')
        if text.strip():
            pages.append({'page': i + 1, 'text': text})
    doc.close()
    return pages


def _extract_txt(path: str) -> List[dict]:
    """Read a plain text file as a single page."""
    with open(path, 'r', encoding='utf-8', errors='ignore') as f:
        text = f.read()
    return [{'page': 1, 'text': text}]


def _extract_docx(path: str) -> List[dict]:
    """Extract text from a DOCX file using docx2txt (pure Python, no DLLs)."""
    try:
        import docx2txt
    except ImportError:
        raise ImportError('docx2txt is required for DOCX processing. pip install docx2txt')

    text = docx2txt.process(path)
    return [{'page': 1, 'text': text or ''}]


def _chunk_pages(pages: List[dict], filename: str, chunk_size: int, chunk_overlap: int) -> List[DocumentChunk]:
    """Split page text into overlapping chunks."""
    chunks = []
    chunk_index = 0
    doc_id = os.path.splitext(filename)[0].replace(' ', '_').lower()

    for page_data in pages:
        page_num = page_data['page']
        text = _clean_text(page_data['text'])
        if not text:
            continue

        # Simple sliding window chunker
        start = 0
        while start < len(text):
            end = start + chunk_size
            chunk_text = text[start:end].strip()
            if len(chunk_text) > 50:   # ignore tiny fragments
                chunks.append(DocumentChunk(
                    text=chunk_text,
                    filename=filename,
                    page=page_num,
                    chunk_index=chunk_index,
                    doc_id=doc_id,
                ))
                chunk_index += 1
            start += chunk_size - chunk_overlap

    return chunks


def _clean_text(text: str) -> str:
    """Remove excessive whitespace and non-printable characters."""
    text = re.sub(r'\s+', ' ', text)
    text = re.sub(r'[^\x20-\x7E\n]', ' ', text)
    return text.strip()
