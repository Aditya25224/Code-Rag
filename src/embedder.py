import os
from typing import List, Optional
from google import genai

class EmbedderSingleton:
    _client: Optional[genai.Client] = None

    @classmethod
    def get_client(cls) -> genai.Client:
        if cls._client is None:
            cls._client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))
        return cls._client

    @classmethod
    def embed_dense(cls, texts: List[str]) -> List[List[float]]:
        client = cls.get_client()
        out = []
        for t in texts:
            r = client.models.embed_content(
                model="gemini-embedding-001",
                contents=t,
                config={"output_dimensionality": 768},
            )
            out.append(list(r.embeddings[0].values))
        return out

    @classmethod
    def embed_sparse(cls, texts: List[str]) -> List[dict]:
        # Lightweight pure-Python BM25-ish sparse vector
        res = []
        for t in texts:
            words = t.lower().split()
            freq = {}
            for w in words:
                freq[w] = freq.get(w, 0) + 1
            n = len(words) or 1
            indices = list(range(len(freq)))
            values = [f / n for f in freq.values()]
            res.append({"indices": indices, "values": values, "_vocab": list(freq.keys())})
        return res