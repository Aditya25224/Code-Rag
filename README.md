# Code RAG System

## Stage 2: Hybrid Search Backend

This is the FastAPI backend for Stage 2 of the Code RAG system, providing hybrid search (dense + BM25 sparse vectors) using Qdrant and Gemini for grounded code Q&A.

## Features

- **Hybrid Search**: Combines dense vectors (BAAI/bge-small-en-v1.5) and BM25 sparse vectors
- **Grounded Q&A**: Gemini answers strictly from retrieved code chunks with citations
- **Quick Setup**: No Docker required - runs locally with full-featured Qdrant
- **Auto-switching**: Supports both local disk and Qdrant Cloud via environment variables

## Quick Start

1. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   # Or for production: pip install .[dev]
   ```

2. **Set up environment**:
   ```bash
   cp .env.example .env
   # Edit .env with your GEMINI_API_KEY
   # Optional: QDRANT_URL and QDRANT_API_KEY for Qdrant Cloud
   ```

3. **Start the API**:
   ```bash
   uvicorn api:app --host 0.0.0.0 --port 8000
   ```

4. **Test with Swagger UI**:
   Visit `http://localhost:8000/docs` to test the API

## API Endpoints

### `/ingest` (POST)
Ingest a repository:
```json
{
  "repo_url": "https://github.com/pallets/flask"
}
```

Returns: `repo_id`, `files_parsed`, `chunks_indexed`, `repo_tree`, `status`

### `/query` (POST)
Query a repository:
```json
{
  "repo_id": "pallets_flask",
  "question": "How do I create a Flask app?",
  "top_k": 6
}
```

Returns: `answer`, `citations` (with GitHub URLs), `sources_used`

### `/repos` (GET)
List all indexed repositories.

### `/health` (GET)
Health check endpoint.

## Usage Notes

- Repositories are identified by their sanitized name (e.g., `pallets_flask`)
- Each repository gets its own Qdrant collection
- The system supports re-ingestion of the same repository (collection is recreated)
- GitHub URLs in citations point directly to the exact lines in the repository
- Use `localhost:8000/docs` in your browser to test the API

## Directory Structure

```
src/
  ├── ingestor.py          # Stage 1: File collection and repo cloning
  ├── chunker.py           # Stage 1: Code parsing and chunking
  ├── indexer.py           # Stage 2: Hybrid indexing with Qdrant
  ├── retriever.py         # Stage 2: Hybrid search with RRF
  └── generator.py         # Stage 2: Gemini Q&A with citations

api.py                    # FastAPI application

requirements.txt          # Dependencies (Stage 2 additions)
pyproject.toml            # Modern Python project config
README.md                 # This file

.qenv.example             # Environment variables example
.qenv                    # (not committed) Environment variables
qdrant_data/              # Local Qdrant storage
.gitignore                # Git ignore patterns
```

## Development Notes

- The indexer creates hybrid vector collections with both dense (384-dim) and sparse (BM25) vectors
- Retrieval uses Reciprocal Rank Fusion (RRF) to combine dense and sparse results
- Generation ensures answers are grounded in retrieved code chunks only
- All code chunks include GitHub URLs for direct navigation to source code