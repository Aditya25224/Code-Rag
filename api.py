from fastapi import FastAPI, HTTPException, Depends, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import os
from dotenv import load_dotenv

from src.ingestor import collect_files
from src.chunker import parse_file
from src.indexer import ingest_repo, index_chunks
from src.retriever import search_hybrid_simple
from src.generator import generate_answer

load_dotenv()

app = FastAPI(
    title="Code RAG API",
    description="Code RAG system with hybrid search and Gemini generation",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global Qdrant configuration
QDRANT_URL = os.getenv("QDRANT_URL")
QDRANT_API_KEY = os.getenv("QDRANT_API_KEY")

# Models for request/response
class IngestRequest(BaseModel):
    repo_url: str

class QueryRequest(BaseModel):
    repo_id: str
    question: str
    top_k: Optional[int] = 6

class IngestResponse(BaseModel):
    repo_id: str
    files_parsed: int
    chunks_indexed: int
    repo_tree: List[str]
    status: str

class Citation(BaseModel):
    file_path: str
    start_line: int
    end_line: int
    scope_breadcrumb: str
    code: str
    github_url: str

class QueryResponse(BaseModel):
    answer: str
    citations: List[Citation]
    sources_used: bool

# Helper functions
@app.get("/health")
async def health_check():
    return {"status": "healthy", "service": "code-rag"}

@app.get("/repos")
async def list_repos():
    """List all indexed repositories (Qdrant collections)."""
    from qdrant_client import QdrantClient

    client = QdrantClient(
        url=QDRANT_URL,
        api_key=QDRANT_API_KEY,
        path="./qdrant_data" if not QDRANT_URL else None
    )
    collections = client.get_collections().collections
    repos = {}
    for c in collections:
        name = c.name
        repos[name] = {"repo_id": name}
    return {"repositories": repos}

@app.post("/ingest")
async def ingest_repository(
    request: IngestRequest,
    background_tasks: BackgroundTasks
) -> IngestResponse:
    """Ingest a repository and index it."""
    try:
        result = ingest_repo(request.repo_url)

        # Invalidate cache or trigger background processing if needed
        if result["status"] == "success":
            background_tasks.add_task(
                lambda: print(f"Ingestion completed for {request.repo_url}")
            )

        return IngestResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/query")
async def query_repository(
    request: QueryRequest
) -> QueryResponse:
    """Query a repository and generate an answer."""
    try:
        # Perform hybrid search (repo_id is the exact collection name)
        chunks = search_hybrid_simple(
            query=request.question,
            repo_id=request.repo_id,
            top_k=request.top_k,
            qdrant_url=QDRANT_URL,
            qdrant_api_key=QDRANT_API_KEY
        )

        # Determine repo_url from retrieved payload or fall back
        repo_url = None
        if chunks:
            repo_url = chunks[0].get("payload", {}).get("repo_url")
        if not repo_url:
            repo_url = f"https://github.com/{request.repo_id}"

        # Generate answer with citations
        result = generate_answer(
            question=request.question,
            chunks=[c.get("payload", c) if isinstance(c, dict) else c for c in chunks],
            repo_url=repo_url
        )

        # Convert citations to Pydantic models
        citation_models = []
        for citation in result["citations"]:
            citation_models.append(Citation(**citation))

        return QueryResponse(
            answer=result["answer"],
            citations=citation_models,
            sources_used=result["sources_used"]
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/repos/{repo_id}")
async def get_repo_info(repo_id: str):
    """Get information about a specific repository."""
    return {"repo_id": repo_id, "status": "indexed"}

import os as _os
from pathlib import Path as _Path
_DIST = _Path(__file__).parent / "frontend" / "dist"
if _DIST.exists():
    from fastapi.staticfiles import StaticFiles
    from fastapi.responses import FileResponse

    @app.get("/")
    async def _index():
        return FileResponse(_DIST / "index.html")

    app.mount("/", StaticFiles(directory=str(_DIST), html=True), name="static")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)