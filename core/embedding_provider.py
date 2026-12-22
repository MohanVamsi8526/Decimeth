from functools import lru_cache
from langchain_huggingface import HuggingFaceEmbeddings
from config import LOCAL_EMBEDDING_MODEL


@lru_cache(maxsize=1)
def get_embeddings():

    print("[Embeddings] Loading local model...")

    return HuggingFaceEmbeddings(
        model_name=LOCAL_EMBEDDING_MODEL,
        model_kwargs={"device": "cpu"},
        encode_kwargs={
            "normalize_embeddings": True,
            "batch_size": 32
        }
    )