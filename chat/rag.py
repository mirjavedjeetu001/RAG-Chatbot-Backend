import hashlib
import os
from typing import List, Tuple

import faiss  # type: ignore
import google.genai as genai  # type: ignore
import numpy as np
from django.conf import settings

from .models import Document

RAG_DIM = 64
_index = None
_doc_ids: List[int] = []


def text_to_vector(text: str) -> np.ndarray:
    """Lightweight hashing trick embedding to avoid external models."""
    vec = np.zeros(RAG_DIM, dtype='float32')
    for token in text.lower().split():
        h = int(hashlib.md5(token.encode()).hexdigest(), 16)
        vec[h % RAG_DIM] += 1.0
    norm = np.linalg.norm(vec)
    return vec / norm if norm else vec


def refresh_index() -> None:
    global _index, _doc_ids
    docs = list(Document.objects.all())
    if not docs:
        _index = None
        _doc_ids = []
        return
    vectors = []
    for doc in docs:
        if doc.embedding:
            emb = np.array(doc.embedding, dtype='float32')
        else:
            emb = text_to_vector(doc.content)
            doc.embedding = emb.tolist()
            doc.save(update_fields=['embedding'])
        vectors.append(emb)
    _index = faiss.IndexFlatL2(RAG_DIM)
    _index.add(np.vstack(vectors))
    _doc_ids = [doc.id for doc in docs]


def retrieve(query: str, top_k: int | None = None) -> List[Document]:
    if top_k is None:
        top_k = getattr(settings, 'RAG_TOP_K', 3)
    if _index is None or not _doc_ids:
        refresh_index()
    if _index is None:
        return []
    vec = text_to_vector(query)
    _, idxs = _index.search(np.expand_dims(vec, axis=0), min(top_k, len(_doc_ids)))
    ids = [ _doc_ids[i] for i in idxs[0] ]
    docs = list(Document.objects.filter(id__in=ids))
    # Maintain order
    id_position = {id_val: pos for pos, id_val in enumerate(ids)}
    docs.sort(key=lambda d: id_position.get(d.id, 0))
    return docs


def build_context_snippet(docs: List[Document]) -> str:
    parts = []
    for doc in docs:
        snippet = doc.content[:400]
        parts.append(f"{doc.title}: {snippet}")
    return "\n".join(parts)


def generate_ai_response(user_message: str, docs: List[Document]) -> Tuple[str, str]:
    """Return (assistant_message, context_used).

    Priority: Gemini (if key), then OpenAI (if key), else deterministic fallback.
    """
    context = build_context_snippet(docs)

    gemini_key = os.getenv('GEMINI_API_KEY')
    if gemini_key:
        try:
            client = genai.Client(api_key=gemini_key)
            model_name = os.getenv('GEMINI_MODEL', 'gemini-2.5-flash')
            prompt = f"Context:\n{context}\n\nQuestion: {user_message}"
            resp = client.models.generate_content(model=model_name, contents=prompt)
            if resp and getattr(resp, 'text', None):
                return resp.text, context
        except Exception:
            pass

    api_key = os.getenv('OPENAI_API_KEY')
    if api_key:
        try:
            from openai import OpenAI

            client = OpenAI(api_key=api_key)
            prompt_messages = [
                {"role": "system", "content": "You are a concise assistant that cites retrieved context when available."},
                {"role": "user", "content": f"Context:\n{context}\n\nQuestion: {user_message}"},
            ]
            result = client.chat.completions.create(
                model=os.getenv('OPENAI_MODEL', getattr(settings, 'OPENAI_MODEL', 'gpt-3.5-turbo')),
                messages=prompt_messages,
                max_tokens=200,
            )
            assistant_reply = result.choices[0].message.content
            return assistant_reply, context
        except Exception:
            pass

    fallback = "I could not reach the language model. Based on what I know: "
    if context:
        fallback += context
    else:
        fallback += "I do not have related documents yet."
    return fallback, context