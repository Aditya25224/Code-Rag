# src/retriever.py
from typing import List, Dict, Any
from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from .embedder import EmbedderSingleton


def _sanitize_repo_name(repo_url: str) -> str:
    """Create a collection name from a repo URL."""
    import re
    repo_name = repo_url.rstrip('/').split('/')[-1]
    repo_name = re.sub(r'[^a-zA-Z0-9_-]', '_', repo_name)
    repo_name = repo_name.lower()
    return f"repo_{repo_name}"


def _calculate_rrf_score(dense_score: float, sparse_score: float) -> float:
    """Calculate Reciprocal Rank Fusion score.

    Args:
        dense_score: Score from dense vector search
        sparse_score: Score from sparse vector search

    Returns:
        RRF fused score
    """
    k = 60  # Common RRF parameter
    rrf_dense = 1 / (k + dense_score) if dense_score > 0 else 0
    rrf_sparse = 1 / (k + sparse_score) if sparse_score > 0 else 0
    return rrf_dense + rrf_sparse


def search_hybrid(
    query: str,
    repo_id: str,
    top_k: int = 6,
    qdrant_url: str = None,
    qdrant_api_key: str = None,
) -> List[Dict[str, Any]]:
    """Perform true hybrid search using Qdrant Prefetch and Reciprocal Rank Fusion (RRF)."""
    collection_name = repo_id

    client = QdrantClient(
        url=qdrant_url,
        api_key=qdrant_api_key,
        path="./qdrant_data" if not qdrant_url else None
    )

    dense_embedder = EmbedderSingleton.get_dense_embedder()
    sparse_embedder = EmbedderSingleton.get_sparse_embedder()

    dense_query = list(dense_embedder.embed([query]))[0]
    sparse_query = list(sparse_embedder.embed([query]))[0]
    sparse_obj = sparse_query.as_object()

    sparse_vec = qmodels.SparseVector(
        indices=sparse_obj['indices'].tolist(),
        values=sparse_obj['values'].tolist()
    )

    # Use Qdrant query_points with Prefetch and RRF Fusion
    results = client.query_points(
        collection_name=collection_name,
        prefetch=[
            qmodels.Prefetch(
                query=dense_query.tolist(),
                using="",
                limit=top_k * 2
            ),
            qmodels.Prefetch(
                query=sparse_vec,
                using="bm25_sparse",
                limit=top_k * 2
            ),
        ],
        query=qmodels.FusionQuery(fusion=qmodels.Fusion.RRF),
        limit=top_k,
        with_payload=True
    )

    return [
        {
            'chunk_id': point.id,
            'score': point.score,
            'payload': point.payload,
            'search_type': 'hybrid_rrf'
        }
        for point in results.points
    ]


def search_hybrid_simple(
    query: str,
    repo_id: str,
    top_k: int = 6,
    qdrant_url: str = None,
    qdrant_api_key: str = None,
) -> List[Dict[str, Any]]:
    """Alias to search_hybrid for full RRF hybrid retrieval."""
    return search_hybrid(
        query=query,
        repo_id=repo_id,
        top_k=top_k,
        qdrant_url=qdrant_url,
        qdrant_api_key=qdrant_api_key
    )