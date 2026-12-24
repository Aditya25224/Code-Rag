from typing import Optional
from fastembed import TextEmbedding, SparseTextEmbedding

class EmbedderSingleton:
    _dense_embedder: Optional[TextEmbedding] = None
    _sparse_embedder: Optional[SparseTextEmbedding] = None

    @classmethod
    def get_dense_embedder(cls) -> TextEmbedding:
        if cls._dense_embedder is None:
            cls._dense_embedder = TextEmbedding(model_name="BAAI/bge-small-en-v1.5")
        return cls._dense_embedder

    @classmethod
    def get_sparse_embedder(cls) -> SparseTextEmbedding:
        if cls._sparse_embedder is None:
            cls._sparse_embedder = SparseTextEmbedding(model_name="Qdrant/bm25")
        return cls._sparse_embedder