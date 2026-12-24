# src/indexer.py
import os
import hashlib
import uuid
from pathlib import Path
from typing import List, Dict, Any

from fastembed import TextEmbedding, SparseTextEmbedding
from qdrant_client import QdrantClient
from qdrant_client.http import models as qmodels
from qdrant_client.models import SparseVector

from .ingestor import collect_files
from .chunker import parse_file
from .embedder import EmbedderSingleton


def _sanitize_repo_name(repo_url: str) -> str:
    """Create a collection name from a repo URL."""
    import re
    repo_name = repo_url.rstrip('/').split('/')[-1]
    repo_name = re.sub(r'[^a-zA-Z0-9_-]', '_', repo_name)
    repo_name = repo_name.lower()
    return f"repo_{repo_name}"


def _create_document_from_chunk(chunk: dict, dense_embedder, sparse_embedder) -> tuple:
    """Convert a chunk dict to a document with dense and sparse vectors."""
    header = chunk['code'].split('\n')[0] if '\n' in chunk['code'] else ''
    content = chunk['code']
    text_to_embed = f"{header} {content}".strip()

    dense_vec = list(dense_embedder.embed([text_to_embed]))[0]
    sparse_vec = list(sparse_embedder.embed([text_to_embed]))[0]

    return {
        'id': chunk['chunk_id'],
        'vector': dense_vec.tolist(),
        'sparse_vector': sparse_vec.as_object(),
        'payload': {
            'file_path': chunk['file_path'],
            'start_line': chunk['start_line'],
            'end_line': chunk['end_line'],
            'scope_breadcrumb': chunk['scope_breadcrumb'],
            'symbol_name': chunk['symbol_name'],
            'code': chunk['code'],
            'language': chunk['language'],
            'repo_url': '',  # Will be set by the caller
        }
    }


def _create_bm25_vector(chunk: dict) -> Dict[int, float]:
    """Create BM25 sparse vector from chunk content.

    In a real implementation, this would use a proper BM25 algorithm.
    For now, we'll create a simple sparse representation.
    """
    # Simple BM25-like sparse vector creation
    # In production, you'd use fastembed's BM25 capability
    words = chunk['code'].lower().split()
    word_freq = {}
    for word in words:
        word_freq[word] = word_freq.get(word, 0) + 1

    # Create sparse vector with IDF-like weights
    sparse_vec = {}
    for i, (word, freq) in enumerate(word_freq.items()):
        sparse_vec[i] = freq / len(words) if words else 0.01

    return sparse_vec


def index_chunks(
    repo_url: str,
    chunks: List[dict],
    qdrant_url: str = None,
    qdrant_api_key: str = None,
) -> Dict[str, Any]:
    """Index chunks into Qdrant with hybrid search support."""
    collection_name = _sanitize_repo_name(repo_url)

    client = QdrantClient(
        url=qdrant_url,
        api_key=qdrant_api_key,
        path="./qdrant_data" if not qdrant_url else None
    )

    # Initialize embedders (singletons cached)
    dense_embedder = EmbedderSingleton.get_dense_embedder()
    sparse_embedder = EmbedderSingleton.get_sparse_embedder()

    # Use generators to batch the embedding process
    def _get_embeddings():
        for chunk in chunks:
            header = chunk['code'].split('\n')[0] if '\n' in chunk['code'] else ''
            content = chunk['code']
            text_to_embed = f"{header} {content}".strip()
            yield text_to_embed

    dense_embeddings = list(dense_embedder.embed(_get_embeddings()))
    sparse_embeddings = list(sparse_embedder.embed(_get_embeddings()))

    points = []
    for i, chunk in enumerate(chunks):
        sparse_obj = sparse_embeddings[i].as_object()
        points.append(
            qmodels.PointStruct(
                id=str(uuid.uuid5(uuid.NAMESPACE_DNS, str(chunk['chunk_id']))),
                vector={
                    "": dense_embeddings[i].tolist(),
                    "bm25_sparse": qmodels.SparseVector(
                        indices=sparse_obj['indices'].tolist(),
                        values=sparse_obj['values'].tolist()
                    )
                },
                payload={
                    'file_path': chunk['file_path'],
                    'start_line': chunk['start_line'],
                    'end_line': chunk['end_line'],
                    'scope_breadcrumb': chunk['scope_breadcrumb'],
                    'symbol_name': chunk['symbol_name'],
                    'code': chunk['code'],
                    'language': chunk['language'],
                    'repo_url': repo_url
                }
            )
        )

    try:
        client.recreate_collection(
            collection_name=collection_name,
            vectors_config={
                "": qmodels.VectorParams(size=384, distance=qmodels.Distance.COSINE)
            },
            sparse_vectors_config={
                'bm25_sparse': qmodels.SparseVectorParams()
            }
        )

        client.upsert(
            collection_name=collection_name,
            points=points
        )

        return {
            'collection_name': collection_name,
            'chunks_indexed': len(chunks),
            'status': 'success'
        }
    except Exception as e:
        client.delete_collection(collection_name=collection_name)
        raise RuntimeError(f"Failed to index chunks: {e}")


def ingest_repo(repo_url: str) -> Dict[str, Any]:
    """Main function to ingest a repository and index it."""
    repo_id = _sanitize_repo_name(repo_url)

    from .ingestor import clone_repo, clean
    tmp_dir = clone_repo(repo_url)

    try:
        files = collect_files(tmp_dir)
        files_parsed = 0
        all_chunks = []
        repo_tree = []

        for file_path in files:
            rel_path = file_path.relative_to(tmp_dir).as_posix()
            repo_tree.append(rel_path)

            chunks = parse_file(file_path, tmp_dir)
            if chunks:
                files_parsed += 1
                all_chunks.extend(chunks)

        if all_chunks:
            result = index_chunks(
                repo_url,
                all_chunks,
                qdrant_url=os.getenv("QDRANT_URL"),
                qdrant_api_key=os.getenv("QDRANT_API_KEY"),
            )
            return {
                'repo_id': repo_id,
                'files_parsed': files_parsed,
                'chunks_indexed': len(all_chunks),
                'repo_tree': repo_tree,
                'status': 'success'
            }
        else:
            return {
                'repo_id': repo_id,
                'files_parsed': 0,
                'chunks_indexed': 0,
                'repo_tree': [],
                'status': 'no_content'
            }
    finally:
        clean(tmp_dir)